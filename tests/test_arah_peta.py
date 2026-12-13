"""Uji jembatan chat ke peta. Tanpa internet dan tanpa kuota Gemini."""

import json

import pytest
from langchain_core.messages import AIMessage

import core.agent
from core import llm
from core.agent import PanggilanTool
from core.arah_peta import baca_tujuan, tujuan_langsung
from core.peta import SELURUH
from tests.test_fase5 import angka_peta, app, data  # noqa: F401
from tools.registry import buka_peta

RIAU = PanggilanTool("cari_titik_panas", {"provinsi": "Riau", "hari": 3},
                     json.dumps({"status": "ok", "provinsi": "Riau", "filter_confidence": "sedang"}))
GAGAL = PanggilanTool("cari_titik_panas", {}, '{"status": "gagal", "pesan": "x"}')
RUSAK = PanggilanTool("buka_peta", {}, "GAGAL: tool tidak bisa dijalankan.")
EDUKASI = PanggilanTool("cari_pengetahuan", {}, '{"status": "ok", "potongan": []}')


def panggil(**arg):
    return PanggilanTool("buka_peta", arg, json.dumps(buka_peta.invoke(arg)))


def test_baca_provinsi():
    (t,) = baca_tujuan([RIAU, RIAU, GAGAL, RUSAK, EDUKASI])
    assert (t.provinsi, t.hari, t.confidence, t.label) == ("Riau", 3, "sedang", "Riau")


def test_baca_kabkota():
    hasil = {"status": "ok", "provinsi": "Riau", "filter_confidence": "semua", "kabkota": ["Kampar"]}
    (t,) = baca_tujuan([PanggilanTool("cari_titik_panas", {}, json.dumps(hasil))])
    assert t.label == "Kampar" and list(t.fokus.saring(data().df, "Riau")["kabkota"]) == ["Kampar"]
    assert t.fokus.kotak("Riau")[0] > 99


def test_buka_peta_kota():
    t = tujuan_langsung([panggil(kota="Pekanbaru", radius_km=60)])
    assert t.provinsi == "Riau" and t.fokus.radius_km == 60 and "Pekanbaru" in t.label
    assert list(t.fokus.saring(data().df, "Riau")["kabkota"]) == ["Kampar"]


def test_buka_peta_lain():
    assert tujuan_langsung([panggil()]).provinsi == SELURUH
    assert tujuan_langsung([panggil(provinsi="kalteng")]).provinsi == "Kalimantan Tengah"
    assert tujuan_langsung([panggil(provinsi="Wakanda")]) is None
    assert tujuan_langsung([panggil(kota="Wakanda")]) is None
    assert tujuan_langsung([RIAU]) is None


@pytest.fixture
def balas(monkeypatch, app):  # noqa: F811
    def atur(*panggilan):
        monkeypatch.setattr(llm, "dengan_cadangan", lambda k: core.agent.Jawaban(AIMessage("Siap."), list(panggilan)))
        app.run()
        app.chat_input[0].set_value("tanya").run()
        assert not app.exception
        return app

    return atur


def test_tombol_membuka_peta(balas):
    a = balas(RIAU)
    assert a.session_state["tab"] == "Tanya"
    a.button(key="peta_1_0").click().run()
    assert not a.exception and a.session_state["tab"] == "Peta titik panas"
    assert [s.value for s in a.selectbox] == ["Riau", 3, "sedang"] and angka_peta(a)[0] == "1"


def test_minta_peta_langsung_terbuka(balas):
    a = balas(panggil(kota="Pekanbaru"))
    assert a.session_state["tab"] == "Peta titik panas" and len(a.session_state["riwayat"]) == 2
    assert angka_peta(a)[0] == "1"
    next(b for b in a.button if b.label == "Tampilkan seluruh provinsi").click().run()
    assert angka_peta(a)[0] == "2" and not a.exception
    a.session_state["tab"] = "Tanya"
    a.run()
    assert not a.exception and a.session_state["tab"] == "Tanya"  # tidak terlempar ke peta lagi


def test_ganti_provinsi_melepas_fokus(balas):
    a = balas(panggil(kota="Pekanbaru"))
    a.selectbox(key="peta_provinsi").set_value(SELURUH).run()
    assert angka_peta(a)[0] == "2" and a.session_state["peta_fokus"] is None


def test_jawaban_edukasi_tanpa_tombol(balas):
    assert not [b for b in balas(EDUKASI).button if b.key and b.key.startswith("peta_")]
