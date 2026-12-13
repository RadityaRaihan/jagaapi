"""Uji pencarian kata kunci, cadangan saat kuota embedding habis. Memakai basis pengetahuan asli."""

import pytest

from core import rag


def judul(pertanyaan):
    return [p.judul for p, _ in rag.cari_potongan_kata(pertanyaan)]


@pytest.mark.parametrize(
    ("pertanyaan", "harapan"),
    [
        ("Apa hukuman membakar lahan?", "Apa sanksi atau hukuman pidana membakar lahan?"),
        ("Boleh tidak membakar lahan sendiri? Sanksinya apa?", "Apakah membakar lahan dilarang?"),
        ("Apa itu titik panas?", "Apa itu titik panas atau hotspot?"),
        ("Titik panas itu pasti kebakaran atau bukan?", "Apakah titik panas pasti kebakaran?"),
        ("perlindungan balita dari asap tebal dan ISPU", "Melindungi balita, ibu hamil, dan lansia dari asap"),
        ("cara membuka lahan tanpa membakar semak sisa tebasan", "Cuka kayu dari sisa tebasan"),
        ("Apa itu PLTB?", "Apa itu PLTB (pembukaan atau pengelolaan lahan tanpa bakar)?"),
        ("masker apa yang dipakai saat kabut asap", "Masker apa yang dipakai saat asap dan bagaimana cara memakainya?"),
        ("lapor kebakaran lahan ke mana", "Lapor kebakaran hutan dan lahan ke mana? (nasional)"),
    ],
)
def test_potongan_yang_tepat_ditemukan(pertanyaan, harapan):
    assert harapan in judul(pertanyaan)[:2]


@pytest.mark.parametrize("singkatan", ["Kalimantan Tengah", "Kalteng"])
def test_kontak_provinsi_yang_diminta_saja(singkatan):
    hasil = judul(f"nomor kontak lapor kebakaran di {singkatan}")
    assert "Kalimantan Tengah" in hasil[0]
    assert not any(lain in j for j in hasil for lain in ("Riau", "Jambi", "Kalimantan Barat"))


def test_provinsi_tanpa_data_mendapat_kontak_nasional():
    assert "Lapor karhutla dan nomor BPBD di provinsi lain" in judul("lapor kebakaran di Jawa Barat")


@pytest.mark.parametrize(
    "pertanyaan",
    ["resep rendang", "cara menghitung pajak motor", "puisi cinta", "harga saham", "angka ISPU Palangka Raya sekarang", "", "??"],
)
def test_pertanyaan_tanpa_jawaban_kosong(pertanyaan):
    assert judul(pertanyaan) == []
