# Verifikasi data titik panas

Dijalankan 11-12-2026 16:28 WIB dengan `python eval/verifikasi_data.py`. Satelit: NOAA-20, NOAA-21, semua tingkat confidence.

| Wilayah | Rentang (hari) | Unduhan FIRMS langsung | Tool chatbot | Selisih |
|---|---|---|---|---|
| Riau | 1 | 2 | 2 | +0 |
| Kalimantan Tengah | 1 | 16 | 16 | +0 |
| Kalimantan Timur | 1 | 184 | 184 | +0 |
| Papua Selatan | 1 | 169 | 169 | +0 |
| Seluruh Indonesia | 1 | 604 | 604 | +0 |
| Riau | 3 | 2 | 2 | +0 |
| Kalimantan Tengah | 3 | 25 | 25 | +0 |
| Kalimantan Timur | 3 | 353 | 353 | +0 |
| Papua Selatan | 3 | 431 | 431 | +0 |
| Seluruh Indonesia | 3 | 1688 | 1688 | +0 |

Kedua cara memakai berkas batas wilayah yang sama. Selisih kecil bisa muncul jika FIRMS menambah data di antara dua unduhan, atau jika titik tepat di garis batas provinsi.
