---
topik: Titik panas (hotspot)
diakses: 2026-12-11
sumber:
  databoks:
    nama: Databoks, mengutip SiPongi Kementerian Kehutanan
    url: https://databoks.katadata.co.id/lingkungan/statistik/53f7a2f30f1fd38/4746-hotspot-terdeteksi-di-indonesia-dalam-24-jam-terakhir-jumat-30-oktober-2026
    tahun: 2026
  kemenhut:
    nama: Siaran pers Kementerian Kehutanan SP.578
    url: https://www.kehutanan.go.id/pers/kemenhut-perkuat-operasi-karhutla-di-kalteng-dan-kalbar-61-armada-udara-terus-disiagakan
    tahun: 2026
  viirs:
    nama: Katalog data NASA FIRMS VIIRS 375 m
    url: https://developers.google.com/earth-engine/datasets/catalog/NASA_LANCE_SNPP_VIIRS_C2?hl=en
    tahun: 2026
  firms:
    nama: Catatan penting NASA FIRMS Fire Alerts
    url: https://firms.modaps.eosdis.nasa.gov/alerts/notes.php
    tahun: 2026
  awan:
    nama: Blog NASA FIRMS, The Impact of Cloud on Active Fire Detections
    url: https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2024/08/07/382276882/The+Impact+of+Cloud+on+Active+Fire+Detections
    tahun: 2024
  atribut:
    nama: NASA FIRMS, atribut data VIIRS
    url: https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html
    tahun: 2026
  p8:
    nama: Permen LHK P.8/2018 tentang pengecekan lapangan titik panas
    url: https://www.peraturan.go.id/files/bn374-2018.pdf
    tahun: 2018
---

## Apa itu titik panas atau hotspot?

Titik panas (hotspot) adalah titik koordinat yang suhu permukaannya lebih tinggi daripada daerah di sekitarnya, menurut pantauan satelit. Jumlah titik panas bukan jumlah kejadian kebakaran. Namun, titik panas yang banyak dan bergerombol di satu wilayah mengindikasikan adanya kebakaran hutan atau lahan.

[sumber: databoks]

## Apakah titik panas pasti kebakaran?

Tidak. Titik panas adalah tanda awal dari satelit dan masih perlu dicek langsung di lapangan (groundcheck) oleh petugas sebelum dipastikan sebagai kebakaran. Jadi titik panas belum tentu api.

[sumber: kemenhut, databoks]

## Arti tingkat kepercayaan (confidence)

Tingkat kepercayaan menunjukkan seberapa besar kemungkinan titik panas itu memang kebakaran. SiPongi membaginya menjadi tiga: rendah (0–29), sedang (30–79), dan tinggi (80–100). Makin tinggi nilainya, makin besar kemungkinan terjadi kebakaran hutan dan lahan di sana.

[sumber: p8, databoks]

## Confidence pada satelit VIIRS

Satelit VIIRS tidak memakai angka, tetapi tiga kelas: low (rendah), nominal (sedang), dan high (tinggi). Kelas rendah pada siang hari biasanya terkait pantulan sinar matahari dan beda suhu yang lemah. Kelas sedang berarti beda suhunya kuat dan bebas pantulan matahari. Kelas tinggi berarti piksel sensor sampai jenuh karena sangat panas.

[sumber: viirs]

## Arti FRP (fire radiative power)

FRP adalah kekuatan pancaran panas yang terukur pada satu piksel satelit, dalam satuan megawatt (MW). Data near-realtime ini tidak dianggap setara kualitas ilmiah, jadi pakailah sebagai petunjuk, bukan ukuran pasti.

[sumber: viirs]

## Arti brightness (suhu kecerahan)

Brightness adalah suhu kecerahan piksel titik panas yang terukur sensor satelit, dalam satuan Kelvin. Pada VIIRS, nilai utamanya berasal dari kanal inframerah I-4.

[sumber: atribut]

## Mengapa kebakaran bisa tidak terdeteksi satelit?

Kebakaran bisa luput karena beberapa hal: api mulai dan padam di antara dua lintasan satelit; tertutup awan, asap tebal, atau tajuk pohon; atau, untuk satelit MODIS, api terlalu kecil atau kurang panas. Karena itu, tidak adanya titik panas bukan jaminan tidak ada api.

[sumber: firms]

## Pengaruh awan dan asap tebal

Sensor satelit tidak bisa melihat api di bawah awan tebal atau asap pekat. Pada kebakaran Jasper di Kanada tahun 2024, misalnya, tidak ada deteksi selama beberapa hari karena awan tebal, padahal sebelumnya api sudah terpantau.

[sumber: awan]

## Perbedaan MODIS dan VIIRS

MODIS memiliki ketelitian 1 km, sedangkan VIIRS 375 m. VIIRS mendeteksi jauh lebih banyak titik api daripada MODIS. Si Jaga Api memakai VIIRS di satelit NOAA-20 dan NOAA-21, dengan MODIS sebagai cadangan.

[sumber: firms, viirs]
