"""Pencarian kata kunci (BM25) tanpa internet: cadangan saat layanan embedding Gemini gagal.

Kurang peka makna dibanding embedding, tetapi tidak memakai kuota sama sekali.
"""

import math
import re
from collections import Counter

from tools import geo

_K1, _B = 1.5, 0.75
_BOBOT_JUDUL = 3
# Bagian minimal dari bobot kata pertanyaan yang harus ditemukan. Dikalibrasi di tests/test_cari_kata.py.
AMBANG_CAKUPAN = 0.4

_KATA_UMUM = frozenset(
    """ada adalah aja aku anda apa apakah atau bagaimana banget bagi bahwa bisa buat cara dalam dan dapat
    dari dengan di dong enaknya gimana hal harus hari ini itu iya jadi jika juga kalau kalo kami kamu karena
    kapan ke kenapa kita lagi lalu maksud mana mau melakukan lakukan mengapa nggak oleh pada paling perlu pun saat
    saja sama sampai sangat saya sebaiknya sedang sekarang seperti siapa sih sudah supaya tentang terus tidak
    tolong untuk yaitu yang gue dia mereka para sebuah suatu akan agar ya loh kok deh nih tuh informasi
    tebal jelaskan berikut secara menurut fungsi""".split()
)
# Kata sehari-hari -> kata yang dipakai di basis pengetahuan.
_SAMA_ARTI = {
    "hukum": "sanksi", "pidana": "sanksi", "denda": "sanksi", "penjara": "sanksi", "ancam": "sanksi",
    "kontak": "lapor", "nomor": "lapor", "telepon": "lapor", "hubung": "lapor", "telpon": "lapor", "adu": "lapor",
    "hotspot": "panas", "anak": "balita", "bayi": "balita", "tua": "lansia", "kabut": "asap",
    "karhutla": "bakar", "api": "bakar", "legal": "larang", "izin": "larang", "boleh": "larang", "percaya": "confidence",
    "polusi": "asap", "napas": "sesak",
}  # fmt: skip
_AWALAN = re.compile(
    r"^(?:(?:memper|diper|penge|menge|meng|peng|meny|peny|mem|pem|men|pen|ber|ter|per|me|pe|di|ke|se)(?=\w{4,}))"
)
_AKHIRAN = re.compile(r"(?<=\w{4})(?:kannya|annya|nya|kan|lah|kah|an)$")


def _dasar(kata: str) -> str:
    """Kata dasar kira-kira; cukup karena pertanyaan dan dokumen diolah dengan cara yang sama."""
    kata = _AWALAN.sub("", _AKHIRAN.sub("", kata))
    return _SAMA_ARTI.get(kata, kata)


def pecah_kata(teks: str) -> list[str]:
    semua = re.findall(r"[a-z]{3,}|\d{2,}", teks.lower())
    return [_dasar(k) for k in semua if k not in _KATA_UMUM]


class IndeksKata:
    """Indeks BM25 atas pasangan (judul, isi)."""

    def __init__(self, dokumen: list[tuple[str, str]]):
        self._provinsi = [geo.provinsi_disebut(judul) for judul, _ in dokumen]
        self._hitung = [Counter(pecah_kata(judul) * _BOBOT_JUDUL + pecah_kata(isi)) for judul, isi in dokumen]
        self._panjang = [sum(h.values()) for h in self._hitung]
        self._rata = sum(self._panjang) / len(self._panjang)
        self._df = Counter(k for h in self._hitung for k in h)

    def _idf(self, kata: str) -> float:
        n = self._df[kata]
        return math.log(1 + (len(self._hitung) - n + 0.5) / (n + 0.5))

    def cari(self, pertanyaan: str, k: int) -> list[tuple[int, float]]:
        """Nomor dokumen dan cakupannya (0-1), dari yang paling cocok."""
        provinsi = geo.provinsi_disebut(pertanyaan)
        kata = set(pecah_kata(pertanyaan)) - set(pecah_kata(provinsi or ""))
        if not kata:
            return []
        total = sum(map(self._idf, kata))
        temuan = []
        for nomor, hitung in enumerate(self._hitung):
            if self._provinsi[nomor] and self._provinsi[nomor] != provinsi:
                continue  # kontak provinsi lain menyesatkan
            kena = [w for w in kata if w in hitung]
            cakupan = sum(map(self._idf, kena)) / total
            if not kena or cakupan < AMBANG_CAKUPAN:
                continue
            norma = _K1 * (1 - _B + _B * self._panjang[nomor] / self._rata)
            nilai = sum(self._idf(w) * hitung[w] * (_K1 + 1) / (hitung[w] + norma) for w in kena)
            sesuai = bool(provinsi) and self._provinsi[nomor] == provinsi
            temuan.append((sesuai, nilai, nomor, cakupan))
        temuan.sort(reverse=True)
        return [(nomor, cakupan) for _, _, nomor, cakupan in temuan[:k]]
