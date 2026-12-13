"""Riwayat percakapan di sidebar, seperti daftar "Recents" pada aplikasi chat.

Tiap browser mendapat kode acak di alamat (``?sesi=...``). Percakapannya disimpan
di ``data/percakapan/<kode>.json``, jadi tetap ada setelah halaman di-refresh dan
tidak terlihat oleh pengunjung lain yang kodenya berbeda.
"""

import json
import logging
import re
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from langchain_core.messages import HumanMessage, messages_from_dict, messages_to_dict

from core.agent import PanggilanTool

log = logging.getLogger(__name__)

FOLDER = Path(__file__).resolve().parent.parent / "data" / "percakapan"
MAKS_PERCAKAPAN = 30
PANJANG_JUDUL = 38
_POLA_KODE = re.compile(r"[0-9a-f]{32}")
COOKIE = "si_jaga_sesi"


def kode_baru() -> str:
    return uuid.uuid4().hex


def kode_sah(kode: object) -> bool:
    """Hanya kode buatan kita yang diterima, agar tidak bisa dipakai menunjuk file lain."""
    return isinstance(kode, str) and _POLA_KODE.fullmatch(kode) is not None


def skrip_cookie(kode: str) -> str:
    """Simpan kode di cookie browser selama setahun. Kode sudah divalidasi, jadi aman disisipkan."""
    if not kode_sah(kode):
        return ""
    return f"<script>document.cookie = '{COOKIE}={kode}; max-age=31536000; path=/; SameSite=Lax';</script>"


def judul_dari(riwayat: list) -> str:
    """Judul = pertanyaan pertama, dipotong agar muat satu baris."""
    pertama = next((p.text for p in riwayat if isinstance(p, HumanMessage)), "")
    teks = " ".join(pertama.split())
    if len(teks) <= PANJANG_JUDUL:
        return teks or "Percakapan baru"
    return teks[:PANJANG_JUDUL].rsplit(" ", 1)[0] + "..."


def rekam(daftar: dict, id_: str, riwayat: list, proses: dict) -> None:
    """Masukkan percakapan aktif ke daftar. Percakapan kosong tidak dicatat."""
    if not riwayat:
        daftar.pop(id_, None)
        return
    lama = daftar.get(id_, {})
    daftar[id_] = {
        "judul": lama.get("judul") or judul_dari(riwayat),
        "diubah": datetime.now().isoformat(timespec="microseconds") if lama.get("riwayat") != riwayat else lama["diubah"],
        "riwayat": list(riwayat),
        "proses": dict(proses),
    }
    # Yang paling lama tidak dibuka dibuang agar file tidak terus membesar.
    for lewat in urutkan(daftar)[MAKS_PERCAKAPAN:]:
        daftar.pop(lewat)


def urutkan(daftar: dict) -> list[str]:
    """Id percakapan, yang terakhir diubah paling atas."""
    return sorted(daftar, key=lambda i: daftar[i]["diubah"], reverse=True)


def _ke_json(daftar: dict) -> str:
    isi = {
        id_: {
            "judul": p["judul"],
            "diubah": p["diubah"],
            "riwayat": messages_to_dict(p["riwayat"]),
            "proses": {str(n): [asdict(t) for t in daftar_tool] for n, daftar_tool in p["proses"].items()},
        }
        for id_, p in daftar.items()
    }
    return json.dumps(isi, ensure_ascii=False, default=str)


def _dari_json(teks: str) -> dict:
    return {
        id_: {
            "judul": p["judul"],
            "diubah": p["diubah"],
            "riwayat": messages_from_dict(p["riwayat"]),
            "proses": {int(n): [PanggilanTool(**t) for t in d] for n, d in p["proses"].items()},
        }
        for id_, p in json.loads(teks).items()
    }


def simpan(kode: str, daftar: dict, folder: Path | None = None) -> None:
    if not kode_sah(kode):
        return
    folder = folder or FOLDER
    try:
        folder.mkdir(parents=True, exist_ok=True)
        sementara = folder / f"{kode}.tmp"
        sementara.write_text(_ke_json(daftar), encoding="utf-8")
        sementara.replace(folder / f"{kode}.json")  # utuh atau tidak sama sekali
    except OSError:
        log.exception("Riwayat percakapan gagal disimpan")


def muat(kode: str, folder: Path | None = None) -> dict:
    """Riwayat milik kode ini. File rusak atau tidak ada dianggap kosong."""
    berkas = (folder or FOLDER) / f"{kode}.json"
    if not kode_sah(kode) or not berkas.exists():
        return {}
    try:
        return _dari_json(berkas.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("Riwayat percakapan %s tidak bisa dibaca, dimulai dari kosong", kode[:6])
        return {}
