"""Ambil dan olah data titik panas NASA FIRMS.

Dokumentasi API: https://firms.modaps.eosdis.nasa.gov/api/area/
"""

import io
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pandas as pd
import requests
import streamlit as st

import config
from tools import geo

log = logging.getLogger(__name__)

_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
_HARI_PER_PERMINTAAN = 5  # batas DAY_RANGE dari FIRMS
_NAMA_SATELIT = {"N": "Suomi NPP", "N20": "NOAA-20", "N21": "NOAA-21"}
TINGKAT = ("rendah", "sedang", "tinggi")


class FirmsError(RuntimeError):
    """Data FIRMS gagal diambil. Pesannya aman ditampilkan ke pengguna."""


@dataclass(frozen=True)
class DataTitikPanas:
    df: pd.DataFrame
    mulai: pd.Timestamp
    sampai: pd.Timestamp
    sumber: list[str]
    sumber_gagal: list[str]


def normalkan_confidence(nilai: str) -> str:
    """VIIRS memakai l/n/h, MODIS memakai 0-100 (batas kelas 30 dan 80 dari FIRMS)."""
    huruf = {"l": "rendah", "n": "sedang", "h": "tinggi"}
    if nilai in huruf:
        return huruf[nilai]
    angka = float(nilai)
    return "rendah" if angka < 30 else "sedang" if angka < 80 else "tinggi"


def olah_csv(teks: str) -> pd.DataFrame:
    """Ubah CSV FIRMS (VIIRS atau MODIS) menjadi tabel seragam."""
    mentah = pd.read_csv(io.StringIO(teks), dtype=str)
    if not {"latitude", "acq_date", "confidence"} <= set(mentah.columns):
        raise FirmsError("Format data dari NASA FIRMS tidak dikenali.")
    return pd.DataFrame(
        {
            "lat": mentah["latitude"].astype(float),
            "lon": mentah["longitude"].astype(float),
            "waktu_utc": pd.to_datetime(
                mentah["acq_date"] + mentah["acq_time"].str.zfill(4), format="%Y-%m-%d%H%M"
            ),
            "confidence": mentah["confidence"].map(normalkan_confidence),
            "frp": mentah["frp"].astype(float),
            "satelit": mentah["satellite"].replace(_NAMA_SATELIT),
        }
    )


@st.cache_data(ttl=config.CACHE_FIRMS_DETIK, show_spinner=False, max_entries=32)
def _unduh(map_key: str, sumber: str, hari: int, mulai: str) -> pd.DataFrame:
    """Satu permintaan ke FIRMS, termasuk penentuan wilayah tiap titik."""
    url = f"{_URL}/{map_key}/{sumber}/{config.BBOX_INDONESIA}/{hari}/{mulai}"
    # Pesan asli requests memuat URL berisi MAP_KEY, jadi tidak boleh diteruskan atau dicatat.
    try:
        respons = requests.get(url, timeout=config.TIMEOUT_FIRMS_DETIK)
    except requests.Timeout:
        raise FirmsError("NASA FIRMS terlalu lama merespons.") from None
    except requests.RequestException:
        raise FirmsError("Tidak bisa terhubung ke NASA FIRMS.") from None

    if "Invalid MAP_KEY" in respons.text[:200]:
        raise FirmsError("FIRMS_MAP_KEY ditolak NASA FIRMS. Pengelola aplikasi perlu memeriksanya.")
    if respons.status_code in (403, 429):
        raise FirmsError("Kuota NASA FIRMS sedang habis. Coba lagi sekitar 10 menit lagi.")
    if respons.status_code != 200:
        raise FirmsError(f"NASA FIRMS sedang bermasalah (kode {respons.status_code}).")
    return geo.tandai_wilayah(olah_csv(respons.text))


def _pecah_rentang(mulai: datetime, sampai: datetime) -> list[tuple[int, str]]:
    """Pecah rentang menjadi (jumlah hari, tanggal mulai) sesuai batas FIRMS."""
    potongan = []
    tanggal, akhir = mulai.date(), sampai.date()
    while tanggal <= akhir:
        hari = min(_HARI_PER_PERMINTAAN, (akhir - tanggal).days + 1)
        potongan.append((hari, tanggal.isoformat()))
        tanggal += timedelta(days=hari)
    return potongan


def ambil_titik_panas(hari: int) -> DataTitikPanas:
    """Titik panas di Indonesia selama ``hari`` x 24 jam terakhir.

    Dipakai jendela bergulir, bukan tanggal UTC, karena pergantian hari UTC
    jatuh pukul 07.00 WIB sehingga "hari ini" akan tampak kosong di pagi hari.
    """
    map_key = config.ambil_setelan("FIRMS_MAP_KEY")
    if not map_key:
        raise FirmsError("FIRMS_MAP_KEY belum diisi, jadi data titik panas belum tersedia.")

    sampai = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    mulai = sampai - timedelta(days=hari)
    geo.daftar_provinsi()  # muat batas wilayah dulu, agar tidak dimuat ganda oleh tiap thread
    rentang = _pecah_rentang(mulai, sampai)
    galat: FirmsError | None = None
    for kelompok in (config.SUMBER_UTAMA, config.SUMBER_CADANGAN):
        bagian, sukses, gagal = [], [], []
        # Paralel agar rentang 7 hari tetap di bawah target respons 10 detik.
        with ThreadPoolExecutor(max_workers=4) as pool:
            antrean = {
                sumber: [pool.submit(_unduh, map_key, sumber, *r) for r in rentang] for sumber in kelompok
            }
        for sumber, tugas in antrean.items():
            try:
                bagian.append(pd.concat([t.result() for t in tugas], ignore_index=True))
                sukses.append(sumber)
            except FirmsError as err:
                log.warning("FIRMS %s gagal: %s", sumber, err)
                gagal.append(sumber)
                galat = err
        if sukses:
            df = pd.concat(bagian, ignore_index=True)
            # Potongan yang kosong bisa mengubah tipe kolom, jadi ditegaskan lagi.
            df = df.astype({"lat": float, "lon": float, "frp": float, "waktu_utc": "datetime64[us]"})
            df = df[df["waktu_utc"] >= mulai].reset_index(drop=True)
            return DataTitikPanas(df, pd.Timestamp(mulai), pd.Timestamp(sampai), sukses, gagal)
    raise galat or FirmsError("Tidak ada sumber FIRMS yang diatur.")


def saring_confidence(df: pd.DataFrame, minimal: str) -> pd.DataFrame:
    """``minimal``: semua, sedang (sedang dan tinggi), atau tinggi."""
    if minimal == "semua":
        return df
    return df[df["confidence"].isin(TINGKAT[TINGKAT.index(minimal) :])]
