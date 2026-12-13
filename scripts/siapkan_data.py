"""Bangun data/kabkota.geojson dan data/kota_acuan.csv dari data sumber publik.

Cukup dijalankan sekali; hasilnya sudah tersimpan di folder data/.

    python scripts/siapkan_data.py indonesia_districts.geojson cities5000.zip

Sumber:
- Batas kab/kota: Badan Informasi Geospasial (edisi Juni 2026), olahan
  https://github.com/dmxsan/indonesia-admin-boundaries
- Kota: GeoNames cities5000 (CC BY 4.0), https://download.geonames.org/export/dump/
"""

import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape

DATA = Path(__file__).resolve().parent.parent / "data"
TOLERANSI_DERAJAT = 0.003  # sekitar 330 m, di bawah ketelitian piksel VIIRS (375 m)


def bulatkan(koordinat):
    if isinstance(koordinat, (int, float)):
        return round(koordinat, 4)
    return [bulatkan(k) for k in koordinat]


def main(berkas_batas: str, berkas_kota: str) -> None:
    fitur = json.loads(Path(berkas_batas).read_text(encoding="utf-8"))["features"]
    asli = [shape(f["geometry"]) for f in fitur]
    geometri = shapely.make_valid(shapely.coverage_simplify(asli, TOLERANSI_DERAJAT))

    hasil = []
    for f, g in zip(fitur, geometri):
        isi = mapping(g)
        isi = {"type": isi["type"], "coordinates": bulatkan(isi["coordinates"])}
        sifat = {"provinsi": f["properties"]["WADMPR"], "kabkota": f["properties"]["WADMKK"]}
        hasil.append({"type": "Feature", "properties": sifat, "geometry": isi})
    (DATA / "kabkota.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": hasil}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    pohon = shapely.STRtree(asli)
    with zipfile.ZipFile(berkas_kota) as z:
        teks = io.StringIO(z.read("cities5000.txt").decode("utf-8"))
    baris = []
    for r in csv.reader(teks, delimiter="\t", quoting=csv.QUOTE_NONE):
        if r[8] != "ID":
            continue
        i = int(pohon.nearest(shapely.Point(float(r[5]), float(r[4]))))
        sifat = fitur[i]["properties"]
        baris.append((r[1], sifat["WADMPR"], sifat["WADMKK"], float(r[4]), float(r[5]), int(r[14]), r[0]))
    baris.sort(key=lambda b: (b[1], b[0]))
    with open(DATA / "kota_acuan.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nama", "provinsi", "kabkota", "lat", "lon", "populasi", "geonameid"])
        w.writerows(baris)
    print(len(hasil), "kab/kota;", len(baris), "kota")


if __name__ == "__main__":
    main(*sys.argv[1:])
