"""Uji Fase 4: system prompt dan pengaman halusinasi. Tanpa internet dan tanpa kuota Gemini."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from core.agent import _KLAIM_DATA, jawab
from core.prompts import susun_system_prompt
from tests.test_fase2 import LLMPalsu, minta
from tools.registry import SEMUA_TOOL

TANYA = [HumanMessage("Riau besok kebakaran?")]


@pytest.mark.parametrize("bagian", ["DARURAT", "AMBIGU", "BATAS KEMAMPUAN", "KEAMANAN", "PRIORITAS"])
def test_prompt_memuat_bagian(bagian):
    assert bagian in susun_system_prompt()


def test_prompt_tanpa_sisa_format():
    assert "{" not in susun_system_prompt()


@pytest.mark.parametrize("teks", [
    "Tidak ada titik panas di Riau.", "Ada **18** titik panas.", "Menurut NASA FIRMS sepi.",
    "Sumber: Kemenkes, 2026", "Hubungi 0811-7612-000.", "Telepon 021-5704618.", "Kantor (0741) 5913258.",
])
def test_klaim_data_dikenali(teks):
    assert _KLAIM_DATA.search(teks)


@pytest.mark.parametrize("teks", [
    "Menjauh sekarang dan hubungi 112.", "Kamu bisa tanya jumlah titik panas di provinsimu.",
    "Aku tidak bisa meramal.", "Lokasi mana yang kamu maksud?",
])
def test_bukan_klaim_data(teks):
    assert not _KLAIM_DATA.search(teks)


def test_klaim_tanpa_tool_dipaksa_cek():
    llm = LLMPalsu([AIMessage("Tidak ada titik panas di Riau."), minta("tidak_ada", {}), AIMessage("Maaf, gagal.")])
    hasil = jawab(llm, TANYA, SEMUA_TOOL)
    assert hasil.pesan.text == "Maaf, gagal." and len(hasil.panggilan) == 1


def test_klaim_tanpa_tool_yang_ngotot_dibuang():
    llm = LLMPalsu([AIMessage("Ada 5 titik panas."), AIMessage("Ada 5 titik panas.")])
    hasil = jawab(llm, TANYA, SEMUA_TOOL)
    assert "belum berhasil mengecek" in hasil.pesan.text and not hasil.panggilan
