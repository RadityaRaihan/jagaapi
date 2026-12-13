"""Agen percakapan: loop tool-calling di atas pola pesan LangChain dari starter."""

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool

import config
from core.prompts import susun_system_prompt
from tools import geo

log = logging.getLogger(__name__)

_JAWABAN_KOSONG = "Maaf, aku belum berhasil menyusun jawaban. Coba tanyakan dengan kalimat lain, ya."


_TANYA_KONTAK = re.compile(r"\b(lapor|kontak|nomor|telepon|hubungi)", re.IGNORECASE)
_TANPA_DATA = "Maaf, aku belum berhasil mengecek datanya. Coba tanyakan lagi, ya."
# Ciri jawaban yang mengaku berdasar data: menyebut sumber, jumlah titik panas, atau nomor telepon.
_KLAIM_DATA = re.compile(
    r"FIRMS|\bsumber\W{0,4}:"
    r"|\b(?:\d+|tidak ada|nihil)\W{1,4}titik\W(?:panas|api)"
    r"|\b0\d{2,3}[- )]*\d{3,}",
    re.IGNORECASE,
)


@dataclass
class PanggilanTool:
    """Catatan satu pemanggilan tool, untuk ditampilkan di UI dan evaluasi."""

    nama: str
    argumen: dict
    hasil: str


@dataclass
class Jawaban:
    pesan: AIMessage
    panggilan: list[PanggilanTool] = field(default_factory=list)


def potong_riwayat(riwayat: list[BaseMessage], maks: int) -> list[BaseMessage]:
    """Ambil paling banyak ``maks`` pesan terakhir, dimulai dari pesan pengguna."""
    potongan = riwayat[-maks:]
    while potongan and not isinstance(potongan[0], HumanMessage):
        potongan = potongan[1:]
    return potongan


def lengkapi_lokasi(panggilan: dict, riwayat: list[BaseMessage]) -> dict:
    """Tambahkan provinsi terakhir yang disebut pengguna ke pencarian kontak.

    LLM kadang lupa menyertakannya, sehingga yang keluar hanya kontak nasional.
    """
    tanya = str(panggilan["args"].get("pertanyaan", ""))
    if panggilan["name"] != "cari_pengetahuan" or not _TANYA_KONTAK.search(tanya) or geo.provinsi_disebut(tanya):
        return panggilan
    for pesan in reversed(riwayat):
        if isinstance(pesan, HumanMessage) and (provinsi := geo.provinsi_disebut(pesan.text)):
            return {**panggilan, "args": {**panggilan["args"], "pertanyaan": f"{tanya} di {provinsi}"}}
    return panggilan


def _jalankan(panggilan: dict, tools: dict[str, BaseTool]) -> ToolMessage:
    """Eksekusi satu tool call. Kegagalan dikembalikan ke LLM, bukan dilempar."""
    nama = panggilan["name"]
    if nama not in tools:
        isi = f"GAGAL: tool '{nama}' tidak ada."
    else:
        try:
            return tools[nama].invoke({**panggilan, "type": "tool_call"})
        except Exception:
            log.exception("Tool %s gagal", nama)
            isi = "GAGAL: tool tidak bisa dijalankan. Jangan mengarang datanya."
    return ToolMessage(isi, tool_call_id=panggilan["id"], name=nama, status="error")


def jawab(llm: BaseChatModel, riwayat: list[BaseMessage], tools: Sequence[BaseTool] = ()) -> Jawaban:
    """Jawab pertanyaan terakhir di ``riwayat``, memanggil tool bila perlu."""
    per_nama = {t.name: t for t in tools}
    model = llm.bind_tools(list(tools)) if tools else llm
    pesan: list[BaseMessage] = [
        SystemMessage(susun_system_prompt()),
        *potong_riwayat(riwayat, config.MAKS_PESAN_RIWAYAT),
    ]
    catatan: list[PanggilanTool] = []

    for _ in range(config.MAKS_ITERASI_TOOL):
        balasan = model.invoke(pesan)
        if not balasan.tool_calls and tools and not catatan and _KLAIM_DATA.search(balasan.text):
            # Pengaman halusinasi: mengaku punya data padahal tidak membuka tool apa pun.
            log.warning("Jawaban tanpa data dibuang, model diminta memakai tool")
            balasan = llm.bind_tools(list(tools), tool_choice="any").invoke(pesan)
            if not balasan.tool_calls:
                balasan = AIMessage(_TANPA_DATA)
        if not balasan.tool_calls:
            break
        pesan.append(balasan)
        for panggilan in balasan.tool_calls:
            panggilan = lengkapi_lokasi(panggilan, riwayat)
            hasil = _jalankan(panggilan, per_nama)
            pesan.append(hasil)
            catatan.append(PanggilanTool(panggilan["name"], panggilan["args"], hasil.text))
    else:
        # Jatah iterasi habis: paksa jawaban dari data yang sudah terkumpul.
        balasan = llm.invoke(pesan)

    # Hanya teks yang disimpan ke riwayat, agar tool call tidak tertinggal tanpa ToolMessage.
    return Jawaban(AIMessage(balasan.text.strip() or _JAWABAN_KOSONG), catatan)
