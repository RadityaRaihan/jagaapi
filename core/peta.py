"""Tab peta titik panas: filter, metrik, peta, dan daftar wilayah terbanyak."""

import math
from dataclasses import dataclass

import pandas as pd
import pydeck as pdk
import streamlit as st

import config
from core.tampilan import ringkasan_html, urutan_html
from tools import firms, geo

SELURUH = "Seluruh Indonesia"
KUNCI_FILTER = ("peta_provinsi", "peta_hari", "peta_confidence")
KUNCI_FOKUS = "peta_fokus"
_LABEL_CONFIDENCE = {"semua": "Semua", "sedang": "Sedang ke atas", "tinggi": "Tinggi saja"}
# Makin tinggi confidence, makin gelap; tetap terbaca di peta terang maupun gelap.
WARNA = {"rendah": (250, 190, 40), "sedang": (240, 110, 20), "tinggi": (190, 15, 45)}
_LEBAR_PETA, _TINGGI_PETA = 500, 450  # perkiraan piksel untuk menghitung zoom
_KOTAK_INDONESIA = (95.0, -11.0, 141.0, 6.0)


@dataclass(frozen=True)
class Fokus:
    """Wilayah yang lebih sempit dari provinsi: sekitar kota, atau kab/kota tertentu."""

    label: str
    kabkota: tuple[str, ...] = ()
    lat: float = 0.0
    lon: float = 0.0
    radius_km: int = 0

    def saring(self, df: pd.DataFrame, provinsi: str) -> pd.DataFrame:
        if self.radius_km:  # sengaja tidak dibatasi provinsi, sama seperti jawaban di chat
            return df[geo.jarak_km(self.lat, self.lon, df["lat"], df["lon"]) <= self.radius_km]
        return df[(df["provinsi"] == provinsi) & df["kabkota"].isin(self.kabkota)]

    def kotak(self, provinsi: str) -> tuple[float, float, float, float]:
        if not self.radius_km:
            return geo.kotak_wilayah(provinsi, self.kabkota)
        d = self.radius_km / 111  # kira-kira km per derajat di khatulistiwa
        return (self.lon - d, self.lat - d, self.lon + d, self.lat + d)


def hitung_pandangan(kotak: tuple[float, float, float, float]) -> pdk.ViewState:
    """Posisi dan zoom agar ``kotak`` (barat, selatan, timur, utara) terlihat utuh."""
    barat, selatan, timur, utara = kotak
    skala = min(
        _LEBAR_PETA / max(timur - barat, 0.2),
        _TINGGI_PETA / max(utara - selatan, 0.2),
    )
    zoom = math.log2(skala * 360 / 512) - 0.2
    return pdk.ViewState(
        latitude=(selatan + utara) / 2, longitude=(barat + timur) / 2, zoom=min(max(zoom, 2.5), 9)
    )


def siapkan_titik(df: pd.DataFrame) -> pd.DataFrame:
    """Kolom siap pakai untuk peta. Confidence tinggi ditaruh terakhir agar digambar di atas."""
    df = df.sort_values("confidence", key=lambda k: k.map(firms.TINGKAT.index))
    return pd.DataFrame(
        {
            "lon": df["lon"],
            "lat": df["lat"],
            "warna": [list(WARNA[c]) + [210] for c in df["confidence"]],
            "lokasi": df["kabkota"] + ", " + df["provinsi"],
            "waktu": [geo.waktu_lokal(w, p) for w, p in zip(df["waktu_utc"], df["provinsi"], strict=True)],
            "confidence": df["confidence"],
            "frp": df["frp"].round(1),
            "satelit": df["satelit"],
        }
    )


def _lingkaran(fokus: Fokus) -> pdk.Layer:
    """Garis batas radius pencarian."""
    return pdk.Layer(
        "ScatterplotLayer",
        [{"lon": fokus.lon, "lat": fokus.lat}],
        get_position="[lon, lat]",
        get_radius=fokus.radius_km * 1000,
        filled=False,
        stroked=True,
        get_line_color=[217, 72, 15],
        line_width_min_pixels=2,
    )


def _buat_peta(
    df: pd.DataFrame, kotak: tuple[float, float, float, float], fokus: Fokus | None = None
) -> pdk.Deck:
    lapisan = pdk.Layer(
        "ScatterplotLayer",
        siapkan_titik(df),
        get_position="[lon, lat]",
        get_fill_color="warna",
        get_radius=375,  # resolusi piksel VIIRS
        radius_min_pixels=4,
        radius_max_pixels=14,
        pickable=True,
        auto_highlight=True,
    )
    return pdk.Deck(
        layers=[_lingkaran(fokus), lapisan] if fokus and fokus.radius_km else [lapisan],
        # Gulir halaman tidak boleh ikut mengubah zoom peta; tombol +/- tetap ada.
        views=[pdk.View("MapView", controller={"scrollZoom": False})],
        initial_view_state=hitung_pandangan(kotak),
        map_style=None,  # ikut tema terang/gelap Streamlit
        tooltip={
            "html": "<b>{lokasi}</b><br/>{waktu}<br/>Confidence: {confidence}<br/>"
            "Daya api (FRP): {frp} MW<br/>Satelit: {satelit}"
        },
    )


def _lepas_fokus() -> None:
    st.session_state[KUNCI_FOKUS] = None


def _tampilkan_fokus(fokus: Fokus) -> None:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"Menampilkan **{fokus.label}**")
        st.button("Tampilkan seluruh provinsi", on_click=_lepas_fokus)


def _legenda() -> str:
    butir = "".join(f'<span><i style="--w:rgb{WARNA[t]}"></i>{t}</span>' for t in firms.TINGKAT)
    return f'<div class="legenda">Tingkat kepercayaan: {butir}</div>'


def _pilih_filter() -> tuple[str, int, str]:
    with st.container(horizontal=True):
        provinsi = st.selectbox(
            "Provinsi", [SELURUH, *geo.daftar_provinsi()], key=KUNCI_FILTER[0], filter_mode=None, on_change=_lepas_fokus
        )
        hari = st.selectbox(
            "Rentang waktu",
            range(1, config.MAKS_HARI + 1),
            format_func=lambda h: "24 jam terakhir" if h == 1 else f"{h} hari terakhir",
            key=KUNCI_FILTER[1], filter_mode=None,
        )
        confidence = st.selectbox(
            "Confidence", list(_LABEL_CONFIDENCE), format_func=_LABEL_CONFIDENCE.get, key=KUNCI_FILTER[2], filter_mode=None
        )
    return provinsi, hari, confidence


def _tampilkan_metrik(df: pd.DataFrame, provinsi: str) -> None:
    if df.empty:
        terakhir = "–"
    else:
        # Tampilan nasional memakai WIB; tampilan provinsi memakai waktu setempat.
        acuan = provinsi if provinsi != SELURUH else "Jawa Barat"
        tanggal, jam, zona = geo.waktu_lokal(df["waktu_utc"].max(), acuan).split()
        terakhir = f"{tanggal[:5]} {jam} {zona}"
    st.html(ringkasan_html(len(df), int((df["confidence"] == "tinggi").sum()), terakhir))


def tampilkan_peta() -> None:
    provinsi, hari, confidence = _pilih_filter()
    fokus: Fokus | None = st.session_state.get(KUNCI_FOKUS)
    if fokus:
        _tampilkan_fokus(fokus)
    try:
        with st.spinner("Mengambil data satelit..."):
            data = firms.ambil_titik_panas(hari)
    except firms.FirmsError as err:
        st.error(f"{err} Data peta belum bisa ditampilkan; coba lagi sebentar lagi.")
        return
    if data.sumber_gagal:
        st.warning(f"Data tidak lengkap, gagal diambil dari: {', '.join(data.sumber_gagal)}.")

    df = firms.saring_confidence(data.df, confidence)
    kotak = _KOTAK_INDONESIA
    if fokus:
        df = fokus.saring(df, provinsi)
        kotak = fokus.kotak(provinsi)
    elif provinsi != SELURUH:
        df = df[df["provinsi"] == provinsi]
        kotak = geo.kotak_wilayah(provinsi)
    wilayah = fokus.label if fokus else provinsi

    _tampilkan_metrik(df, provinsi)
    if df.empty:
        st.info(
            "Tidak ada titik panas yang terdeteksi untuk pilihan ini. Itu **bukan jaminan tidak ada api**: "
            "awan tebal atau api kecil bisa tidak terlihat satelit. Lihat api atau asap? Hubungi **112**."
        )
    kiri, kanan = st.columns([2, 1], gap="large") if not df.empty else (st.container(), None)
    with kiri:
        # Key berbeda per wilayah, supaya peta berpindah ke provinsi yang baru dipilih.
        st.pydeck_chart(
            _buat_peta(df, kotak, fokus),
            height=_TINGGI_PETA,
            key=f"peta_{wilayah}",
            alt=f"Peta {len(df)} titik panas di {wilayah}",
        )
        st.html(_legenda())
    if kanan:
        kolom, judul = (
            ("provinsi", "Provinsi terbanyak") if provinsi == SELURUH else ("kabkota", "Kabupaten/kota terbanyak")
        )
        kanan.html(urutan_html(judul, df[kolom].value_counts().head(10)))
    st.caption(
        f"Sumber: NASA FIRMS ({', '.join(data.sumber)}). Data near-realtime dan aplikasi mengambil ulang tiap 30 menit. "
        "Angka adalah jumlah deteksi; titik panas belum tentu kebakaran."
    )
