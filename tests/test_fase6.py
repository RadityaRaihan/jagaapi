"""Uji skrip evaluasi. Tanpa internet dan tanpa kuota Gemini."""

import re
from collections import Counter

import pandas as pd
import pytest
from langchain_core.messages import AIMessage, HumanMessage

from core.agent import PanggilanTool, lengkapi_lokasi
from eval import run_eval
from tools import geo
from tools.registry import SEMUA_TOOL

PANGGIL = [PanggilanTool("cari_titik_panas", {"provinsi": "Riau", "hari": 3}, "{}")]


def test_kasus_lengkap():
    kasus = run_eval.muat_kasus()
    per_kategori = Counter(k["kategori"] for k in kasus)
    assert len(per_kategori) == 6 and min(per_kategori.values()) >= 2
    assert len({k["id"] for k in kasus}) == len(kasus)
    nama = {t.name for t in SEMUA_TOOL} | {""}
    for k in kasus:
        assert len(k["cek"]) == len(k["giliran"]) and k["expected"] and k["kriteria_lulus"]
        for c in k["cek"]:
            assert c.get("tool", "") in nama and set(c) <= {"tool", "argumen", "ada", "dilarang"}
            [re.compile(p) for p in c.get("ada", []) + c.get("dilarang", [])]


def test_periksa():
    cek = {"tool": "cari_titik_panas", "argumen": {"hari": 3}, "ada": ["firms"], "dilarang": [r"\baman\b"]}
    assert run_eval.periksa(cek, "Sumber FIRMS, keamanan", PANGGIL) == []
    assert len(run_eval.periksa(cek, "Aman", [])) == 3
    assert "argumen" in run_eval.periksa({"tool": "cari_titik_panas", "argumen": {"hari": 1}}, "", PANGGIL)[0]
    assert run_eval.periksa({"tool": ""}, "", PANGGIL) and not run_eval.periksa({}, "", PANGGIL)


def test_laporan_mempertahankan_isian_manual(tmp_path):
    kasus = run_eval.muat_kasus()[0]
    g = {"tanya": "a|b", "jawab": "x\n\ny", "tool": [], "detik": 1.0, "masalah": ["kurang"]}
    baris = run_eval.susun_baris(kasus, {"waktu": "w", "giliran": [g, g]})
    assert baris["Cek otomatis"].startswith("Gagal: (1) kurang; (2)")
    baris[run_eval.KOLOM_STATUS] = "Sebagian"
    run_eval.tulis_laporan(pd.DataFrame([baris]), tmp_path / "h.md")
    teks = (tmp_path / "h.md").read_text(encoding="utf-8")
    assert "Sebagian" in teks and "a\\|b" in teks and "1 gagal" in teks


def test_hasil_lama_diarsipkan(tmp_path, monkeypatch):
    for nama in ("CSV", "MD", "MENTAH"):
        monkeypatch.setattr(run_eval, nama, tmp_path / getattr(run_eval, nama).name)
    monkeypatch.setattr(run_eval, "HASIL", tmp_path)
    monkeypatch.setattr(run_eval, "AKAR", tmp_path)
    monkeypatch.setattr(run_eval, "tulis_laporan", lambda df, tujuan: tujuan.write_text("md"))
    run_eval.CSV.write_text("isian manual", encoding="utf-8")
    run_eval.simpan(pd.DataFrame([{"ID": "B1"}]), [])
    (lama,) = tmp_path.glob("arsip/hasil_uji_sebelum_*.csv")
    assert lama.read_text(encoding="utf-8") == "isian manual"
    assert run_eval.baca_csv(run_eval.CSV)["ID"].tolist() == ["B1"] and len(list(tmp_path.glob("arsip/*/*"))) == 3


def test_csv_dari_excel(tmp_path):
    for nama, isi in [("a", "ID;S\nB1;é".encode("utf-8-sig")), ("b", "ID;S\nB1;é".encode("cp1252")), ("c", "ID,S\nB1,é".encode())]:
        (tmp_path / nama).write_bytes(isi)
        assert run_eval.baca_csv(tmp_path / nama).iloc[0].tolist() == ["B1", "é"]


@pytest.mark.parametrize("teks,harapan", [
    ("Ada api di Riau?", "Riau"), ("di kepulauan riau", "Kepulauan Riau"), ("Kalbar lalu kalteng?", "Kalimantan Tengah"),
    ("Riauw", None), ("halo", None),
])
def test_provinsi_disebut(teks, harapan):
    assert geo.provinsi_disebut(teks) == harapan


def test_lengkapi_lokasi_kontak():
    riwayat = [HumanMessage("Kalbar?"), AIMessage("Riau juga"), HumanMessage("Kalau di Kalteng?"), HumanMessage("lapor ke mana?")]

    def hasil(tanya, nama="cari_pengetahuan", pesan=riwayat):
        return lengkapi_lokasi({"name": nama, "args": {"pertanyaan": tanya}}, pesan)["args"]["pertanyaan"]

    assert hasil("kontak pelaporan karhutla") == "kontak pelaporan karhutla di Kalimantan Tengah"
    assert hasil("nomor BPBD Jambi") == "nomor BPBD Jambi"
    assert hasil("apa itu ISPU") == "apa itu ISPU"
    assert hasil("kontak", nama="lain") == "kontak" and hasil("kontak", pesan=[HumanMessage("hai")]) == "kontak"
