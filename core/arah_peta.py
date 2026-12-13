"""Jembatan chat ke peta: membaca wilayah dari hasil tool, lalu menyetel tab peta."""

import json
from dataclasses import dataclass

import streamlit as st

from core.agent import PanggilanTool
from core.peta import KUNCI_FILTER, KUNCI_FOKUS, SELURUH, Fokus
from tools import geo

TAB_CHAT, TAB_PETA = "Tanya", "Peta titik panas"
TOOL_BUKA_PETA = "buka_peta"
# Nilai bawaan ``hari`` tiap tool, jika LLM tidak mengisinya.
_HARI_BAWAAN = {"cari_titik_panas": 1, "titik_panas_sekitar": 1, "rekap_titik_panas": 7, TOOL_BUKA_PETA: 1}


@dataclass(frozen=True)
class TujuanPeta:
    provinsi: str
    hari: int
    confidence: str
    fokus: Fokus | None = None

    @property
    def label(self) -> str:
        return self.fokus.label if self.fokus else self.provinsi


def _baca(p: PanggilanTool) -> TujuanPeta | None:
    if p.nama not in _HARI_BAWAAN:
        return None
    try:
        hasil = json.loads(p.hasil)
    except json.JSONDecodeError:  # pesan kegagalan berupa teks biasa
        return None
    if hasil.get("status") != "ok":
        return None
    provinsi, fokus = hasil.get("provinsi", SELURUH), None
    if pusat := hasil.get("pusat"):
        nama, provinsi = pusat.rsplit(", ", 1)
        tempat = geo.cari_tempat(nama, provinsi)[0]
        radius = int(hasil["radius_km"])
        fokus = Fokus(f"{radius} km sekitar {nama}", lat=tempat.lat, lon=tempat.lon, radius_km=radius)
    elif kabkota := hasil.get("kabkota"):
        fokus = Fokus(" dan ".join(kabkota), kabkota=tuple(kabkota))
    hari = int(p.argumen.get("hari", _HARI_BAWAAN[p.nama]))
    return TujuanPeta(provinsi, hari, hasil["filter_confidence"], fokus)


def baca_tujuan(panggilan: list[PanggilanTool]) -> list[TujuanPeta]:
    """Wilayah yang dibahas sebuah jawaban, tanpa kembar, paling banyak tiga."""
    return list(dict.fromkeys(t for p in panggilan if (t := _baca(p))))[:3]


def tujuan_langsung(panggilan: list[PanggilanTool]) -> TujuanPeta | None:
    """Tujuan jika pengguna memang minta dibukakan peta."""
    tujuan = baca_tujuan([p for p in panggilan if p.nama == TOOL_BUKA_PETA])
    return tujuan[-1] if tujuan else None


def arahkan(tujuan: TujuanPeta) -> None:
    """Pindah ke tab peta. Harus dipanggil sebelum widget digambar (callback atau awal skrip)."""
    st.session_state["tab"] = TAB_PETA
    nilai = (tujuan.provinsi, tujuan.hari, tujuan.confidence)
    st.session_state.update(zip(KUNCI_FILTER, nilai, strict=True))
    st.session_state[KUNCI_FOKUS] = tujuan.fokus


def tampilkan_tombol(panggilan: list[PanggilanTool], nomor: int) -> None:
    """Tombol "Lihat di peta" di bawah jawaban bot nomor ``nomor``."""
    if not (tujuan := baca_tujuan(panggilan)):
        return
    with st.container(horizontal=True):
        for i, t in enumerate(tujuan):
            st.button(f"Lihat {t.label} di peta", icon=":material/map:", key=f"peta_{nomor}_{i}", on_click=arahkan, args=(t,))
