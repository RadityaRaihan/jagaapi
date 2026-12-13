"""Bandingkan jumlah titik panas dari tool chatbot dengan unduhan FIRMS langsung.

Menjalankan: python eval/verifikasi_data.py

Unduhan, jendela waktu, dan penentuan provinsi di sini ditulis terpisah dari tools/,
agar kesalahan di tool tidak ikut tersalin. Batas wilayahnya memakai berkas yang sama.
"""

import csv
import io
import json
import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))

import requests  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import shape  # noqa: E402

import config  # noqa: E402
from tools.registry import cari_titik_panas, rekap_titik_panas  # noqa: E402

SATELIT = {"VIIRS_NOAA20_NRT": "NOAA-20", "VIIRS_NOAA21_NRT": "NOAA-21"}
PROVINSI = ("Riau", "Kalimantan Tengah", "Kalimantan Timur", "Papua Selatan")
RENTANG_HARI = (1, 3)


def unduh(hari: int, sampai: datetime) -> list[dict]:
    """Baris CSV asli FIRMS yang waktunya masuk ``hari`` x 24 jam terakhir."""
    mulai = sampai - timedelta(days=hari)
    kunci, baris = config.ambil_setelan("FIRMS_MAP_KEY"), []
    for sumber in SATELIT:
        url = (
            f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{kunci}/{sumber}/"
            f"{config.BBOX_INDONESIA}/{hari + 1}/{mulai:%Y-%m-%d}"
        )
        try:
            r = requests.get(url, timeout=60)
        except requests.RequestException:
            sys.exit("Unduhan FIRMS gagal.")  # pesan aslinya memuat MAP_KEY
        if r.status_code != 200 or not r.text.startswith("latitude"):
            sys.exit(f"Unduhan FIRMS gagal (kode {r.status_code}).")
        for b in csv.DictReader(io.StringIO(r.text)):
            waktu = datetime.strptime(b["acq_date"] + b["acq_time"].zfill(4), "%Y-%m-%d%H%M")
            if waktu >= mulai:
                baris.append({"titik": shapely.Point(float(b["longitude"]), float(b["latitude"])), "sumber": sumber})
    return baris


def wilayah() -> dict[str, list]:
    """Nama provinsi -> daftar geometri kab/kota."""
    fitur = json.loads((config.DIR_DATA / "kabkota.geojson").read_text(encoding="utf-8"))["features"]
    per_provinsi: dict[str, list] = {}
    for f in fitur:
        per_provinsi.setdefault(f["properties"]["provinsi"], []).append(shape(f["geometry"]))
    return per_provinsi


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    logging.getLogger("streamlit").setLevel(logging.ERROR)
    batas, tabel = wilayah(), []
    for daftar in batas.values():
        shapely.prepare(daftar)
    sampai = datetime.now(UTC).replace(tzinfo=None)
    for hari in RENTANG_HARI:
        mentah = unduh(hari, sampai)
        hitung = {p: sum(any(g.covers(b["titik"]) for g in daftar) for b in mentah) for p, daftar in batas.items()}
        tool = {p: cari_titik_panas.invoke({"provinsi": p, "hari": hari})["jumlah"] for p in PROVINSI}
        for p in PROVINSI:
            tabel.append((p, hari, hitung[p], tool[p]))
        tabel.append(("Seluruh Indonesia", hari, sum(hitung.values()), rekap_titik_panas.invoke({"hari": hari})["jumlah"]))
        print(f"{hari} hari: {len(mentah)} baris di kotak unduhan (termasuk negara tetangga dan laut)")
    isi = [
        "# Verifikasi data titik panas",
        "",
        f"Dijalankan {sampai + timedelta(hours=7):%d-%m-%Y %H:%M} WIB dengan `python eval/verifikasi_data.py`. "
        f"Satelit: {', '.join(SATELIT.values())}, semua tingkat confidence.",
        "",
        "| Wilayah | Rentang (hari) | Unduhan FIRMS langsung | Tool chatbot | Selisih |",
        "|---|---|---|---|---|",
        *(f"| {p} | {h} | {a} | {b} | {b - a:+d} |" for p, h, a, b in tabel),
        "",
        "Kedua cara memakai berkas batas wilayah yang sama. Selisih kecil bisa muncul jika FIRMS menambah "
        "data di antara dua unduhan, atau jika titik tepat di garis batas provinsi.",
        "",
    ]
    HASIL = AKAR / "eval" / "results"
    HASIL.mkdir(parents=True, exist_ok=True)
    (HASIL / "verifikasi_data.md").write_text("\n".join(isi), encoding="utf-8", newline="\n")
    print("\n".join(isi))


if __name__ == "__main__":
    main()
