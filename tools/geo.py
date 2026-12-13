"""Urusan lokasi: nama wilayah, batas kab/kota, jarak, dan zona waktu."""

import difflib
import json
import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import shape

import config

_ALIAS_PROVINSI = {
    "babel": "Kepulauan Bangka Belitung",
    "bangka belitung": "Kepulauan Bangka Belitung",
    "di yogyakarta": "Daerah Istimewa Yogyakarta",
    "diy": "Daerah Istimewa Yogyakarta",
    "yogyakarta": "Daerah Istimewa Yogyakarta",
    "jogja": "Daerah Istimewa Yogyakarta",
    "dki jakarta": "Daerah Khusus Ibukota Jakarta",
    "daerah khusus jakarta": "Daerah Khusus Ibukota Jakarta",
    "jakarta": "Daerah Khusus Ibukota Jakarta",
    "jabar": "Jawa Barat",
    "jateng": "Jawa Tengah",
    "jatim": "Jawa Timur",
    "kalbar": "Kalimantan Barat",
    "kalsel": "Kalimantan Selatan",
    "kaltara": "Kalimantan Utara",
    "kalteng": "Kalimantan Tengah",
    "kaltim": "Kalimantan Timur",
    "kepri": "Kepulauan Riau",
    "malut": "Maluku Utara",
    "ntb": "Nusa Tenggara Barat",
    "ntt": "Nusa Tenggara Timur",
    "sulbar": "Sulawesi Barat",
    "sulsel": "Sulawesi Selatan",
    "sulteng": "Sulawesi Tengah",
    "sultra": "Sulawesi Tenggara",
    "sulut": "Sulawesi Utara",
    "sumbar": "Sumatera Barat",
    "sumsel": "Sumatera Selatan",
    "sumut": "Sumatera Utara",
}

_WITA = {
    "Bali", "Nusa Tenggara Barat", "Nusa Tenggara Timur",
    "Kalimantan Selatan", "Kalimantan Timur", "Kalimantan Utara",
    "Sulawesi Barat", "Sulawesi Selatan", "Sulawesi Tengah",
    "Sulawesi Tenggara", "Sulawesi Utara", "Gorontalo",
}  # fmt: skip

RADIUS_BUMI_KM = 6371.0


@dataclass(frozen=True)
class Tempat:
    """Titik acuan untuk pencarian radius."""

    nama: str
    provinsi: str
    lat: float
    lon: float
    acuan: str


@dataclass(frozen=True)
class _Batas:
    geometri: np.ndarray
    provinsi: np.ndarray
    kabkota: np.ndarray
    pohon: shapely.STRtree


@lru_cache(maxsize=1)
def _muat_batas() -> _Batas:
    with open(config.DIR_DATA / "kabkota.geojson", encoding="utf-8") as f:
        fitur = json.load(f)["features"]
    geometri = np.array([shape(f["geometry"]) for f in fitur], dtype=object)
    return _Batas(
        geometri,
        np.array([f["properties"]["provinsi"] for f in fitur], dtype=object),
        np.array([f["properties"]["kabkota"] for f in fitur], dtype=object),
        shapely.STRtree(geometri),
    )


@lru_cache(maxsize=1)
def _muat_kota() -> pd.DataFrame:
    return pd.read_csv(config.DIR_DATA / "kota_acuan.csv")


def pohon_wilayah() -> shapely.STRtree:
    """Indeks ruang batas kab/kota."""
    return _muat_batas().pohon


def daftar_provinsi() -> list[str]:
    return sorted(set(_muat_batas().provinsi))


def kotak_wilayah(provinsi: str, kabkota: tuple[str, ...] = ()) -> tuple[float, float, float, float]:
    """Kotak pembatas provinsi atau kab/kota: barat, selatan, timur, utara."""
    batas = _muat_batas()
    pilih = batas.provinsi == provinsi
    if kabkota:
        pilih &= np.isin(batas.kabkota, kabkota)
    return tuple(float(x) for x in shapely.total_bounds(batas.geometri[pilih]))


def _rapikan(nama: str) -> str:
    teks = re.sub(r"[^a-z0-9 ]", " ", nama.lower())
    teks = re.sub(r"\bsumatra\b", "sumatera", teks)
    teks = re.sub(r"^\s*(provinsi|prov)\b", "", teks)
    return " ".join(teks.split())


def _kunci_kota(nama: str) -> str:
    """'Kota Palangka Raya' dan 'Palangkaraya' menghasilkan kunci yang sama."""
    teks = re.sub(r"^(kota|kabupaten|kab)\s+", "", _rapikan(nama))
    return teks.replace(" ", "")


def cocokkan_provinsi(nama: str) -> str | None:
    """Nama resmi provinsi, atau ``None`` jika tidak dikenal."""
    rapi = _rapikan(nama)
    if rapi in _ALIAS_PROVINSI:
        return _ALIAS_PROVINSI[rapi]
    return next((p for p in daftar_provinsi() if p.lower() == rapi), None)


def provinsi_disebut(teks: str) -> str | None:
    """Provinsi yang paling akhir disebut dalam ``teks``, lewat nama resmi atau singkatannya."""
    nama = {p.lower(): p for p in daftar_provinsi()} | _ALIAS_PROVINSI
    # Nama terpanjang dicoba dulu, agar "Kepulauan Riau" tidak terbaca sebagai "Riau".
    pola = "|".join(re.escape(n) for n in sorted(nama, key=len, reverse=True))
    ketemu = re.findall(rf"\b(?:{pola})\b", _rapikan(teks))
    return nama[ketemu[-1]] if ketemu else None


def saran_provinsi(nama: str) -> list[str]:
    """Nama provinsi yang mirip, untuk ditawarkan kembali ke pengguna."""
    pilihan = {p.lower(): p for p in daftar_provinsi()}
    return [pilihan[m] for m in difflib.get_close_matches(_rapikan(nama), pilihan, n=3, cutoff=0.6)]


def cocokkan_kabkota(nama: str, provinsi: str) -> list[str]:
    """Nama resmi kab/kota di ``provinsi``. 'Bandung' cocok dengan kota dan kabupatennya."""
    batas = _muat_batas()
    calon = batas.kabkota[batas.provinsi == provinsi]
    rapi = _rapikan(nama)
    if rapi.startswith("kota "):
        calon = [k for k in calon if k.startswith("Kota ")]
    elif rapi.startswith(("kabupaten ", "kab ")):
        calon = [k for k in calon if not k.startswith("Kota ")]
    return [k for k in calon if _kunci_kota(k) == _kunci_kota(nama)]


def cari_tempat(nama: str, provinsi: str = "") -> list[Tempat]:
    """Cari kota, lalu kabupaten, dengan nama yang sama persis.

    Satu calon per provinsi. Hasil lebih dari satu berarti namanya ambigu.
    """
    kunci = _kunci_kota(nama)
    calon: dict[str, Tempat] = {}
    kota = _muat_kota()
    for k in kota[kota["nama"].map(_kunci_kota) == kunci].itertuples():
        calon.setdefault(k.provinsi, Tempat(k.nama, k.provinsi, k.lat, k.lon, "pusat kota"))
    batas = _muat_batas()
    for i, kab in enumerate(batas.kabkota):
        if _kunci_kota(kab) == kunci and batas.provinsi[i] not in calon:
            titik = batas.geometri[i].representative_point()
            calon[batas.provinsi[i]] = Tempat(
                kab, batas.provinsi[i], titik.y, titik.x, "titik di tengah wilayah kab/kota"
            )
    return [t for p, t in calon.items() if not provinsi or p == provinsi]


def saran_kota(nama: str) -> list[str]:
    nama_kota = [*_muat_kota()["nama"], *_muat_batas().kabkota]
    pilihan = {_kunci_kota(n): n for n in nama_kota}
    return [pilihan[m] for m in difflib.get_close_matches(_kunci_kota(nama), pilihan, n=3, cutoff=0.7)]


def tandai_wilayah(df: pd.DataFrame) -> pd.DataFrame:
    """Tambahkan kolom provinsi dan kabkota; buang titik di luar Indonesia."""
    batas = _muat_batas()
    titik = shapely.points(df["lon"].to_numpy(float), df["lat"].to_numpy(float))
    i_titik, i_wilayah = batas.pohon.query(titik, predicate="intersects")
    # Titik tepat di garis batas bisa cocok dengan dua wilayah; ambil satu saja.
    i_titik, pertama = np.unique(i_titik, return_index=True)
    i_wilayah = i_wilayah[pertama]
    hasil = df.iloc[i_titik].copy()
    hasil["provinsi"] = batas.provinsi[i_wilayah]
    hasil["kabkota"] = batas.kabkota[i_wilayah]
    return hasil.reset_index(drop=True)


def jarak_km(lat: float, lon: float, lat2, lon2):
    """Jarak haversine dari satu titik ke satu atau banyak titik."""
    a1, a2 = np.radians(lat), np.radians(lat2)
    dlon = np.radians(np.asarray(lon2) - lon)
    h = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin(dlon / 2) ** 2
    return 2 * RADIUS_BUMI_KM * np.arcsin(np.sqrt(h))


def zona_waktu(provinsi: str) -> tuple[str, int]:
    """Singkatan zona waktu dan selisih jamnya dari UTC."""
    if provinsi.startswith(("Papua", "Maluku")):
        return "WIT", 9
    return ("WITA", 8) if provinsi in _WITA else ("WIB", 7)


def waktu_lokal(utc: pd.Timestamp, provinsi: str) -> str:
    nama, jam = zona_waktu(provinsi)
    return f"{utc + pd.Timedelta(hours=jam):%d-%m-%Y %H:%M} {nama}"
