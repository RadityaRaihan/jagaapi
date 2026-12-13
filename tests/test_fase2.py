"""Uji Fase 2 tanpa internet: FIRMS dan Gemini ditiru. Jalankan: python -m pytest"""

from datetime import UTC, datetime, timedelta

import pandas as pd
import pytest
import requests
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

import config
from core import llm as modul_llm
from core.agent import jawab
from tools import firms, geo
from tools.registry import SEMUA_TOOL, cari_titik_panas, rekap_titik_panas, titik_panas_sekitar

KEPALA_VIIRS = "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight"
KEPALA_MODIS = "latitude,longitude,brightness,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_t31,frp,daynight"
PEKANBARU, MEDAN, KUALA_LUMPUR = (0.51, 101.44), (3.58, 98.67), (3.14, 101.69)


def baris(titik, conf="n", jam_lalu=1.0):
    t = datetime.now(UTC) - timedelta(hours=jam_lalu)
    return f"{titik[0]},{titik[1]},330,1,1,{t:%Y-%m-%d},{t:%H%M},N20,VIIRS,{conf},2,290,5.0,D"


class Respons:
    def __init__(self, teks, kode=200):
        self.text, self.status_code = teks, kode


@pytest.fixture
def firms_palsu(monkeypatch):
    """Pasang respons FIRMS; NOAA-20 memakai ``isi``, satelit lain kosong."""
    monkeypatch.setenv("FIRMS_MAP_KEY", "kunci-rahasia")
    firms._unduh.clear()
    panggilan = []

    def pasang(isi):
        sudah = set()

        def get(url, timeout):
            panggilan.append(url)
            if isinstance(isi, Exception):
                raise isi
            if isinstance(isi, Respons):
                return isi
            # Hanya potongan tanggal pertama yang berisi, agar baris tidak terhitung ganda.
            if "NOAA20" in url and not sudah:
                sudah.add(1)
                return Respons("\n".join([KEPALA_VIIRS, *isi]))
            return Respons(KEPALA_VIIRS)

        monkeypatch.setattr(requests, "get", get)
        return panggilan

    yield pasang
    firms._unduh.clear()


@pytest.mark.parametrize(
    "nilai,harapan",
    [("l", "rendah"), ("n", "sedang"), ("h", "tinggi"), ("29", "rendah"), ("30", "sedang"), ("80", "tinggi")],
)
def test_normalkan_confidence(nilai, harapan):
    assert firms.normalkan_confidence(nilai) == harapan


def test_olah_csv_modis_dan_jam_tiga_digit():
    df = firms.olah_csv(f"{KEPALA_MODIS}\n-8.1,140.7,304,1,1,2026-12-11,48,Aqua,MODIS,27,6.1,281,5.4,D")
    assert df.loc[0, "waktu_utc"] == pd.Timestamp("2026-12-11 00:48")
    assert df.loc[0, "confidence"] == "rendah"


@pytest.mark.parametrize(
    "nama,harapan",
    [
        ("kalbar", "Kalimantan Barat"),
        ("Provinsi Riau", "Riau"),
        ("Sumatra Selatan", "Sumatera Selatan"),
        ("DKI Jakarta", "Daerah Khusus Ibukota Jakarta"),
        ("Riua", None),
        ("Pekanbaru", None),
    ],
)
def test_cocokkan_provinsi(nama, harapan):
    assert geo.cocokkan_provinsi(nama) == harapan


def test_semua_alias_menunjuk_provinsi_resmi():
    assert set(geo._ALIAS_PROVINSI.values()) <= set(geo.daftar_provinsi())
    assert geo._WITA <= set(geo.daftar_provinsi())
    assert len(geo.daftar_provinsi()) == 38


def test_waktu_lokal():
    utc = pd.Timestamp("2026-12-10 18:30")
    assert geo.waktu_lokal(utc, "Riau") == "11-12-2026 01:30 WIB"
    assert geo.waktu_lokal(utc, "Kalimantan Timur").endswith("02:30 WITA")
    assert geo.waktu_lokal(utc, "Papua Selatan").endswith("03:30 WIT")


def test_jarak_jakarta_bandung():
    assert geo.jarak_km(-6.2, 106.8167, -6.9147, 107.6098) == pytest.approx(118, abs=3)


def test_cari_tempat():
    assert [t.provinsi for t in geo.cari_tempat("Palangka Raya")] == ["Kalimantan Tengah"]
    assert len(geo.cari_tempat("Banjar")) > 1
    assert geo.cari_tempat("Atlantis") == []


def test_filter_provinsi_dan_luar_indonesia(firms_palsu):
    firms_palsu([baris(PEKANBARU), baris(PEKANBARU, "h"), baris(MEDAN), baris(KUALA_LUMPUR)])
    assert cari_titik_panas.invoke({"provinsi": "Riau"})["jumlah"] == 2
    assert cari_titik_panas.invoke({"provinsi": "Riau", "min_confidence": "tinggi"})["jumlah"] == 1
    assert cari_titik_panas.invoke({"provinsi": "Riau", "kabkota": "Pekanbaru"})["jumlah"] == 2
    assert rekap_titik_panas.invoke({"hari": 1})["jumlah"] == 3


def test_jendela_24_jam(firms_palsu):
    firms_palsu([baris(PEKANBARU, jam_lalu=2), baris(PEKANBARU, jam_lalu=25)])
    assert cari_titik_panas.invoke({"provinsi": "Riau", "hari": 1})["jumlah"] == 1


def test_radius(firms_palsu):
    firms_palsu([baris(PEKANBARU), baris(MEDAN)])
    hasil = titik_panas_sekitar.invoke({"kota": "Pekanbaru"})
    assert hasil["jumlah"] == 1 and hasil["titik_terdekat"][0]["jarak_km"] < 2


def test_rentang_7_hari_dipecah(firms_palsu):
    urls = firms_palsu([])
    rekap_titik_panas.invoke({"hari": 7})
    hari = [int(u.split("/")[-2]) for u in urls]
    assert max(hari) <= 5 and sum(hari) == 8 * len(config.SUMBER_UTAMA)


def test_kosong_tidak_menyatakan_aman(firms_palsu):
    firms_palsu([])
    hasil = cari_titik_panas.invoke({"provinsi": "Riau"})
    assert hasil["jumlah"] == 0 and "Bukan jaminan" in hasil["catatan"]


@pytest.mark.parametrize(
    "isi",
    [
        requests.Timeout("https://x/kunci-rahasia"),
        requests.ConnectionError("https://x/kunci-rahasia"),
        Respons("Invalid MAP_KEY.", 400),
        Respons("kuota", 429),
        Respons("<html>galat</html>"),
        Respons("galat", 500),
    ],
)
def test_galat_firms_ramah_dan_tidak_bocor(firms_palsu, caplog, isi):
    firms_palsu(isi)
    hasil = cari_titik_panas.invoke({"provinsi": "Riau"})
    assert hasil["kode"] == "FIRMS"
    assert "kunci-rahasia" not in str(hasil) + caplog.text


def test_galat_masukan(firms_palsu, monkeypatch):
    firms_palsu([])
    assert cari_titik_panas.invoke({"provinsi": "Riua"})["mungkin_maksudnya"] == ["Riau"]
    assert cari_titik_panas.invoke({"provinsi": "Riau", "hari": 30})["kode"] == "RENTANG_HARI"
    assert titik_panas_sekitar.invoke({"kota": "Banjar"})["kode"] == "KOTA_AMBIGU"
    assert titik_panas_sekitar.invoke({"kota": "Pekanbaru", "radius_km": 999})["kode"] == "RADIUS"
    monkeypatch.setattr(config, "ambil_setelan", lambda *a: "")
    assert cari_titik_panas.invoke({"provinsi": "Riau"})["kode"] == "FIRMS"


class LLMPalsu:
    """Membalas sesuai naskah; tanpa tool selalu menjawab 'selesai'."""

    def __init__(self, naskah):
        self.naskah, self.terkirim = list(naskah), []

    def bind_tools(self, tools, **_):
        luar = self

        class Terikat:
            def invoke(self, pesan):
                luar.terkirim.append(list(pesan))
                return luar.naskah.pop(0)

        return Terikat()

    def invoke(self, pesan):
        return AIMessage("selesai")


def minta(nama, argumen, no="1"):
    return AIMessage("", tool_calls=[{"name": nama, "args": argumen, "id": no}])


def test_agen_memanggil_tool(firms_palsu):
    firms_palsu([baris(PEKANBARU)])
    llm = LLMPalsu([minta("cari_titik_panas", {"provinsi": "Riau"}), AIMessage("Ada 1.")])
    hasil = jawab(llm, [HumanMessage("Riau?")], SEMUA_TOOL)
    assert hasil.pesan.text == "Ada 1." and hasil.panggilan[0].argumen == {"provinsi": "Riau"}
    assert isinstance(llm.terkirim[0][0], SystemMessage)
    assert isinstance(llm.terkirim[1][-1], ToolMessage) and '"jumlah": 1' in llm.terkirim[1][-1].text


def test_agen_tahan_tool_salah():
    llm = LLMPalsu([minta("tidak_ada", {}), minta("cari_titik_panas", {}), AIMessage("Maaf.")])
    hasil = jawab(llm, [HumanMessage("?")], SEMUA_TOOL)
    assert hasil.pesan.text == "Maaf." and all(p.hasil.startswith("GAGAL") for p in hasil.panggilan)


def test_agen_berhenti_di_batas_iterasi():
    llm = LLMPalsu([minta("tidak_ada", {})] * 10)
    hasil = jawab(llm, [HumanMessage("?")], SEMUA_TOOL)
    assert hasil.pesan.text == "selesai" and len(hasil.panggilan) == config.MAKS_ITERASI_TOOL


def test_agen_jawaban_kosong():
    assert "Maaf" in jawab(LLMPalsu([AIMessage("")]), [HumanMessage("?")], SEMUA_TOOL).pesan.text


@pytest.mark.parametrize("galat,pindah", [("503 UNAVAILABLE", True), ("429 RESOURCE_EXHAUSTED", True), ("400 salah", False)])
def test_model_cadangan(monkeypatch, galat, pindah):
    monkeypatch.setattr(modul_llm, "ambil_llm", lambda model="utama": model)

    def kerja(model):
        if model == "utama":
            raise RuntimeError(galat)
        return model

    if pindah:
        assert modul_llm.dengan_cadangan(kerja) == config.MODEL_CADANGAN
    else:
        with pytest.raises(RuntimeError):
            modul_llm.dengan_cadangan(kerja)
