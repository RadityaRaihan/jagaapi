"""Si Jaga Api: antarmuka Streamlit.

Cara menjalankan: streamlit run app.py
"""

import logging
from contextlib import contextmanager

import streamlit as st
from langchain_core.messages import HumanMessage

import config
from core.agent import jawab
from core.arah_peta import TAB_CHAT, TAB_PETA, arahkan, tampilkan_tombol, tujuan_langsung
from core.llm import KunciTidakAda, dengan_cadangan, pesan_ramah
from core import percakapan
from core.panel import tampilkan_panel
from core.peta import KUNCI_FILTER, tampilkan_peta
from core.status import periksa_koneksi
from core.tampilan import pasang_gaya, segarkan_pita, status_html, tampilkan_darurat, tampilkan_pita
from tools.registry import SEMUA_TOOL

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("si_jaga_api")

AVATAR = {"user": ":material/person:", "assistant": ":material/local_fire_department:"}


def siapkan_sesi() -> None:
    st.session_state.setdefault("riwayat", [])
    st.session_state.setdefault("proses", {})  # nomor pesan bot -> tool yang dipanggil
    st.session_state.setdefault("menunggu", "")  # pertanyaan yang belum selesai dijawab
    if "kode" not in st.session_state:
        # Kode acak di alamat dan cookie: riwayat tetap ada setelah refresh atau saat
        # alamat diketik ulang, dan tiap browser punya sendiri.
        kode = st.query_params.get("sesi")
        if not percakapan.kode_sah(kode):
            kode = st.context.cookies.get(percakapan.COOKIE)
        if not percakapan.kode_sah(kode):
            kode = percakapan.kode_baru()
        st.session_state.update(kode=kode, daftar=percakapan.muat(kode), id_aktif=percakapan.kode_baru())
    st.query_params["sesi"] = st.session_state["kode"]
    if tujuan := st.session_state.pop("arah_peta", None):
        arahkan(tujuan)
    # Streamlit membuang nilai widget yang tidak digambar; simpan agar filter peta
    # tidak kembali ke awal setiap pindah tab.
    for kunci in KUNCI_FILTER:
        if kunci in st.session_state:
            st.session_state[kunci] = st.session_state[kunci]


def ajukan(teks: str) -> None:
    st.session_state["menunggu"] = teks


def simpan_aktif() -> None:
    s = st.session_state
    percakapan.rekam(s["daftar"], s["id_aktif"], s["riwayat"], s["proses"])
    percakapan.simpan(s["kode"], s["daftar"])


def percakapan_baru() -> None:
    simpan_aktif()
    st.session_state.update(id_aktif=percakapan.kode_baru(), riwayat=[], proses={}, menunggu="", tab=TAB_CHAT)


def buka_percakapan(id_: str) -> None:
    simpan_aktif()
    p = st.session_state["daftar"][id_]
    st.session_state.update(id_aktif=id_, riwayat=list(p["riwayat"]), proses=dict(p["proses"]), menunggu="", tab=TAB_CHAT)


def hapus_percakapan() -> None:
    st.session_state["daftar"].pop(st.session_state["id_aktif"], None)
    st.session_state["riwayat"] = []
    percakapan_baru()


def tampilkan_daftar_percakapan() -> None:
    st.button("Percakapan baru", icon=":material/edit_square:", width="stretch", key="baru", on_click=percakapan_baru)
    daftar, aktif = st.session_state["daftar"], st.session_state["id_aktif"]
    if not daftar:
        return
    st.html(f'<div class="judul-riwayat">Riwayat <span>{len(daftar)}</span></div>')
    with st.container(key="riwayat"):
        for id_ in percakapan.urutkan(daftar):
            st.button(
                daftar[id_]["judul"],
                key=f"{'aktif' if id_ == aktif else 'lain'}_{id_}",
                icon=":material/chat_bubble_outline:",
                width="stretch",
                on_click=buka_percakapan,
                args=(id_,),
                help=daftar[id_]["diubah"].replace("T", " ")[:16],
            )
    if st.session_state["riwayat"]:
        st.button("Hapus percakapan ini", icon=":material/delete:", key="hapus", on_click=hapus_percakapan)


def tampilkan_sidebar():
    """Daftar percakapan di atas; kontak darurat, status, dan identitas di bawah.

    Mengembalikan tempat untuk daftar percakapan dan status koneksi. Keduanya diisi
    di akhir halaman agar percakapan yang baru dijawab langsung masuk daftar.
    """
    with st.sidebar:
        tempat_riwayat = st.empty()
        with st.container(key="bawah"):
            tampilkan_darurat()
            status = st.empty()
            st.caption("Sumber informasi dan edukasi, **bukan** sistem peringatan dini resmi.")
            st.caption(f"Kelompok {config.KELOMPOK}: {', '.join(config.ANGGOTA)}. {config.INSTITUSI}.")
        st.html(percakapan.skrip_cookie(st.session_state["kode"]), unsafe_allow_javascript=True)
    return tempat_riwayat, status


@contextmanager
def gelembung(peran: str, nomor: int):
    """Satu pesan. Key wadahnya dipakai gaya.css untuk membedakan tanya dan jawab."""
    with st.container(key=f"{'tanya' if peran == 'user' else 'jawab'}_{nomor}"):
        with st.chat_message(peran, avatar=AVATAR[peran]):
            yield


def tampilkan_riwayat() -> None:
    for nomor, pesan in enumerate(st.session_state["riwayat"]):
        peran = "user" if isinstance(pesan, HumanMessage) else "assistant"
        with gelembung(peran, nomor):
            st.markdown(pesan.text)
            if nomor in st.session_state["proses"]:
                tampilkan_tombol(st.session_state["proses"][nomor], nomor)
                tampilkan_panel(st.session_state["proses"][nomor])


def tampilkan_contoh() -> None:
    """Pertanyaan contoh: terbuka di awal, dilipat setelah ada percakapan."""
    ada_riwayat = bool(st.session_state["riwayat"])
    with st.expander("Contoh pertanyaan") if ada_riwayat else st.container():
        with st.container(key="contoh"):
            for nomor, teks in enumerate(config.CONTOH_PERTANYAAN):
                st.button(teks, key=f"contoh_{nomor}", width="stretch", on_click=ajukan, args=(teks,))


def proses_pertanyaan(teks: str) -> None:
    """Tampilkan pertanyaan, minta jawaban, lalu simpan keduanya jika berhasil."""
    pertanyaan = HumanMessage(teks)
    nomor = len(st.session_state["riwayat"])
    with gelembung("user", nomor):
        st.markdown(teks)
    with gelembung("assistant", nomor + 1):
        try:
            with st.spinner("Sebentar, lagi dicek..."):
                pesan = [*st.session_state["riwayat"], pertanyaan]
                hasil = dengan_cadangan(lambda llm: jawab(llm, pesan, SEMUA_TOOL))
        except KunciTidakAda:
            st.error("`GEMINI_API_KEY` belum diisi. Lihat `.streamlit/secrets.toml.example`.")
            return
        except Exception as err:  # batas UI: pengguna tidak boleh melihat traceback
            log.exception("Gagal mendapat jawaban LLM")
            st.error(pesan_ramah(err))
            return
        st.markdown(hasil.pesan.text)
        tampilkan_tombol(hasil.panggilan, nomor + 1)
        tampilkan_panel(hasil.panggilan)
    # Disimpan sepasang agar kegagalan tidak meninggalkan pertanyaan tanpa jawaban.
    st.session_state["riwayat"] += [pertanyaan, hasil.pesan]
    st.session_state["proses"][len(st.session_state["riwayat"]) - 1] = hasil.panggilan
    simpan_aktif()
    if tujuan := tujuan_langsung(hasil.panggilan):
        st.session_state["arah_peta"] = tujuan  # dibaca di awal putaran berikutnya


def tampilkan_chat() -> None:
    tampilkan_riwayat()
    if teks := st.session_state["menunggu"]:
        proses_pertanyaan(teks)
        # Baru dihapus setelah selesai: jika pengguna pindah tab di tengah proses,
        # Streamlit menghentikan skrip dan pertanyaannya dijawab saat kembali ke Chat.
        st.session_state["menunggu"] = ""
        if "arah_peta" in st.session_state:
            st.rerun()
    tampilkan_contoh()


def main() -> None:
    st.set_page_config(page_title=config.NAMA_APP, page_icon=config.IKON, layout="wide")
    siapkan_sesi()
    pasang_gaya()

    tempat_riwayat, tempat_status = tampilkan_sidebar()
    tempat_pita = st.empty()
    tab_chat, tab_peta = st.tabs([TAB_CHAT, TAB_PETA], key="tab", on_change="rerun")
    if tab_peta.open:
        pita_besar = False
        tampilkan_pita(tempat_pita, pita_besar)
        with tab_peta:
            tampilkan_peta()
    else:
        # Di luar tab, supaya kotak ketik tetap menempel di bawah layar.
        if teks := st.chat_input("Tanya soal karhutla"):
            ajukan(teks)
        pita_besar = not (st.session_state["riwayat"] or st.session_state["menunggu"])
        tampilkan_pita(tempat_pita, pita_besar)
        with tab_chat:
            tampilkan_chat()
    with tempat_riwayat.container():
        tampilkan_daftar_percakapan()
    tempat_status.html(status_html(periksa_koneksi()))
    segarkan_pita(tempat_pita, pita_besar)


if __name__ == "__main__":
    main()
