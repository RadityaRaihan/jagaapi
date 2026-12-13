"""RAG: memuat basis pengetahuan, membuat indeks FAISS, dan mencari potongan relevan.

Jika layanan embedding gagal (misalnya kuota habis), pencarian beralih ke kata kunci.
"""

import hashlib
import logging
import os
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np
import streamlit as st
import yaml
from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

import config
from core.cari_kata import IndeksKata

log = logging.getLogger(__name__)

_POLA_SUMBER = re.compile(r"^\[sumber:\s*(.+?)\]\s*$", re.MULTILINE)
_POLA_TODO = re.compile(r"^.*\[\[TODO.*$", re.MULTILINE)


class PengetahuanError(RuntimeError):
    """Basis pengetahuan tidak bisa dipakai. Pesannya aman ditampilkan."""


@dataclass(frozen=True)
class Sumber:
    nama: str
    url: str
    tahun: int


@dataclass(frozen=True)
class Potongan:
    """Satu potongan dokumen beserta sumbernya."""

    topik: str
    judul: str
    isi: str
    sumber: tuple[Sumber, ...]

    @property
    def teks_indeks(self) -> str:
        """Judul ikut diindeks karena bunyinya mirip pertanyaan pengguna."""
        return f"{self.topik} - {self.judul}\n{self.isi}"


def baca_dokumen(teks: str) -> list[Potongan]:
    """Pecah satu berkas Markdown per judul, lalu per ukuran potongan.

    Baris bertanda ``[[TODO`` dibuang, sehingga fakta yang belum diverifikasi
    tidak pernah sampai ke LLM.
    """
    _, kepala, isi = teks.split("---\n", 2)
    meta = yaml.safe_load(kepala)
    daftar = {
        kode: Sumber(s["nama"], s["url"] or "", int(s["tahun"])) for kode, s in meta["sumber"].items()
    }
    per_judul = MarkdownHeaderTextSplitter([("##", "judul")])
    per_ukuran = RecursiveCharacterTextSplitter(
        chunk_size=config.UKURAN_POTONGAN, chunk_overlap=config.TUMPANG_TINDIH
    )
    hasil = []
    for bagian in per_judul.split_text(_POLA_TODO.sub("", isi)):
        cocok = _POLA_SUMBER.search(bagian.page_content)
        bersih = _POLA_SUMBER.sub("", bagian.page_content).strip()
        if not bersih:  # hanya berisi TODO
            continue
        judul = bagian.metadata.get("judul", meta["topik"])
        if not cocok:
            raise PengetahuanError(f"Bagian '{judul}' belum mencantumkan sumber.")
        sumber = tuple(daftar[kode.strip()] for kode in cocok[1].split(","))
        hasil += [Potongan(meta["topik"], judul, p, sumber) for p in per_ukuran.split_text(bersih)]
    return hasil


def muat_potongan() -> list[Potongan]:
    """Baca seluruh berkas di folder ``knowledge/``."""
    hasil = []
    for berkas in sorted(config.DIR_PENGETAHUAN.glob("*.md")):
        hasil += baca_dokumen(berkas.read_text(encoding="utf-8"))
    if not hasil:
        raise PengetahuanError("Basis pengetahuan kosong.")
    return hasil


def _matriks(vektor: list[list[float]]) -> np.ndarray:
    """Vektor satuan, sehingga inner product FAISS sama dengan kemiripan kosinus."""
    m = np.asarray(vektor, dtype="float32")
    faiss.normalize_L2(m)
    return m


class VektorTersimpan(Embeddings):
    """Embedding yang menyimpan vektor dokumen ke berkas.

    Hanya teks yang baru atau berubah yang dikirim ke Gemini, sehingga menyalakan
    ulang aplikasi tidak menghabiskan kuota harian.
    """

    def __init__(self, asli: Embeddings, model: str, berkas: Path):
        self._asli, self._model, self._berkas = asli, model, berkas

    def _sidik(self, teks: str) -> str:
        return hashlib.sha256(f"{self._model}\n{teks}".encode()).hexdigest()

    def _baca(self) -> dict[str, list[float]]:
        try:
            with np.load(self._berkas, allow_pickle=False) as isi:
                return dict(zip(isi["sidik"].tolist(), isi["vektor"].tolist(), strict=True))
        except FileNotFoundError:
            return {}
        except (OSError, EOFError, ValueError, KeyError, zipfile.BadZipFile):
            log.warning("Berkas vektor rusak, dibuat ulang.")
            return {}

    def _tulis(self, vektor: dict[str, list[float]]) -> None:
        sementara = self._berkas.with_suffix(".tmp")
        try:
            with sementara.open("wb") as f:
                np.savez_compressed(
                    f, sidik=np.array(list(vektor)), vektor=np.asarray(list(vektor.values()), dtype="float32")
                )
            os.replace(sementara, self._berkas)  # berkas lama tidak pernah setengah tertimpa
        except OSError:
            log.warning("Berkas vektor tidak bisa ditulis; aplikasi tetap jalan.")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        sidik = [self._sidik(t) for t in texts]
        ada = self._baca()
        belum = {s: t for s, t in zip(sidik, texts, strict=True) if s not in ada}
        if belum:
            baru = self._asli.embed_documents(list(belum.values()))
            ada |= dict(zip(belum, baru, strict=True))
            self._tulis({s: ada[s] for s in sidik})
        return [ada[s] for s in sidik]

    def embed_query(self, text: str) -> list[float]:
        return self._asli.embed_query(text)


class IndeksPengetahuan:
    """Indeks FAISS di memori atas seluruh potongan dokumen."""

    def __init__(self, potongan: list[Potongan], embedding: Embeddings):
        self._potongan = potongan
        self._embedding = embedding
        vektor = _matriks(embedding.embed_documents([p.teks_indeks for p in potongan]))
        self._indeks = faiss.IndexFlatIP(vektor.shape[1])
        self._indeks.add(vektor)

    def cari(self, pertanyaan: str, k: int, ambang: float) -> list[tuple[Potongan, float]]:
        """Paling banyak ``k`` potongan dengan skor minimal ``ambang``."""
        skor, nomor = self._indeks.search(_matriks([self._embedding.embed_query(pertanyaan)]), k)
        return [(self._potongan[n], float(s)) for s, n in zip(skor[0], nomor[0]) if n >= 0 and s >= ambang]


@st.cache_resource(show_spinner=False)
def _buat_indeks(api_key: str, model: str) -> IndeksPengetahuan:
    embedding = GoogleGenerativeAIEmbeddings(model=model, google_api_key=api_key)
    return IndeksPengetahuan(muat_potongan(), VektorTersimpan(embedding, model, config.BERKAS_VEKTOR))


def cari_potongan(pertanyaan: str) -> list[tuple[Potongan, float]]:
    """Cari potongan yang relevan. Melempar ``PengetahuanError`` jika layanan gagal."""
    api_key = config.ambil_setelan("GEMINI_API_KEY")
    if not api_key:
        raise PengetahuanError("GEMINI_API_KEY belum diisi.")
    try:
        indeks = _buat_indeks(api_key, config.MODEL_EMBEDDING)
        return indeks.cari(pertanyaan, config.JUMLAH_POTONGAN, config.AMBANG_SKOR)
    except PengetahuanError:
        raise
    except Exception as err:
        log.warning("Pencarian pengetahuan gagal: %s", type(err).__name__)
        raise PengetahuanError("Basis pengetahuan sedang tidak bisa diakses. Coba lagi sebentar lagi.") from None


@st.cache_resource(show_spinner=False)
def _buat_indeks_kata() -> tuple[list[Potongan], IndeksKata]:
    potongan = muat_potongan()
    return potongan, IndeksKata([(p.judul, p.isi) for p in potongan])


def cari_potongan_kata(pertanyaan: str) -> list[tuple[Potongan, float]]:
    """Cadangan tanpa internet: cocokkan kata kunci. Skornya cakupan kata, bukan kemiripan makna."""
    potongan, indeks = _buat_indeks_kata()
    return [(potongan[n], skor) for n, skor in indeks.cari(pertanyaan, config.JUMLAH_POTONGAN)]
