"""Bagian tampilan khusus: gaya halaman, pita citra satelit, kontak darurat, dan status."""

import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
import streamlit as st

import config
from core.status import WARNA as WARNA_STATUS
from tools import firms, geo

_BERKAS_GAYA = Path(__file__).with_name("gaya.css")
_BARAT, _TIMUR, _SELATAN, _UTARA = 94.8, 141.2, -11.2, 6.2
_PIKSEL = 0.3  # ukuran satu kotak citra, dalam derajat (sekitar 33 km)
_KUNCI_PITA = "pita_terakhir"


def pasang_gaya() -> None:
    st.html(f"<style>{_BERKAS_GAYA.read_text(encoding='utf-8')}</style>")


def angka(n: int) -> str:
    """1234 -> '1.234'."""
    return f"{n:,}".replace(",", ".")


def _ke_kotak(lon, lat) -> tuple[np.ndarray, np.ndarray]:
    """Nomor kolom dan baris kotak citra untuk koordinat."""
    kolom = np.floor((np.asarray(lon, float) - _BARAT) / _PIKSEL).astype(int)
    baris = np.floor((_UTARA - np.asarray(lat, float)) / _PIKSEL).astype(int)
    return kolom, baris


@lru_cache(maxsize=1)
def _kotak_daratan() -> list[tuple[int, int]]:
    """Kotak citra yang bersinggungan dengan daratan Indonesia."""
    kolom, baris = np.meshgrid(
        np.arange(int((_TIMUR - _BARAT) / _PIKSEL)), np.arange(int((_UTARA - _SELATAN) / _PIKSEL))
    )
    barat, utara = _BARAT + kolom.ravel() * _PIKSEL, _UTARA - baris.ravel() * _PIKSEL
    kotak = shapely.box(barat, utara - _PIKSEL, barat + _PIKSEL, utara)
    kena = np.unique(geo.pohon_wilayah().query(kotak, predicate="intersects")[0])
    return list(zip(kolom.ravel()[kena].tolist(), baris.ravel()[kena].tolist(), strict=True))


def gambar_citra(df: pd.DataFrame) -> str:
    """SVG Indonesia dari piksel. Piksel bertitik panas menyala sesuai jumlahnya."""
    daratan = "".join(f"M{x}.08 {y}.08h.84v.84h-.84z" for x, y in _kotak_daratan())
    nyala = ""
    if not df.empty:
        kolom, baris = _ke_kotak(df["lon"], df["lat"])
        jumlah = pd.Series(1, index=pd.MultiIndex.from_arrays([kolom, baris])).groupby(level=[0, 1]).sum()
        for (x, y), n in jumlah.items():
            # Makin banyak titik panas, makin besar dan makin terang kotaknya.
            sisi = min(1.0 + 0.18 * np.log2(n), 2.1)
            warna = "#F04A1D" if n < 5 else "#FF7A3D" if n < 20 else "#FFC24A"
            geser = (1 - sisi) / 2
            nyala += f'<rect x="{x + geser:.2f}" y="{y + geser:.2f}" width="{sisi:.2f}" height="{sisi:.2f}" fill="{warna}"/>'
    lebar, tinggi = round((_TIMUR - _BARAT) / _PIKSEL), round((_UTARA - _SELATAN) / _PIKSEL)
    return (
        f'<svg viewBox="0 0 {lebar} {tinggi}" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="{daratan}" fill="#3F7562"/>{nyala}</svg>'
    )


def _sebagai_gambar(svg: str) -> str:
    """Bungkus SVG sebagai <img>, karena st.html membuang elemen <svg>."""
    isi = base64.b64encode(svg.encode()).decode()
    return f'<img alt="Sebaran titik panas di Indonesia" src="data:image/svg+xml;base64,{isi}">'


def _isi_pita(data: firms.DataTitikPanas | None) -> tuple[str, str]:
    """HTML pita besar (layar awal) dan pita ramping (saat mengobrol atau melihat peta)."""
    df = data.df if data else pd.DataFrame()
    if data and not df.empty:
        tanggal, jam, zona = geo.waktu_lokal(df["waktu_utc"].max(), "Jawa Barat").split()
        judul = f"{angka(len(df))} titik panas"
        ket = f"terdeteksi satelit NASA di Indonesia dalam 24 jam, terakhir {tanggal[:5]} pukul {jam} {zona}. Belum tentu kebakaran."
        ramping = f"{judul} di Indonesia dalam 24 jam terakhir"
    else:
        judul, ramping = "", config.SLOGAN
        ket = "Tanya titik panas, kabut asap, dan cara melapor kebakaran hutan dan lahan."
    besar = (
        f'<div class="pita pita-besar"><div><h1>{config.NAMA_APP}</h1>'
        + (f'<p class="angka">{judul}</p>' if judul else "")
        + f'<p class="ket">{ket}</p></div>{_sebagai_gambar(gambar_citra(df))}</div>'
    )
    return besar, f'<div class="pita pita-ramping"><h1>{config.NAMA_APP}</h1><p>{ramping}</p></div>'


def tampilkan_pita(tempat, besar: bool) -> None:
    """Pita dari data terakhir, agar langsung muncul tanpa menunggu NASA."""
    if _KUNCI_PITA not in st.session_state:
        st.session_state[_KUNCI_PITA] = _isi_pita(None)
    tempat.html(st.session_state[_KUNCI_PITA][0 if besar else 1])


def segarkan_pita(tempat, besar: bool) -> None:
    """Ambil data 24 jam terakhir lalu gambar ulang pita. Gagal pun tidak mengganggu halaman."""
    try:
        baru = _isi_pita(firms.ambil_titik_panas(1))
    except firms.FirmsError:
        return
    if baru != st.session_state.get(_KUNCI_PITA):
        st.session_state[_KUNCI_PITA] = baru
        tampilkan_pita(tempat, besar)


def tampilkan_darurat() -> None:
    posko, wa = config.TELEPON_POSKO, config.WA_POSKO
    st.html(
        '<div class="darurat"><div class="atas"><span>Lihat api? Menjauh, lalu hubungi</span>'
        '<a class="nomor" href="tel:112">112</a></div>'
        '<div class="posko">Posko Karhutla Kemenhut<br>'
        f'<a href="tel:{posko.replace("-", "")}">{posko}</a><br>'
        f'<a href="https://wa.me/62{wa.replace("-", "")[1:]}">WhatsApp {wa}</a></div></div>'
    )


def status_html(koneksi: dict[str, str]) -> str:
    butir = "".join(
        f'<span style="--w:{WARNA_STATUS[s]}">{escape(nama)}: {escape(s)}</span>' for nama, s in koneksi.items()
    )
    return f'<div class="status">{butir}</div>'


def ringkasan_html(jumlah: int, tinggi: int, terakhir: str) -> str:
    return (
        f'<div class="ringkas"><div><b>{angka(jumlah)}</b><span>titik panas</span></div>'
        f'<div><b class="merah">{angka(tinggi)}</b><span>confidence tinggi</span></div>'
        f"<div><b>{escape(terakhir)}</b><span>deteksi terakhir</span></div></div>"
    )


def urutan_html(judul: str, hitungan: pd.Series) -> str:
    """Daftar wilayah dengan batang, pengganti tabel."""
    terbanyak = hitungan.max()
    baris = "".join(
        f'<div class="baris"><span>{escape(str(nama))}</span><b>{angka(int(n))}</b>'
        f'<div class="batang"><i style="width:{n / terbanyak:.0%}"></i></div></div>'
        for nama, n in hitungan.items()
    )
    return f'<div class="urutan"><h3>{escape(judul)}</h3>{baris}</div>'
