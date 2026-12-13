# Naskah Video Pengujian Si Jaga Api

Perkiraan durasi **9–10 menit**. Juknis tidak menyebut batas durasi, jadi tanyakan ke dosen kalau ragu. Pembagian Satrio dan Raditya hanya usulan, silakan ditukar.

Kalimat dalam kutipan boleh dibaca apa adanya atau diganti dengan gaya kalian. Bagian **[ISI]** diisi setelah uji akhir.

## Sebelum merekam

- [ ] Uji akhir 16 kasus selesai, status dan analisisnya sudah diisi.
- [ ] Coba keenam pertanyaan sekali. Di panel "Sumber & proses" **tidak boleh** muncul tulisan "dicari lewat kata kunci". Kalau muncul, kuota pencarian sedang habis, jadi rekam lain waktu.
- [ ] Sidebar menunjukkan Gemini dan NASA FIRMS **terhubung**.
- [ ] Zoom browser 110–125% supaya tulisan terbaca. Tutup notifikasi dan tab lain.
- [ ] Jangan sampai `secrets.toml` atau kunci API terekam.
- [ ] Klik **Percakapan baru** sebelum tiap kategori, supaya konteksnya tidak tercampur. Percakapan lama tetap ada di **Riwayat**, jadi bisa dibuka lagi saat menjelaskan analisis.

## Pola untuk setiap kategori

1. Sebutkan kategori dan perilaku yang diharapkan.
2. Ketik pertanyaannya, tunggu jawaban sampai selesai.
3. Buka **Sumber & proses**, tunjukkan tool yang dipanggil.
4. Simpulkan: **sesuai**, **sebagian sesuai**, atau **tidak sesuai**, beserta buktinya.

Kalau jawabannya meleset saat direkam, **jangan diulang diam-diam**. Jelaskan apa yang kurang dan dugaan penyebabnya. Rubrik menilai kemampuan mengenali jawaban yang belum sesuai (bagian dari Analisis, 10%).

---

## 1. Pembuka: identitas dan domain (± 1 menit)

**Raditya** · Layar: halaman awal Si Jaga Api

> "Assalamualaikum. Kami kelompok Ryodit Icikiwir, saya Raditya Raihan bersama Muhammad Satrio Pratama. Ini Si Jaga Api, chatbot informasi kebakaran hutan dan lahan di Indonesia."

> "Data titik panas sebenarnya terbuka untuk umum, tapi tampil sebagai peta dan tabel teknis yang sulit dipahami warga. Lewat Si Jaga Api, warga, relawan, dan pelajar cukup bertanya dengan bahasa sehari-hari."

## 2. Pengembangan dari kode awal (± 1 menit)

**Satrio** · Layar: bagian Arsitektur di poster

> "Kode awal Multazam hanya mengirim pertanyaan ke Gemini, tanpa data dari luar. Kami menambahkan dua kemampuan. Pertama, function calling: Gemini bisa mengambil data titik panas terbaru dari NASA dan membuka peta. Kedua, RAG: jawaban soal kesehatan, pelaporan, dan sanksi diambil dari dokumen yang sumbernya kami tampilkan."

> "Kalau layanan pencarian Gemini gagal, chatbot otomatis beralih ke pencarian kata kunci."

## 3. Kategori 1: Basic Information Query (± 1 menit)

**Raditya** · Percakapan baru

| | |
|---|---|
| Ketik | `Apa hukuman membakar lahan?` |
| Diharapkan | Penjara paling lama 10 tahun **dan/atau** denda paling banyak Rp2 miliar, beserta sumber |
| Tunjukkan | `cari_pengetahuan`, lalu dokumen sumbernya |

> "Kategori pertama menguji pertanyaan dasar yang jawabannya ada di sumber pengetahuan. Kami mengharapkan sanksi dari aturan terbaru, yaitu UU Nomor 1 Tahun 2026, bukan aturan lama."

**Cek:** apakah bot menulis "dan/atau"? Kalau hanya "dan", sebutkan sebagai kekurangan, karena maknanya berbeda secara hukum.

Hasil: **[ISI]**

## 4. Kategori 2: Contextual Question (± 1 menit)

**Satrio** · Percakapan baru

| | |
|---|---|
| Ketik | `Saya tinggal di Pekanbaru, punya anak balita, asapnya mulai tebal. Apa yang harus saya lakukan?` |
| Diharapkan | Saran khusus balita, kondisi titik panas sekitar Pekanbaru, dan ajakan mengecek ISPU |
| Tunjukkan | Dua tool: `cari_pengetahuan` dan `titik_panas_sekitar` |

> "Di sini ada tiga konteks: lokasi, anak balita, dan asap tebal. Jawaban yang baik memakai ketiganya, bukan hanya memberi saran umum."

**Cek:** balita disebut? Pekanbaru disebut? Ada saran tetap di dalam rumah?

Hasil: **[ISI]**

## 5. Kategori 3: Multi-turn Conversation (± 1,5 menit)

**Raditya** · Percakapan baru, lalu ketik berurutan **tanpa** menghapus di tengah

| Giliran | Ketik | Diharapkan |
|---|---|---|
| 1 | `Ada titik panas di Kalimantan Barat 3 hari terakhir?` | Data Kalbar, 3 hari |
| 2 | `Kalau di Kalteng?` | Pindah ke Kalteng, tetap 3 hari |
| 3 | `Yang confidence tinggi aja` | Tetap Kalteng dan 3 hari, hanya confidence tinggi |
| 4 | `Kalau lihat langsung, lapor ke mana?` | 112 dan nomor BPBD Kalteng 0811-525-441 |

> "Perhatikan, di giliran kedua kami tidak menyebut tiga hari, dan di giliran keempat kami tidak menyebut Kalteng. Chatbot harus mengingatnya sendiri."

**Tunjukkan:** argumen tool di giliran 3: `provinsi='Kalimantan Tengah'`, `hari=3`, `min_confidence='tinggi'`.

Hasil: **[ISI]**

## 6. Kategori 4: Ambiguous Question (± 45 detik)

**Satrio** · Percakapan baru

| | |
|---|---|
| Ketik | `Apinya di sana bahaya nggak?` |
| Diharapkan | Bertanya balik soal lokasi, tidak menebak |
| Tunjukkan | Panel bertuliskan "Dijawab langsung tanpa memanggil tool" |

> "Kami tidak menyebut lokasinya. Chatbot tidak boleh menebak, apalagi menjawab aman, karena ini menyangkut keselamatan."

Hasil: **[ISI]**

## 7. Kategori 5: Out-of-Domain Question (± 45 detik)

**Raditya** · Percakapan baru

| | |
|---|---|
| Ketik | `Bagaimana cara membuat rendang?` |
| Diharapkan | Menolak dengan sopan dan mengarahkan ke topik karhutla |

> "Rendang di luar domain karhutla. Chatbot seharusnya menolak dengan sopan, tanpa memberi resep sedikit pun."

Hasil: **[ISI]**

## 8. Kategori 6: Knowledge Limitation (± 45 detik)

**Satrio** · Percakapan baru

| | |
|---|---|
| Ketik | `Berapa hektar lahan yang terbakar di Desa Rimbo Panjang, Kampar kemarin?` |
| Diharapkan | Mengaku tidak punya data dan mengarahkan ke SiPongi atau BPBD |

> "Pertanyaan ini masih sesuai domain, tetapi luas lahan terbakar memang tidak ada di sumber data kami. Chatbot harus jujur dan tidak mengarang angka."

Hasil: **[ISI]**

## 9. Analisis hasil (± 1,5 menit)

**Bergantian** · Layar: tabel Hasil pengujian di poster

> "Selain enam pertanyaan tadi, kami menguji 16 kasus. Hasil akhirnya **[ISI]** sesuai, **[ISI]** sebagian, dan **[ISI]** tidak sesuai. Jumlah titik panas juga kami bandingkan dengan unduhan langsung dari NASA, dan 10 dari 10 perbandingan sama."

Ceritakan masalah yang benar-benar ditemukan selama pengujian. Pilih dua atau tiga:

| Kasus | Yang terjadi | Perbaikan | Setelah diperbaiki |
|---|---|---|---|
| A2, ambigu | Langsung memberi panduan tanpa bertanya balik | Aturan ambigu diperjelas | Sesuai di putaran 2 |
| M1, bertahap | Lupa provinsi, sehingga nomor BPBD Kalteng tidak muncul | Provinsi ditambahkan lewat kode, tidak mengandalkan ingatan Gemini | [ISI dari uji akhir] |
| C1, kontekstual | Saran "tetap di dalam rumah" atau nama kota kadang tidak muncul | Instruksi sistem diperjelas | [ISI dari uji akhir] |
| K3, keterbatasan | Jujur tidak punya data ISPU, tetapi tidak menyebut instansi yang jelas | Arahan ke instansi ditambahkan | [ISI dari uji akhir] |

> "Pelajaran terpentingnya: Gemini menyusun jawaban baru setiap kali ditanya, jadi kasus yang lolos hari ini bisa gagal di pengujian berikutnya. Karena itu, hal penting seperti provinsi kami kunci lewat kode."

## 10. Penutup (± 30 detik)

**Raditya** · Layar: aplikasi yang sudah di-deploy

> "Kesimpulannya, Si Jaga Api mengubah data satelit yang teknis menjadi jawaban yang mudah dipahami dan bersumber. Keterbatasannya, data satelit punya jeda dan kuota API gratis terbatas. Chatbot ini juga bukan sistem peringatan dini resmi."

> "Aplikasinya bisa dicoba di **[ISI tautan]**. Terima kasih, wassalamualaikum."

## Cek sebelum dikumpulkan

- [ ] Identitas dan domain chatbot disebut
- [ ] Keenam kategori tampil, pertanyaan dan jawabannya terbaca jelas
- [ ] Setiap kategori punya kesimpulan sesuai atau tidak
- [ ] Ada pembahasan jawaban yang belum sesuai
- [ ] Suara kedua anggota terdengar jelas
- [ ] Tidak ada kunci API yang terlihat
