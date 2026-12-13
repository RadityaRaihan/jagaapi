"""Pemeriksaan koneksi Gemini dan FIRMS untuk sidebar. Tidak memakai kuota jawaban Gemini."""

from concurrent.futures import ThreadPoolExecutor

import requests
import streamlit as st

import config

_URL_GEMINI = "https://generativelanguage.googleapis.com/v1beta"
_URL_FIRMS = "https://firms.modaps.eosdis.nasa.gov/mapserver/mapkey_status/"

TERHUBUNG, BELUM_DIISI, DITOLAK, GANGGUAN = "terhubung", "kunci belum diisi", "kunci ditolak", "gangguan"
WARNA = {TERHUBUNG: "#6FD39B", BELUM_DIISI: "#9DB3A7", DITOLAK: "#FF6B4A", GANGGUAN: "#FFC24A"}


def _cek(kunci: str, url: str, **permintaan) -> str:
    if not kunci:
        return BELUM_DIISI
    try:
        kode = requests.get(url, timeout=config.TIMEOUT_STATUS_DETIK, **permintaan).status_code
    except requests.RequestException:  # pesannya bisa memuat kunci, jadi tidak dicatat
        return GANGGUAN
    if kode == 200:
        return TERHUBUNG
    return DITOLAK if kode in (400, 401, 403) else GANGGUAN


@st.cache_data(ttl=config.CACHE_STATUS_DETIK, show_spinner=False)
def periksa_koneksi() -> dict[str, str]:
    """Nama layanan -> status. Hasilnya disimpan sebentar agar halaman tetap ringan."""
    gemini = config.ambil_setelan("GEMINI_API_KEY")
    firms = config.ambil_setelan("FIRMS_MAP_KEY")
    model = config.ambil_setelan("GEMINI_MODEL", config.MODEL_BAWAAN)
    if not model.startswith("models/"):
        model = f"models/{model}"
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(_cek, gemini, f"{_URL_GEMINI}/{model}", headers={"x-goog-api-key": gemini})
        b = pool.submit(_cek, firms, _URL_FIRMS, params={"MAP_KEY": firms})
        return {"Gemini (AI)": a.result(), "NASA FIRMS (satelit)": b.result()}
