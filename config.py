"""Konfigurasi terpusat Si Jaga Api."""

import os
from pathlib import Path

import streamlit as st

NAMA_APP = "Si Jaga Api"
SLOGAN = "Chatbot Pantau Karhutla"
IKON = "🔥"

KELOMPOK = "Ryodit Icikiwir"
ANGGOTA = ("Muhammad Satrio Pratama", "Raditya Raihan")
INSTITUSI = "Fakultas Sains dan Teknologi, UIN Sunan Gunung Djati Bandung"

MODEL_BAWAAN = "models/gemini-3.5-flash-lite"
MODEL_CADANGAN = "models/gemini-3.1-flash-lite"  # dipakai jika model utama sibuk
TIMEOUT_LLM_DETIK = 30
PERCOBAAN_LLM = 2

# Jumlah pesan terakhir yang dikirim ke LLM, agar token tidak terus membengkak.
MAKS_PESAN_RIWAYAT = 20

# Batas putaran LLM -> tool -> LLM untuk satu pertanyaan.
MAKS_ITERASI_TOOL = 4

DIR_DATA = Path(__file__).resolve().parent / "data"

# RAG. Ambang skor dikalibrasi dari pertanyaan relevan dan tidak relevan.
DIR_PENGETAHUAN = Path(__file__).resolve().parent / "knowledge"
BERKAS_VEKTOR = DIR_DATA / "vektor_pengetahuan.npz"  # hasil embedding, agar kuota tidak terbuang
MODEL_EMBEDDING = "models/gemini-embedding-001"
UKURAN_POTONGAN = 800
TUMPANG_TINDIH = 100
JUMLAH_POTONGAN = 4
AMBANG_SKOR = 0.64

# NASA FIRMS. Suomi NPP (VIIRS_SNPP_NRT) sengaja tidak dipakai: datanya berhenti
# 2 November 2026, sehingga API selalu membalas kosong seolah tidak ada titik panas.
SUMBER_UTAMA = ("VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT")
SUMBER_CADANGAN = ("MODIS_NRT",)
BBOX_INDONESIA = "94,-11,141.1,6.1"  # barat,selatan,timur,utara
TIMEOUT_FIRMS_DETIK = 15
CACHE_FIRMS_DETIK = 1800
MAKS_HARI = 7
MAKS_RADIUS_KM = 200
MAKS_TITIK_RINCIAN = 5

# Pemeriksaan status koneksi di sidebar.
TIMEOUT_STATUS_DETIK = 6
CACHE_STATUS_DETIK = 300

# Tampilan. Nomor kontak sama dengan knowledge/pelaporan_kontak_darurat.md.
TELEPON_POSKO = "021-5704618"
WA_POSKO = "0813-1003-5000"
CONTOH_PERTANYAAN = (
    "Ada titik panas di Riau hari ini?",
    "Provinsi mana yang paling banyak titik panas 3 hari terakhir?",
    "Asapnya mulai tebal dan aku punya balita. Harus gimana?",
    "Aku di Kalimantan Tengah, kalau lihat kebakaran lahan lapor ke mana?",
    "Apa hukuman membakar lahan?",
    "Apa itu titik panas, dan apakah pasti kebakaran?",
)

# Nilai contoh di secrets.toml.example, dianggap sama dengan belum diisi.
_PLACEHOLDER = "isi_di_sini"


def ambil_setelan(nama: str, bawaan: str = "") -> str:
    """Ambil setelan dari environment variable, lalu dari st.secrets.

    Mengembalikan ``bawaan`` jika setelan tidak ada atau masih berisi placeholder.
    """
    nilai = os.getenv(nama, "").strip()
    if not nilai:
        try:
            nilai = str(st.secrets.get(nama, "")).strip()
        except st.errors.StreamlitSecretNotFoundError:  # secrets.toml belum dibuat atau salah format
            nilai = ""
    return bawaan if nilai in ("", _PLACEHOLDER) else nilai
