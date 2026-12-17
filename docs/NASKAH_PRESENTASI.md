# Naskah Presentasi Si Jaga Api

Durasi sekitar 10 menit (9–9,5 menit isi, sisanya untuk perpindahan slide), 12 slide, dua pembicara. Tiap slide berisi poin untuk ditulis di slide dan narasi untuk diucapkan. Narasi boleh disampaikan dengan kata-kata sendiri, asal isinya sama.

| Bagian | Pembicara | Slide | Durasi |
|---|---|---|---|
| Pembukaan, pengertian, pengguna, sumber data | Satrio | 1–3 | 2 menit |
| Masalah yang diselesaikan, metode, teknologi, cara kerja | Raditya | 4–7 | 2,5 menit |
| Fitur tanya di chatbot (demo) | Satrio | 8 | 1,5 menit |
| Fitur peta titik panas (demo) | Raditya | 9 | 1,25 menit |
| Hasil pengujian | Satrio | 10 | 0,75 menit |
| Keterbatasan, kesimpulan, penutup | Raditya | 11–12 | 1 menit |

Sebelum presentasi: buka <https://si-jaga-api.streamlit.app> beberapa menit sebelumnya supaya tidak muncul layar "app is sleeping". Angka titik panas saat demo akan berbeda dari poster karena datanya diperbarui setiap hari.

---

## Slide 1. Pembukaan (± 20 detik) · Satrio

**Di slide**
- Si Jaga Api: chatbot pemantau kebakaran hutan dan lahan di Indonesia
- Kelompok Ryodit Icikiwir: Muhammad Satrio Pratama, Raditya Raihan
- UAS Sains Data, UIN Sunan Gunung Djati Bandung

**Narasi**
> Assalamualaikum. Kami dari kelompok Ryodit Icikiwir, saya Satrio dan ini Raditya. Kami akan mempresentasikan Si Jaga Api, chatbot informasi kebakaran hutan dan lahan di Indonesia.

---

## Slide 2. Pengertian (± 50 detik) · Satrio

**Di slide**
- **Karhutla:** kebakaran hutan dan lahan, sering terjadi di Sumatera dan Kalimantan saat kemarau
- **Titik panas (hotspot):** area bersuhu tinggi yang terdeteksi satelit; belum tentu kebakaran
- **Si Jaga Api:** chatbot yang menjawab pertanyaan seputar karhutla dari data satelit dan dokumen resmi

**Narasi**
> Karhutla adalah kebakaran hutan dan lahan, yang sering terjadi di Sumatera dan Kalimantan saat kemarau. Untuk memantaunya dipakai data titik panas, yaitu area bersuhu tinggi yang terdeteksi satelit. Titik panas belum tentu kebakaran; bisa juga sumber panas lain. Si Jaga Api adalah chatbot yang kami buat untuk menjawab pertanyaan seputar karhutla dengan bahasa sehari-hari, berdasarkan data satelit dan dokumen resmi.

---

## Slide 3. Pengguna dan sumber data (± 50 detik) · Satrio

**Di slide**
- Pengguna: warga di provinsi rawan karhutla, relawan Masyarakat Peduli Api, pelajar dan mahasiswa
- Titik panas: NASA FIRMS, satelit VIIRS NOAA-20 dan NOAA-21
- Batas wilayah: Badan Informasi Geospasial dan GeoNames
- 6 dokumen pengetahuan: Kementerian Kehutanan, Kementerian Kesehatan, Permen LHK 14/2020, UU 32/2009 dan UU 1/2026, situs BPBD

**Narasi**
> Penggunanya warga di daerah rawan karhutla, relawan Masyarakat Peduli Api, serta pelajar dan mahasiswa. Data titik panas kami ambil dari NASA FIRMS, dari satelit NOAA-20 dan NOAA-21. Batas wilayah dari Badan Informasi Geospasial, untuk menentukan titik itu ada di provinsi atau kota mana. Lalu ada enam dokumen pengetahuan dari sumber resmi seperti Kementerian Kehutanan, Kementerian Kesehatan, dan undang-undang terbaru. Selanjutnya Raditya.

---

## Slide 4. Masalah yang ingin diselesaikan (± 45 detik) · Raditya

**Di slide**
- Data titik panas sudah terbuka, tetapi tampil sebagai peta dan tabel teknis
- Banyak warga mengira setiap titik panas pasti kebakaran
- Panduan asap, nomor lapor, dan aturan tersebar di banyak situs
- Tujuan: satu chatbot berbahasa sehari-hari yang selalu menyebut sumbernya

**Narasi**
> Ada tiga masalah yang ingin kami selesaikan. Data titik panas sudah terbuka, tetapi tampil sebagai peta dan tabel teknis yang sulit dibaca warga. Titik panas juga sering disalahartikan sebagai kebakaran. Dan informasi seperti cara melindungi diri dari asap, nomor untuk melapor, dan aturan pembakaran lahan tersebar di banyak situs. Jadi tujuan kami satu chatbot yang menjawab dengan bahasa sehari-hari dan selalu menyebut sumbernya.

---

## Slide 5. Metode: CRISP-DM (± 30 detik) · Raditya

**Di slide**
1. Memahami masalah
2. Memahami data
3. Menyiapkan data: wilayah, waktu lokal, dokumen per topik
4. Membangun: RAG dan function calling
5. Menguji: 16 kasus, 6 kategori

**Narasi**
> Kami memakai metode CRISP-DM: memahami masalah dan data, menyiapkan data seperti mencocokkan titik panas dengan wilayahnya dan menyusun dokumen, membangun chatbot dari kode starter, lalu mengujinya dengan 16 kasus dalam enam kategori.

---

## Slide 6. Teknologi yang digunakan (± 45 detik) · Raditya

**Di slide**
- Python 3.12 dan Streamlit: tampilan web
- Google Gemini: model bahasa
- LangChain: function calling
- RAG: embedding Gemini dan FAISS
- pydeck: peta interaktif
- GitHub dan Streamlit Community Cloud: hosting

**Narasi**
> Aplikasi ini dibuat dengan Python dan Streamlit. Jawabannya disusun oleh Google Gemini. LangChain dipakai supaya Gemini bisa memanggil tool, misalnya mengecek titik panas. Pencarian dokumen memakai RAG: dokumen diubah menjadi vektor dengan embedding Gemini, lalu dicari dengan FAISS. Petanya dibuat dengan pydeck, dan aplikasinya dijalankan di Streamlit Community Cloud sehingga bisa dibuka lewat browser.

---

## Slide 7. Cara kerja (± 40 detik) · Raditya

**Di slide**
- Pengguna bertanya, Gemini memilih tool yang diperlukan
- 5 tool: cari titik panas, titik panas sekitar kota, rekap provinsi, cari pengetahuan, buka peta
- Hasil tool disusun menjadi jawaban beserta sumber
- Jawaban yang mengaku berdasar data tanpa memanggil tool dibuang

**Narasi**
> Saat pengguna bertanya, Gemini memutuskan tool mana yang perlu dipanggil. Ada lima tool, di antaranya mencari titik panas, mencari di dokumen, dan membuka peta. Hasilnya disusun menjadi jawaban beserta sumbernya. Kalau Gemini menjawab seolah memakai data padahal tidak memanggil tool, jawaban itu dibuang supaya bot tidak mengarang angka. Fitur-fiturnya akan ditunjukkan Satrio.

---

## Slide 8. Fitur tanya di chatbot (± 1,5 menit) · Satrio

**Di slide**
- Tanya dengan bahasa sehari-hari, ada contoh pertanyaan yang tinggal diklik
- Titik panas per provinsi, kota, atau radius, 1–7 hari terakhir
- Panduan asap, cara melapor, pencegahan, dan sanksi dari dokumen resmi
- Panel "Sumber & proses" di bawah tiap jawaban
- Mengingat konteks percakapan; riwayat dan kotak darurat 112 di sidebar

**Narasi dan demo**
1. Klik contoh `Ada titik panas di Riau hari ini?`
   > Di tab Tanya, pengguna bisa mengetik pertanyaan atau mengklik contoh. Untuk titik panas, bot mengambil data terbaru dari NASA: jumlah, lokasi, waktu deteksi, sumber, dan pengingat bahwa titik panas belum tentu kebakaran.
2. Buka panel **Sumber & proses**.
   > Di sini terlihat tool dan data yang dipakai, jadi jawabannya bisa dicek.
3. Ketik `Kalau saya lihat api di sana, lapor ke mana?`
   > Bot masih ingat kita membahas Riau, jadi langsung memberi nomor BPBD Riau. Panduan seperti ini diambil dari dokumen resmi.
4. Tunjuk sidebar.
   > Di sidebar ada riwayat percakapan dan kotak darurat 112 yang selalu tampil. Selanjutnya Raditya menunjukkan fitur peta.

> Catatan: langkah 3 belum diuji dengan kalimat persis ini. Coba saat gladi.

---

## Slide 9. Fitur peta titik panas (± 1 menit 15 detik) · Raditya

**Di slide**
- Peta interaktif titik panas di seluruh Indonesia
- Filter provinsi, rentang waktu (24 jam sampai 7 hari), dan tingkat kepercayaan
- Ringkasan jumlah titik dan daftar wilayah terbanyak
- Detail tiap titik: lokasi, waktu, tingkat kepercayaan, daya api (FRP), satelit

**Narasi dan demo**
1. Buka tab **Peta titik panas**.
   > Di atas ada ringkasan jumlah titik panas, berapa yang kepercayaannya tinggi, dan waktu deteksi terakhir. Warna titik menunjukkan tingkat kepercayaan satelit.
2. Ubah **Provinsi** ke Kalimantan Tengah dan **Rentang waktu** ke 3 hari terakhir.
   > Peta berpindah ke provinsi yang dipilih, dan di kanan muncul kabupaten atau kota dengan titik panas terbanyak.
3. Arahkan kursor ke salah satu titik.
   > Tiap titik punya detail lokasi, waktu, tingkat kepercayaan, satelit, dan daya api atau FRP dalam megawatt. FRP adalah petunjuk besarnya api, bukan luas lahan yang terbakar.

---

## Slide 10. Hasil pengujian (± 45 detik) · Satrio

**Di slide**
- 16 dari 16 kasus sesuai harapan, dalam 6 kategori
- 10 dari 10 angka titik panas sama dengan unduhan langsung NASA FIRMS
- Rata-rata 1,7 detik per jawaban

**Narasi**
> Kami menguji 16 kasus dalam enam kategori, dari pertanyaan dasar sampai keterbatasan data. Hasilnya 16 kasus sesuai perilaku yang kami harapkan, dengan penilaian dari kelompok sendiri. Angka titik panas dari chatbot juga kami bandingkan dengan unduhan langsung dari NASA, dan 10 dari 10 hasilnya sama. Rata-rata waktu jawabnya 1,7 detik.

---

## Slide 11. Keterbatasan (± 30 detik) · Raditya

**Di slide**
- Bukan sistem peringatan dini resmi
- Data satelit punya jeda; api kecil atau tertutup awan bisa tidak terdeteksi
- Jawaban Gemini bisa berbeda tiap kali, dan kuota API gratis terbatas

**Narasi**
> Keterbatasannya: aplikasi ini bukan sistem peringatan dini resmi. Data satelit punya jeda, dan api kecil atau tertutup awan bisa tidak terdeteksi. Jawaban Gemini juga bisa sedikit berbeda tiap kali, dan kuota API gratisnya terbatas.

---

## Slide 12. Kesimpulan dan penutup (± 30 detik) · Raditya

**Di slide**
- Data satelit yang teknis menjadi jawaban yang mudah dipahami dan bersumber
- Angka sesuai dengan NASA, dan bot mengakui saat tidak punya data
- Lihat api? Menjauh, lalu hubungi 112

**Narasi**
> Kesimpulannya, Si Jaga Api mengubah data satelit yang teknis menjadi jawaban sehari-hari yang bersumber. Angkanya sesuai dengan data NASA, dan bot mengakui ketika tidak punya data. Terima kasih, kami persilakan jika ada pertanyaan.

---

## Persiapan tanya jawab

| Kemungkinan pertanyaan | Jawaban singkat |
|---|---|
| Kenapa memakai RAG, tidak langsung tanya Gemini? | Supaya jawaban berasal dari dokumen resmi yang bisa dicek, bukan dari ingatan model yang bisa salah atau sudah lama. |
| Apa bedanya titik panas dengan kebakaran? | Titik panas adalah area dengan suhu permukaan tinggi yang terdeteksi satelit. Bisa kebakaran, bisa juga sumber panas lain, jadi perlu dicek di lapangan. |
| Apa itu NOAA-20 dan NOAA-21? | Dua satelit cuaca milik NOAA (Amerika Serikat) yang membawa sensor VIIRS dengan ketelitian 375 m. Datanya dibagikan NASA lewat FIRMS. |
| Apa itu FRP? | Kekuatan pancaran panas satu titik, dalam megawatt. Dipakai sebagai petunjuk besarnya api, bukan luas lahan terbakar. |
| Apa arti tingkat kepercayaan? | Seberapa yakin satelit bahwa titik itu benar-benar sumber panas: rendah, sedang, atau tinggi. |
| Seberapa sering data diperbarui? | Aplikasi mengambil ulang data NASA setiap 30 menit; satelitnya sendiri melintas sekitar dua kali sehari. |
| Bagaimana kalau kuota Gemini habis? | Bot pindah ke model cadangan. Kalau kuota embedding habis, pencarian dokumen beralih ke kata kunci. |
| Apakah API key aman? | Kunci tidak ada di kode atau GitHub; disimpan di pengaturan Secrets Streamlit Cloud. |
| Apakah riwayat percakapan tersimpan permanen? | Tidak. Riwayat tersimpan di server Streamlit Cloud dan bisa hilang saat aplikasi dimulai ulang. |
| Kenapa hasil uji 16 dari 16, apakah tidak ada kesalahan? | Penilaian dilakukan kelompok terhadap perilaku yang diharapkan. Pemeriksaan otomatis berbasis kata kunci meloloskan 15; satu kasus gagal hanya karena polanya mencari "di rumah", sedangkan jawabannya menulis "tidak keluar rumah". |
| Dari mana nomor darurat di sidebar? | Siaran pers Kementerian Kehutanan untuk Posko Karhutla, dan siaran pers Komdigi untuk 112. |
