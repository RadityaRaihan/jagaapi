"""Susun poster A3 dari hasil uji terbaru, lalu cetak ke PDF lewat Chrome atau Edge.

Memakai hasil_uji.csv : python docs/poster/buat_poster.py
Memakai CSV lain      : python docs/poster/buat_poster.py eval/results/arsip/putaran2/hasil_uji.csv

Jika kolom status di CSV sudah diisi semua, poster memakai status itu. Jika belum, poster
memakai cek otomatis dan menandai hasilnya sebagai sementara.
"""

import logging
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
AKAR = FOLDER.parents[1]
sys.path[:0] = [str(AKAR), str(AKAR / "eval")]
logging.getLogger("streamlit").setLevel(logging.ERROR)

from core.rag import muat_potongan  # noqa: E402
from core.tampilan import angka, gambar_citra  # noqa: E402
from run_eval import CSV, KOLOM_STATUS, baca_csv  # noqa: E402
from tools import firms, geo  # noqa: E402

PERAMBAN = (
    Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
)
NAMA_KATEGORI = {
    "Basic Information Query": "Informasi dasar",
    "Contextual Question": "Pertanyaan kontekstual",
    "Multi-turn Conversation": "Percakapan bertahap",
    "Ambiguous Question": "Pertanyaan ambigu",
    "Out-of-Domain Question": "Di luar domain",
    "Knowledge Limitation": "Keterbatasan data",
}


def olah_hasil(berkas: Path) -> dict[str, str]:
    """Isi bagian hasil pengujian."""
    df = baca_csv(berkas)
    final = bool(df[KOLOM_STATUS].str.strip().ne("").all())
    df["sesuai"] = (
        df[KOLOM_STATUS].str.strip().str.lower().eq("sesuai") if final else df["Cek otomatis"].eq("Lolos")
    )
    baris = ""
    for kategori, nama in NAMA_KATEGORI.items():
        isi = df.loc[df["Kategori"] == kategori, "sesuai"]
        kotak = "".join(f'<i class="{"ya" if s else "tidak"}"></i>' for s in isi)
        baris += (
            f"<tr><td>{nama}<small>{kategori}</small></td><td class=kotak>{kotak}</td>"
            f"<td class=n>{int(isi.sum())} dari {len(isi)}</td></tr>"
        )
    detik = [float(x) for sel in df["Waktu respons (detik)"] for x in re.findall(r"\d+\.\d", sel)]
    cepat = sum(d < 10 for d in detik)
    return {
        "BARIS_HASIL": baris,
        "LOLOS": str(int(df["sesuai"].sum())),
        "KASUS": str(len(df)),
        "RATA_DETIK": f"{sum(detik) / len(detik):.1f}".replace(".", ","),
        "CEPAT": f"{cepat} dari {len(detik)}",
        "CATATAN_HASIL": "Dinilai kelompok terhadap perilaku yang diharapkan."
        if final
        else "Hasil sementara dari pemeriksaan otomatis.",
    }


def olah_peta() -> dict[str, str]:
    df = firms.ambil_titik_panas(1).df
    tanggal, jam, zona = geo.waktu_lokal(df["waktu_utc"].max(), "Jawa Barat").split()
    return {"PETA": gambar_citra(df), "JUMLAH": angka(len(df)), "WAKTU": f"{tanggal} pukul {jam} {zona}"}


def cetak_pdf(html: Path, pdf: Path) -> None:
    peramban = next((p for p in PERAMBAN if p.exists()), None)
    if not peramban:
        sys.exit("Chrome atau Edge tidak ditemukan.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        subprocess.run(
            [peramban, "--headless=new", f"--user-data-dir={profil}", "--no-pdf-header-footer",
             "--virtual-time-budget=15000", f"--print-to-pdf={pdf}", html.as_uri()],
            check=True, capture_output=True, timeout=90,
        )  # fmt: skip


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    berkas = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else CSV
    isi = {**olah_hasil(berkas), **olah_peta(), "POTONGAN": str(len(muat_potongan()))}
    teks = (FOLDER / "templat.html").read_text(encoding="utf-8")
    for kunci, nilai in isi.items():
        teks = teks.replace(f"@@{kunci}@@", nilai)
    if sisa := re.findall(r"@@\w+@@", teks):
        sys.exit(f"Belum terisi: {sisa}")
    html = FOLDER / "poster.html"
    html.write_text(teks, encoding="utf-8")
    cetak_pdf(html, FOLDER / "Poster_Si_Jaga_Api_A3.pdf")
    print(f"Poster jadi. Hasil uji: {isi['LOLOS']} dari {isi['KASUS']} ({isi['CATATAN_HASIL']})")


if __name__ == "__main__":
    main()
