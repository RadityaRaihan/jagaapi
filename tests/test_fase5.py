"""Uji Fase 5: tampilan. Tanpa internet dan tanpa kuota Gemini."""

import re

import pandas as pd
import pytest
import requests
from langchain_core.messages import AIMessage
from streamlit.testing.v1 import AppTest

import config
import core.agent
from core import llm, percakapan, peta, status, tampilan
from tools import firms, geo

APP = str(config.DIR_DATA.parent / "app.py")


def data(baris=2, gagal=()):
    df = pd.DataFrame({
        "lat": [0.5, 1.6], "lon": [101.4, 101.4], "waktu_utc": pd.to_datetime(["2026-12-11 06:00", "2026-12-11 18:30"]),
        "confidence": ["tinggi", "rendah"], "frp": [10.04, 2.0], "satelit": ["NOAA-20"] * 2,
        "provinsi": ["Riau"] * 2, "kabkota": ["Kampar", "Kota Dumai"],
    }).head(baris)
    sekarang = pd.Timestamp("2026-12-11 19:00")
    return firms.DataTitikPanas(df, sekarang, sekarang, ["VIIRS_NOAA20_NRT"], list(gagal))


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(percakapan, "FOLDER", tmp_path)  # riwayat uji tidak masuk folder asli
    monkeypatch.setattr(status, "periksa_koneksi", lambda: {"Gemini (AI)": status.TERHUBUNG})
    monkeypatch.setattr(firms, "ambil_titik_panas", lambda hari: data())
    monkeypatch.setattr(llm, "dengan_cadangan", lambda kerja: core.agent.Jawaban(AIMessage("Jawaban uji.")))
    return AppTest.from_file(APP, default_timeout=30)


def html(app):
    return "".join(e.proto.body for e in app.get("html"))


def angka_peta(app):
    """Angka ringkasan di atas peta: jumlah, confidence tinggi, deteksi terakhir."""
    return re.findall(r"<b[^>]*>(.*?)</b><span>", html(app))


def buka_peta(app):
    app.session_state["tab"] = "Peta titik panas"
    return app.run()


def test_awal_tampil_contoh(app):
    app.run()
    assert not app.exception
    assert [b.label for b in app.button if b.key and b.key.startswith("contoh_")] == list(config.CONTOH_PERTANYAAN)
    assert "tel:112" in html(app) and "terhubung" in html(app)
    assert "2 titik panas" in html(app)  # pita atas terisi data


def test_klik_contoh_dijawab(app):
    app.run()
    app.button(key="contoh_0").click().run()
    assert not app.exception
    assert [p.text for p in app.session_state["riwayat"]] == [config.CONTOH_PERTANYAAN[0], "Jawaban uji."]
    assert app.session_state["menunggu"] == ""


def test_ketik_lalu_hapus(app):
    app.run()
    app.chat_input[0].set_value("halo").run()
    assert len(app.session_state["riwayat"]) == 2
    next(b for b in app.button if "Hapus" in b.label).click().run()
    assert not app.session_state["riwayat"] and not app.exception


def test_galat_llm_ramah(app, monkeypatch):
    def rusak(kerja):
        raise RuntimeError("503 UNAVAILABLE")

    monkeypatch.setattr(llm, "dengan_cadangan", rusak)
    app.run()
    app.chat_input[0].set_value("halo").run()
    assert not app.exception and "sibuk" in app.main.error[0].value
    assert app.session_state["menunggu"] == "" and not app.session_state["riwayat"]


def test_pertanyaan_tertunda_dijawab_saat_kembali(app):
    app.session_state["menunggu"] = "halo"
    buka_peta(app)
    assert app.session_state["menunggu"] == "halo"
    app.session_state["tab"] = "Tanya"
    app.run()
    assert len(app.session_state["riwayat"]) == 2 and app.session_state["menunggu"] == ""


def test_peta_dan_metrik(app):
    buka_peta(app)
    assert not app.exception and not app.chat_input
    assert angka_peta(app) == ["2", "1", "12-12 01:30 WIB"]


def test_peta_filter(app):
    buka_peta(app)
    app.selectbox(key="peta_confidence").set_value("tinggi").run()
    assert angka_peta(app)[0] == "1"
    app.selectbox(key="peta_provinsi").set_value("Jambi").run()
    assert not app.exception and angka_peta(app)[0] == "0"
    assert "bukan jaminan" in app.info[-1].value or any("bukan jaminan" in i.value for i in app.info)


def test_filter_tetap_setelah_pindah_tab(app):
    buka_peta(app)
    app.selectbox(key="peta_provinsi").set_value("Riau").run()
    app.session_state["tab"] = "Tanya"
    app.run()
    assert buka_peta(app).selectbox(key="peta_provinsi").value == "Riau"


def test_peta_firms_gagal(app, monkeypatch):
    def rusak(hari):
        raise firms.FirmsError("Tidak bisa terhubung ke NASA FIRMS.")

    monkeypatch.setattr(firms, "ambil_titik_panas", rusak)
    buka_peta(app)
    assert not app.exception and any("NASA FIRMS" in e.value for e in app.error)


def test_titik_tinggi_digambar_terakhir():
    titik = peta.siapkan_titik(data().df)
    assert list(titik["confidence"]) == ["rendah", "tinggi"] and titik.iloc[1]["warna"][:3] == list(peta.WARNA["tinggi"])
    assert titik.iloc[1]["waktu"] == "11-12-2026 13:00 WIB"
    assert peta.siapkan_titik(data(0).df).empty


@pytest.mark.parametrize("provinsi", geo.daftar_provinsi())
def test_pandangan_tiap_provinsi(provinsi):
    barat, selatan, timur, utara = geo.kotak_wilayah(provinsi)
    v = peta.hitung_pandangan((barat, selatan, timur, utara))
    assert barat <= v.longitude <= timur and selatan <= v.latitude <= utara and 2.5 <= v.zoom <= 9


@pytest.mark.parametrize("kode,harapan", [(200, status.TERHUBUNG), (403, status.DITOLAK), (503, status.GANGGUAN)])
def test_status(monkeypatch, kode, harapan):
    monkeypatch.setattr(requests, "get", lambda *a, **k: type("R", (), {"status_code": kode}))
    assert status._cek("k", "https://contoh") == harapan and status._cek("", "x") == status.BELUM_DIISI


def test_status_jaringan_putus(monkeypatch):
    def putus(*a, **k):
        raise requests.ConnectionError("url?MAP_KEY=rahasia")

    monkeypatch.setattr(requests, "get", putus)
    assert status._cek("k", "https://contoh") == status.GANGGUAN


def test_citra_menyala_di_titik_panas():
    svg = tampilan.gambar_citra(data().df)
    assert svg.count("<rect") == 2 and svg.count("M") > 500
    assert "<rect" not in tampilan.gambar_citra(pd.DataFrame())


def test_html_aman():
    assert "<script" not in tampilan.urutan_html("<script>", pd.Series({"<script>": 2}))
    assert "&lt;" in tampilan.status_html({"<b>": status.TERHUBUNG})
