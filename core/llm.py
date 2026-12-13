"""Inisialisasi model Gemini dan penerjemahan kesalahannya."""

import logging
from collections.abc import Callable
from typing import TypeVar

import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI

import config


log = logging.getLogger(__name__)
T = TypeVar("T")


class KunciTidakAda(RuntimeError):
    """GEMINI_API_KEY belum diisi."""


@st.cache_resource(show_spinner=False)
def _buat_llm(model: str, api_key: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=model,
        api_key=api_key,
        timeout=config.TIMEOUT_LLM_DETIK,
        max_retries=config.PERCOBAAN_LLM,
    )


def ambil_llm(model: str = "") -> ChatGoogleGenerativeAI:
    """Kembalikan klien Gemini. Melempar ``KunciTidakAda`` jika kunci belum diisi."""
    api_key = config.ambil_setelan("GEMINI_API_KEY")
    if not api_key:
        raise KunciTidakAda("GEMINI_API_KEY belum diisi")
    return _buat_llm(model or config.ambil_setelan("GEMINI_MODEL", config.MODEL_BAWAAN), api_key)


def _layak_dialihkan(err: Exception) -> bool:
    """Gangguan di sisi Gemini yang bisa diatasi dengan pindah model."""
    teks = f"{type(err).__name__} {err}".lower()
    return any(k in teks for k in ("429", "resource_exhausted", "503", "unavailable", "overloaded", "timeout", "timed out", "deadline"))


def dengan_cadangan(kerja: Callable[[ChatGoogleGenerativeAI], T]) -> T:
    """Jalankan ``kerja`` dengan model utama, lalu model cadangan jika Gemini sibuk."""
    try:
        return kerja(ambil_llm())
    except KunciTidakAda:
        raise
    except Exception as err:
        if not _layak_dialihkan(err):
            raise
        log.warning("Model utama gagal (%s), pindah ke %s", type(err).__name__, config.MODEL_CADANGAN)
        return kerja(ambil_llm(config.MODEL_CADANGAN))


def pesan_ramah(err: Exception) -> str:
    """Ubah kesalahan teknis menjadi pesan yang dimengerti pengguna."""
    teks = f"{type(err).__name__} {err}".lower()
    if "429" in teks or "resource_exhausted" in teks:
        return "Kuota layanan AI sedang habis. Coba lagi beberapa menit lagi, ya."
    if any(k in teks for k in ("api key", "api_key", "401", "403")):
        return "Kunci API Gemini ditolak. Pengelola aplikasi perlu memeriksa `GEMINI_API_KEY`."
    if any(k in teks for k in ("timeout", "timed out", "deadline")):
        return "Layanan AI terlalu lama merespons. Coba kirim ulang pertanyaanmu."
    if any(k in teks for k in ("503", "unavailable", "overloaded")):
        return "Layanan AI sedang sibuk. Coba lagi sebentar lagi, ya."
    return "Maaf, terjadi gangguan saat memproses pertanyaanmu. Coba lagi, ya."
