"""Panel "Sumber & proses": menunjukkan tool dan sumber di balik sebuah jawaban."""

import json

import streamlit as st

from core.agent import PanggilanTool

_LABEL = {
    "cari_titik_panas": "Cari titik panas per wilayah",
    "titik_panas_sekitar": "Cari titik panas sekitar kota",
    "rekap_titik_panas": "Rekap titik panas nasional",
    "buka_peta": "Buka peta titik panas",
    "cari_pengetahuan": "Cari di basis pengetahuan",
}


def _tampilkan_pengetahuan(hasil: dict) -> None:
    cadangan = hasil.get("metode") == "kata kunci"
    if cadangan:
        st.caption("Layanan pencarian Gemini sedang tidak tersedia, jadi dokumen dicari lewat kata kunci.")
    label = "kecocokan kata" if cadangan else "kemiripan"
    for p in hasil["potongan"]:
        st.markdown(f"**{p['judul']}** · {label} {p['skor']:.0%}")
        st.markdown("\n".join(f"> {baris}" for baris in p["isi"].splitlines()))
        for s in p["sumber"]:
            nama = f"{s['nama']} ({s['tahun']})"
            st.caption(f"Sumber: [{nama}]({s['url']})" if s["url"] else f"Sumber: {nama}")


def tampilkan_panel(panggilan: list[PanggilanTool]) -> None:
    """Expander di bawah jawaban bot."""
    with st.expander("Sumber & proses"):
        if not panggilan:
            st.caption("Dijawab langsung tanpa memanggil tool.")
        for nomor, p in enumerate(panggilan, start=1):
            if nomor > 1:
                st.divider()
            st.markdown(f"**{nomor}. {_LABEL.get(p.nama, p.nama)}**")
            argumen = ", ".join(f"{k}={v!r}" for k, v in p.argumen.items())
            st.code(f"{p.nama}({argumen})", language="python", wrap_lines=True)
            try:
                hasil = json.loads(p.hasil)
            except json.JSONDecodeError:  # pesan kegagalan berupa teks biasa
                st.warning(p.hasil)
                continue
            if hasil["status"] != "ok":
                st.warning(hasil["pesan"])
            elif "potongan" in hasil:
                _tampilkan_pengetahuan(hasil)
            elif "sumber" in hasil:
                st.caption(f"Sumber: {hasil['sumber']} · {hasil['rentang']}")
                st.json(hasil, expanded=False)
