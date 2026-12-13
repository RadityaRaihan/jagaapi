"""Uji riwayat percakapan di sidebar. Tanpa internet dan tanpa kuota Gemini."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from streamlit.testing.v1 import AppTest

import config
import core.agent
from core import llm, percakapan, status
from core.agent import PanggilanTool
from tools import firms

APP = str(config.DIR_DATA.parent / "app.py")
KODE = "0" * 32


def obrolan(tanya, jawab="Jawaban."):
    return [HumanMessage(tanya), AIMessage(jawab)]


def test_judul_dari_pertanyaan_pertama():
    assert percakapan.judul_dari(obrolan("Ada titik panas di Riau?")) == "Ada titik panas di Riau?"
    panjang = percakapan.judul_dari(obrolan("Apa yang harus dilakukan ibu hamil saat kabut asap tebal di Pekanbaru"))
    assert panjang.endswith("...") and len(panjang) <= percakapan.PANJANG_JUDUL + 3
    assert percakapan.judul_dari([]) == "Percakapan baru"


def test_kode_hanya_buatan_sendiri():
    assert percakapan.kode_sah(percakapan.kode_baru())
    for jahat in (None, "", "../../secrets", "ABC", "0" * 31, "0" * 32 + "/x"):
        assert not percakapan.kode_sah(jahat)


def test_simpan_muat_utuh(tmp_path):
    daftar = {}
    proses = {1: [PanggilanTool("cari_titik_panas", {"provinsi": "Riau", "hari": 1}, '{"jumlah": 2}')]}
    percakapan.rekam(daftar, "a", obrolan("Titik panas Riau?"), proses)
    percakapan.rekam(daftar, "b", [], {})  # kosong tidak dicatat
    percakapan.simpan(KODE, daftar, tmp_path)
    hasil = percakapan.muat(KODE, tmp_path)
    assert list(hasil) == ["a"]
    assert [p.text for p in hasil["a"]["riwayat"]] == ["Titik panas Riau?", "Jawaban."]
    assert isinstance(hasil["a"]["riwayat"][0], HumanMessage)
    assert hasil["a"]["proses"] == proses


def test_file_rusak_dianggap_kosong(tmp_path):
    (tmp_path / f"{KODE}.json").write_text("{rusak", encoding="utf-8")
    assert percakapan.muat(KODE, tmp_path) == {}
    assert percakapan.muat("../luar", tmp_path) == {}


def test_batas_jumlah_percakapan():
    daftar = {}
    for n in range(percakapan.MAKS_PERCAKAPAN + 5):
        percakapan.rekam(daftar, f"p{n}", obrolan(f"tanya {n}"), {})
        daftar[f"p{n}"]["diubah"] = f"2026-12-12T00:{n:02d}:00"
    percakapan.rekam(daftar, "akhir", obrolan("terakhir"), {})
    assert len(daftar) == percakapan.MAKS_PERCAKAPAN
    assert percakapan.urutkan(daftar)[0] == "akhir" and "p0" not in daftar


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(percakapan, "FOLDER", tmp_path)
    monkeypatch.setattr(status, "periksa_koneksi", lambda: {"Gemini (AI)": status.TERHUBUNG})
    monkeypatch.setattr(firms, "ambil_titik_panas", lambda hari: (_ for _ in ()).throw(firms.FirmsError("x")))
    monkeypatch.setattr(llm, "dengan_cadangan", lambda kerja: core.agent.Jawaban(AIMessage("Jawaban uji.")))
    return AppTest.from_file(APP, default_timeout=30)


def tombol_riwayat(app):
    return [b for b in app.button if b.key and b.key.startswith(("aktif_", "lain_"))]


def test_alur_riwayat(app, tmp_path):
    app.run()
    assert not app.exception and not tombol_riwayat(app)
    kode = app.session_state["kode"]
    assert percakapan.kode_sah(kode) and app.query_params["sesi"] in (kode, [kode])

    app.chat_input[0].set_value("Ada titik panas di Riau?").run()
    # Langsung muncul di riwayat setelah dijawab, dan tersimpan ke file.
    assert [b.label for b in tombol_riwayat(app)] == ["Ada titik panas di Riau?"]
    assert tombol_riwayat(app)[0].key.startswith("aktif_")
    assert (tmp_path / f"{kode}.json").exists()

    app.button(key="baru").click().run()
    assert not app.session_state["riwayat"]
    app.chat_input[0].set_value("Apa itu gambut?").run()
    assert [b.label for b in tombol_riwayat(app)] == ["Apa itu gambut?", "Ada titik panas di Riau?"]

    # Buka percakapan lama: isinya kembali.
    tombol_riwayat(app)[1].click().run()
    assert [p.text for p in app.session_state["riwayat"]] == ["Ada titik panas di Riau?", "Jawaban uji."]
    assert not app.exception

    # Hapus yang sedang dibuka: hanya itu yang hilang.
    next(b for b in app.button if "Hapus" in b.label).click().run()
    assert [b.label for b in tombol_riwayat(app)] == ["Apa itu gambut?"]
    assert list(percakapan.muat(kode, tmp_path).values())[0]["judul"] == "Apa itu gambut?"


def test_refresh_memuat_riwayat(app, tmp_path):
    daftar = {}
    percakapan.rekam(daftar, "lama", obrolan("Nomor darurat karhutla?"), {})
    percakapan.simpan(KODE, daftar, tmp_path)
    app.query_params["sesi"] = KODE
    app.run()
    assert [b.label for b in tombol_riwayat(app)] == ["Nomor darurat karhutla?"]
    assert not app.session_state["riwayat"]  # dibuka sebagai percakapan baru, riwayat lama di daftar


def test_skrip_cookie_hanya_kode_sah():
    assert percakapan.skrip_cookie("../x'</script>") == ""
    assert f"{percakapan.COOKIE}={KODE}" in percakapan.skrip_cookie(KODE)
