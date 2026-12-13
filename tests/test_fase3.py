"""Uji Fase 3 tanpa internet: embedding ditiru."""

import pytest

import config
from core import rag
from core.rag import IndeksPengetahuan, baca_dokumen, muat_potongan
from tools.registry import cari_pengetahuan

CONTOH = """---
topik: Contoh
sumber:
  a:
    nama: Lembaga A
    url: https://contoh.id
    tahun: 2026
---

## Judul satu

Isi pertama.
[[TODO: verifikasi nomor 12345]]

[sumber: a]

## Judul dua

[[TODO: belum ada isi]]
"""


class EmbeddingPalsu:
    """Vektor dari jumlah kata kunci, cukup untuk menguji urutan dan ambang."""

    kata = ("asap", "lapor", "titik", "sanksi")

    def _v(self, teks):
        return [teks.lower().count(k) + 1e-6 for k in self.kata]

    def embed_documents(self, daftar):
        return [self._v(t) for t in daftar]

    embed_query = _v


def test_todo_tidak_pernah_terindeks():
    hasil = baca_dokumen(CONTOH)
    assert [p.judul for p in hasil] == ["Judul satu"]
    assert "12345" not in hasil[0].isi and hasil[0].sumber[0].nama == "Lembaga A"


def test_bagian_tanpa_sumber_ditolak():
    with pytest.raises(rag.PengetahuanError):
        baca_dokumen(CONTOH.replace("[sumber: a]", ""))


def test_basis_pengetahuan_asli_valid():
    semua = muat_potongan()
    assert len(semua) > 30 and len(list(config.DIR_PENGETAHUAN.glob("*.md"))) == 6
    for p in semua:
        assert p.sumber and "TODO" not in p.isi and "[sumber" not in p.isi
        assert len(p.isi) <= config.UKURAN_POTONGAN


def test_cari_urut_dan_berambang():
    indeks = IndeksPengetahuan(muat_potongan(), EmbeddingPalsu())
    hasil = indeks.cari("sanksi", 4, 0.5)
    assert hasil and "sanksi" in hasil[0][0].teks_indeks.lower()
    assert [s for _, s in hasil] == sorted((s for _, s in hasil), reverse=True)
    assert indeks.cari("sanksi", 4, 1.1) == []


def test_tool_tanpa_hasil(monkeypatch):
    monkeypatch.setattr(rag, "cari_potongan", lambda q: [])
    assert cari_pengetahuan.invoke({"pertanyaan": "rendang"})["kode"] == "TIDAK_ADA_DI_BASIS_PENGETAHUAN"


def test_layanan_embedding_gagal(monkeypatch):
    def gagal(*_):
        raise RuntimeError("503 kunci-rahasia")

    monkeypatch.setenv("GEMINI_API_KEY", "kunci-rahasia")
    monkeypatch.setattr(rag, "_buat_indeks", gagal)
    hasil = cari_pengetahuan.invoke({"pertanyaan": "dampak asap bagi kesehatan"})
    assert hasil["status"] == "ok" and hasil["metode"] == "kata kunci" and "kunci-rahasia" not in str(hasil)
    # Tanpa kecocokan, jangan mengaku datanya tidak ada; layanannya yang sedang gagal.
    hasil = cari_pengetahuan.invoke({"pertanyaan": "resep rendang"})
    assert hasil["kode"] == "PENGETAHUAN" and "kunci-rahasia" not in str(hasil)


def test_embedding_sehat_tidak_memakai_cadangan(monkeypatch):
    def dilarang(_):
        raise AssertionError("cadangan tidak boleh dipakai")

    monkeypatch.setattr(rag, "cari_potongan", lambda q: [(muat_potongan()[0], 0.9)])
    monkeypatch.setattr(rag, "cari_potongan_kata", dilarang)
    assert cari_pengetahuan.invoke({"pertanyaan": "titik panas"})["metode"] == "kemiripan makna"


class EmbeddingHitung(EmbeddingPalsu):
    """Mencatat teks yang benar-benar dikirim ke layanan."""

    def __init__(self):
        self.terkirim = []

    def embed_documents(self, daftar):
        self.terkirim += daftar
        return super().embed_documents(daftar)


def test_vektor_dipakai_ulang_setelah_aplikasi_dinyalakan_lagi(tmp_path):
    berkas, asli = tmp_path / "v.npz", EmbeddingHitung()
    pertama = rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap", "lapor"])
    kedua = rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap", "lapor"])
    assert asli.terkirim == ["asap", "lapor"]
    assert kedua == [pytest.approx(v) for v in pertama]


def test_hanya_teks_yang_berubah_dikirim(tmp_path):
    berkas, asli = tmp_path / "v.npz", EmbeddingHitung()
    rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap", "lapor"])
    hasil = rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap", "sanksi"])
    assert asli.terkirim == ["asap", "lapor", "sanksi"] and hasil[1] == pytest.approx(asli._v("sanksi"))
    rag.VektorTersimpan(asli, "model-lain", berkas).embed_documents(["asap"])
    assert asli.terkirim[-1] == "asap"  # vektor model lain tidak boleh tercampur


@pytest.mark.parametrize("isi", [b"", b"rusak", b"PK rusak"])
def test_berkas_vektor_rusak_dibuat_ulang(tmp_path, isi):
    berkas, asli = tmp_path / "v.npz", EmbeddingHitung()
    berkas.write_bytes(isi)
    assert rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap"])
    rag.VektorTersimpan(asli, "m", berkas).embed_documents(["asap"])
    assert asli.terkirim == ["asap"]


def test_folder_tidak_bisa_ditulis_tetap_jalan(tmp_path):
    berkas = tmp_path / "tidak_ada" / "v.npz"
    assert rag.VektorTersimpan(EmbeddingHitung(), "m", berkas).embed_documents(["asap"])
