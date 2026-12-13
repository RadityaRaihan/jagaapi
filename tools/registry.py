"""Definisi tool LangChain yang diikat ke Gemini."""

from typing import Literal

import pandas as pd
from langchain_core.tools import tool

import config
from core import rag
from tools import firms, geo

Confidence = Literal["semua", "sedang", "tinggi"]

_CATATAN = (
    "Data near-realtime (ada jeda beberapa jam setelah satelit melintas). "
    "Titik panas belum tentu kebakaran. Angka adalah jumlah deteksi: satu lokasi "
    "bisa terdeteksi berkali-kali oleh satelit berbeda."
)
_CATATAN_KOSONG = (
    "Tidak ada titik panas terdeteksi pada rentang ini. Bukan jaminan tidak ada api: "
    "awan tebal, api kecil, atau satelit yang belum melintas bisa membuatnya tak terlihat."
)


def _gagal(kode: str, pesan: str, **lain) -> dict:
    return {"status": "gagal", "kode": kode, "pesan": pesan, **lain}


def _cek_hari(hari: int) -> dict | None:
    if 1 <= hari <= config.MAKS_HARI:
        return None
    return _gagal("RENTANG_HARI", f"Rentang yang tersedia 1 sampai {config.MAKS_HARI} hari terakhir.")


def _provinsi_tidak_dikenal(nama: str) -> dict:
    return _gagal(
        "PROVINSI_TIDAK_DIKENAL",
        f"'{nama}' bukan nama provinsi. Minta klarifikasi, atau pakai titik_panas_sekitar "
        "jika itu nama kota/kabupaten.",
        mungkin_maksudnya=geo.saran_provinsi(nama),
    )


def _cari_pusat(kota: str, provinsi: str, radius_km: int) -> geo.Tempat | dict:
    """Titik pusat pencarian radius, atau hasil "gagal" jika kotanya tidak jelas."""
    if not 1 <= radius_km <= config.MAKS_RADIUS_KM:
        return _gagal("RADIUS", f"Radius yang tersedia 1 sampai {config.MAKS_RADIUS_KM} km.")
    resmi = ""
    if provinsi:
        resmi = geo.cocokkan_provinsi(provinsi)
        if not resmi:
            return _provinsi_tidak_dikenal(provinsi)

    calon = geo.cari_tempat(kota, resmi)
    if not calon:
        return _gagal(
            "KOTA_TIDAK_DIKENAL",
            f"'{kota}' tidak ada di daftar kota. Jangan menebak; minta pengguna menyebut kota "
            "atau kabupaten terdekat.",
            mungkin_maksudnya=geo.saran_kota(kota),
        )
    if len(calon) > 1:
        return _gagal(
            "KOTA_AMBIGU",
            f"Ada beberapa tempat bernama '{kota}'. Tanyakan mana yang dimaksud.",
            pilihan=[f"{t.nama}, {t.provinsi}" for t in calon],
        )
    return calon[0]


def _rincian_titik(df: pd.DataFrame) -> list[dict]:
    rincian = []
    for t in df.head(config.MAKS_TITIK_RINCIAN).itertuples():
        baris = {
            "lokasi": f"{t.kabkota}, {t.provinsi}",
            "koordinat": f"{t.lat:.4f}, {t.lon:.4f}",
            "waktu": geo.waktu_lokal(t.waktu_utc, t.provinsi),
            "confidence": t.confidence,
            "frp_mw": round(t.frp, 1),
            "satelit": t.satelit,
        }
        if "jarak_km" in df:
            baris["jarak_km"] = round(t.jarak_km, 1)
        rincian.append(baris)
    return rincian


def _ringkas(data: firms.DataTitikPanas, df: pd.DataFrame, min_confidence: str, provinsi: str) -> dict:
    """Bagian jawaban yang sama untuk semua tool titik panas."""
    hasil = {
        "status": "ok",
        "jumlah": len(df),
        "filter_confidence": min_confidence,
        "rentang": f"{geo.waktu_lokal(data.mulai, provinsi)} s.d. {geo.waktu_lokal(data.sampai, provinsi)}",
        "sumber": f"NASA FIRMS ({', '.join(data.sumber)})",
        "catatan": _CATATAN,
    }
    if data.sumber_gagal:
        hasil["peringatan"] = f"Data tidak lengkap, gagal diambil dari: {', '.join(data.sumber_gagal)}."
    if df.empty:
        hasil["catatan"] = _CATATAN_KOSONG
        hasil["deteksi_terakhir"] = "tidak ada pada rentang ini"
        return hasil
    terbaru = df.loc[df["waktu_utc"].idxmax()]
    hasil["deteksi_terakhir"] = geo.waktu_lokal(terbaru["waktu_utc"], terbaru["provinsi"])
    hasil["sebaran_confidence"] = {t: int((df["confidence"] == t).sum()) for t in reversed(firms.TINGKAT)}
    hasil["per_satelit"] = df["satelit"].value_counts().to_dict()
    return hasil


@tool
def cari_titik_panas(
    provinsi: str, hari: int = 1, min_confidence: Confidence = "semua", kabkota: str = ""
) -> dict:
    """Cari titik panas (hotspot) karhutla di satu provinsi, atau di satu kabupaten/kota di dalamnya.

    Args:
        provinsi: Nama provinsi di Indonesia, misalnya "Riau" atau "Kalbar".
        hari: Rentang hari terakhir, 1 sampai 7. "Hari ini" = 1, "seminggu" = 7.
        min_confidence: "semua", "sedang" (sedang dan tinggi), atau "tinggi".
        kabkota: Isi hanya jika pengguna menyebut kabupaten/kota beserta provinsinya.
    """
    if galat := _cek_hari(hari):
        return galat
    resmi = geo.cocokkan_provinsi(provinsi)
    if not resmi:
        return _provinsi_tidak_dikenal(provinsi)
    daerah = geo.cocokkan_kabkota(kabkota, resmi) if kabkota else []
    if kabkota and not daerah:
        return _gagal("KABKOTA_TIDAK_DIKENAL", f"Tidak ada kabupaten/kota '{kabkota}' di {resmi}.")
    try:
        data = firms.ambil_titik_panas(hari)
    except firms.FirmsError as err:
        return _gagal("FIRMS", str(err))

    semua = firms.saring_confidence(data.df, min_confidence)
    df = semua[semua["provinsi"] == resmi]
    if daerah:
        df = df[df["kabkota"].isin(daerah)]
    hasil = {"provinsi": resmi, **_ringkas(data, df, min_confidence, resmi)}
    if daerah:
        hasil["kabkota"] = daerah
    if resmi == "Papua":
        lain = semua[semua["provinsi"].str.startswith("Papua ")]["provinsi"].value_counts().to_dict()
        hasil["provinsi_papua_lain"] = lain
        hasil["info_papua"] = "Tanah Papua kini 6 provinsi; sebutkan juga angka provinsi Papua lainnya."
    if not df.empty:
        hasil["kabkota_terbanyak"] = df["kabkota"].value_counts().head(5).to_dict()
        hasil["titik_terkuat"] = _rincian_titik(df.sort_values("frp", ascending=False))
    return hasil


@tool
def titik_panas_sekitar(
    kota: str,
    radius_km: int = 50,
    hari: int = 1,
    min_confidence: Confidence = "semua",
    provinsi: str = "",
) -> dict:
    """Cari titik panas dalam radius tertentu dari sebuah kota atau kabupaten.

    Args:
        kota: Nama kota/kabupaten, misalnya "Pekanbaru". Pakai tool ini juga jika pengguna
            hanya menyebut nama kota/kabupaten tanpa provinsinya.
        radius_km: Radius pencarian, 1 sampai 200 km.
        hari: Rentang hari terakhir, 1 sampai 7.
        min_confidence: "semua", "sedang" (sedang dan tinggi), atau "tinggi".
        provinsi: Isi hanya jika pengguna menyebut provinsinya. Jangan menebak.
    """
    if galat := _cek_hari(hari):
        return galat
    tempat = _cari_pusat(kota, provinsi, radius_km)
    if isinstance(tempat, dict):
        return tempat
    try:
        data = firms.ambil_titik_panas(hari)
    except firms.FirmsError as err:
        return _gagal("FIRMS", str(err))

    df = firms.saring_confidence(data.df, min_confidence)
    df = df.assign(jarak_km=geo.jarak_km(tempat.lat, tempat.lon, df["lat"], df["lon"]))
    df = df[df["jarak_km"] <= radius_km].sort_values("jarak_km")
    hasil = {
        "pusat": f"{tempat.nama}, {tempat.provinsi}",
        "acuan_jarak": tempat.acuan,
        "radius_km": radius_km,
        **_ringkas(data, df, min_confidence, tempat.provinsi),
    }
    if not df.empty:
        hasil["titik_terdekat"] = _rincian_titik(df)
    return hasil


@tool
def rekap_titik_panas(hari: int = 7, min_confidence: Confidence = "semua") -> dict:
    """Rekap jumlah titik panas seluruh Indonesia, 10 provinsi terbanyak.

    Pakai untuk perbandingan antarprovinsi atau pertanyaan tingkat nasional.

    Args:
        hari: Rentang hari terakhir, 1 sampai 7.
        min_confidence: "semua", "sedang" (sedang dan tinggi), atau "tinggi".
    """
    if galat := _cek_hari(hari):
        return galat
    try:
        data = firms.ambil_titik_panas(hari)
    except firms.FirmsError as err:
        return _gagal("FIRMS", str(err))
    df = firms.saring_confidence(data.df, min_confidence)
    hasil = {"wilayah": "Indonesia", **_ringkas(data, df, min_confidence, "Jawa Barat")}
    if not df.empty:
        hasil["provinsi_terbanyak"] = df["provinsi"].value_counts().head(10).to_dict()
    return hasil


@tool
def cari_pengetahuan(pertanyaan: str) -> dict:
    """Cari fakta karhutla di basis pengetahuan: arti titik panas dan confidence, keselamatan
    asap dan ISPU, masker, kontak pelaporan, pencegahan, aturan dan sanksi, serta tentang bot ini.

    Args:
        pertanyaan: Pertanyaan lengkap yang berdiri sendiri. Sertakan konteks dari riwayat,
            misalnya provinsi untuk pertanyaan kontak.
    """
    metode = "kemiripan makna"
    try:
        temuan = rag.cari_potongan(pertanyaan)
    except rag.PengetahuanError as err:
        metode = "kata kunci"
        temuan = rag.cari_potongan_kata(pertanyaan)
        if not temuan:  # kata kunci saja tidak cukup untuk memastikan datanya memang tidak ada
            return _gagal("PENGETAHUAN", str(err))
    if not temuan:
        return _gagal(
            "TIDAK_ADA_DI_BASIS_PENGETAHUAN",
            "TIDAK_ADA_DI_BASIS_PENGETAHUAN. Akui terus terang, jangan mengarang.",
        )
    return {
        "status": "ok",
        "metode": metode,
        "potongan": [
            {
                "judul": p.judul,
                "isi": p.isi,
                "sumber": [{"nama": s.nama, "tahun": s.tahun, "url": s.url} for s in p.sumber],
                "skor": round(skor, 3),
            }
            for p, skor in temuan
        ],
    }


@tool
def buka_peta(
    provinsi: str = "",
    kota: str = "",
    radius_km: int = 50,
    hari: int = 1,
    min_confidence: Confidence = "semua",
) -> dict:
    """Buka tab Peta Titik Panas untuk pengguna. Pakai jika pengguna minta melihat peta,
    diarahkan ke peta, atau ditunjukkan lokasinya. Ambil wilayah, rentang hari, dan
    confidence dari percakapan sebelumnya.

    Args:
        provinsi: Nama provinsi. Kosongkan untuk seluruh Indonesia.
        kota: Nama kota/kabupaten, jika yang dibahas sekitar kota atau kabupaten itu.
        radius_km: Radius dari kota, 1 sampai 200 km.
        hari: Rentang hari terakhir, 1 sampai 7.
        min_confidence: "semua", "sedang" (sedang dan tinggi), atau "tinggi".
    """
    if galat := _cek_hari(hari):
        return galat
    hasil = {"status": "ok", "hari": hari, "filter_confidence": min_confidence}
    hasil["pesan"] = "Peta sedang dibuka. Sampaikan singkat tanpa menyebut jumlah titik."
    if kota:
        tempat = _cari_pusat(kota, provinsi, radius_km)
        if isinstance(tempat, dict):
            return tempat
        return {**hasil, "pusat": f"{tempat.nama}, {tempat.provinsi}", "radius_km": radius_km}
    if provinsi:
        resmi = geo.cocokkan_provinsi(provinsi)
        if not resmi:
            return _provinsi_tidak_dikenal(provinsi)
        hasil["provinsi"] = resmi
    return hasil


SEMUA_TOOL = [cari_titik_panas, titik_panas_sekitar, rekap_titik_panas, buka_peta, cari_pengetahuan]
