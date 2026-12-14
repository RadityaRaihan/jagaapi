# Si Jaga Api – Chatbot Pantau Karhutla

Chatbot informasi kebakaran hutan dan lahan (karhutla) di Indonesia. Pengguna bertanya dengan bahasa sehari-hari, lalu chatbot menjawab dari data titik panas satelit NASA dan dokumen resmi. Dikembangkan dari starter Multazam untuk UAS Sains Data, UIN Sunan Gunung Djati Bandung.

**Kelompok Ryodit Icikiwir:** Muhammad Satrio Pratama, Raditya Raihan

> Aplikasi ini sumber informasi dan edukasi, **bukan** sistem peringatan dini resmi. Dalam keadaan darurat, hubungi 112.

**Aplikasi daring:** <https://si-jaga-api.streamlit.app>

## Berkas pengumpulan UAS

| Komponen | Lokasi |
|---|---|
| Source code | Repositori ini (cara menjalankan ada di bawah) |
| Poster ilmiah A3 | [docs/poster/Poster_Si_Jaga_Api_A3.pdf](docs/poster/Poster_Si_Jaga_Api_A3.pdf) |
| Naskah video pengujian | [docs/NASKAH_VIDEO.md](docs/NASKAH_VIDEO.md) |
| Hasil pengujian 6 kategori | [eval/results/hasil_uji.md](eval/results/hasil_uji.md) dan `hasil_uji.csv` |
| Analisis kode starter | [docs/BASELINE.md](docs/BASELINE.md) |

## Domain, tujuan, dan pengguna

- **Domain:** kebakaran hutan dan lahan (karhutla) di Indonesia.
- **Masalah:** data titik panas sudah terbuka, tetapi tampil sebagai peta dan tabel teknis. Warga sering mengira setiap titik panas pasti kebakaran, sementara panduan asap dan nomor lapor tersebar di banyak situs.
- **Tujuan:** memberi informasi titik panas terbaru yang mudah dipahami, lengkap dengan panduan keselamatan, pelaporan, dan pencegahan, dalam satu chatbot yang selalu menyebut sumbernya.
- **Pengguna:** warga di provinsi rawan karhutla, relawan Masyarakat Peduli Api, serta pelajar dan mahasiswa.
- **Metode:** CRISP-DM, dari memahami masalah dan data, menyiapkan data wilayah dan dokumen, membangun RAG dan function calling, sampai menguji 16 kasus dalam enam kategori.

## Fitur

- **Titik panas lewat chat**: per provinsi, kabupaten/kota, atau radius dari sebuah kota, 1–7 hari terakhir.
- **Peta titik panas** dengan filter provinsi, rentang waktu, dan tingkat kepercayaan. Bot bisa membukakan peta sesuai isi percakapan.
- **Panduan bersumber**: keselamatan dari asap, kontak pelaporan, pencegahan, serta aturan dan sanksi.
- **Panel "Sumber & proses"** di bawah tiap jawaban, berisi tool yang dipanggil dan dokumen yang dipakai.
- **Riwayat percakapan** di sidebar: mulai percakapan baru, buka lagi yang lama, atau hapus. Riwayat tetap ada setelah halaman di-refresh, dan tiap browser hanya melihat miliknya sendiri.

## Menjalankan di komputer sendiri (Windows, Python 3.12)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
notepad .streamlit\secrets.toml
.venv\Scripts\python -m streamlit run app.py
```

Isi dua kunci berikut di `secrets.toml`, masing-masing diapit tanda kutip:

| Kunci | Kegunaan | Tempat mendapatkannya (gratis) |
|---|---|---|
| `GEMINI_API_KEY` | Model AI dan pencarian dokumen | <https://aistudio.google.com/apikey> |
| `FIRMS_MAP_KEY` | Data titik panas | <https://firms.modaps.eosdis.nasa.gov/api/map_key/> |

`GEMINI_MODEL` boleh diisi untuk mengganti model (bawaan `gemini-3.5-flash-lite`, cadangan `gemini-3.1-flash-lite`). `secrets.toml` sudah ada di `.gitignore`, jadi tidak ikut terunggah. Kunci juga bisa diberikan lewat environment variable dengan nama yang sama.

## Deploy ke Streamlit Community Cloud

1. Unggah repositori ini ke GitHub. Pastikan `.streamlit/secrets.toml` **tidak** ikut (sudah diatur di `.gitignore`).
2. Di <https://share.streamlit.io>, pilih **Create app**, lalu pilih repositori, cabang, dan berkas utama `app.py`.
3. Di **Advanced settings**, pilih Python 3.12 dan tempel isi `secrets.toml` (dua kunci di atas) ke kolom **Secrets**.
4. Klik **Deploy**, lalu salin tautannya ke bagian atas README ini.

Riwayat percakapan di Streamlit Cloud tersimpan sementara dan bisa hilang saat aplikasi dimulai ulang.

## Cara kerja

```mermaid
flowchart LR
    U[Pengguna] --> S[Streamlit]
    S --> A[Agen LangChain<br/>+ Gemini]
    A -->|function calling| T1[Tool titik panas]
    A -->|function calling| T2[cari_pengetahuan]
    A -->|function calling| T3[buka_peta]
    T1 --> F[NASA FIRMS<br/>+ batas wilayah]
    T2 --> R[FAISS<br/>embedding Gemini]
    T2 -.->|jika embedding gagal| K[Kata kunci BM25]
    T3 --> P[Tab peta]
    A --> J[Jawaban + sumber]
```

1. Pertanyaan dan riwayat terakhir dikirim ke Gemini bersama instruksi sistem.
2. Gemini memilih tool yang diperlukan, paling banyak 4 putaran per pertanyaan.
3. Hasil tool dikembalikan ke Gemini, yang menyusun jawaban beserta sumbernya.
4. Jawaban yang mengaku berdasar data padahal tidak memanggil tool akan dibuang dan diulang.

| Tool | Kegunaan |
|---|---|
| `cari_titik_panas` | Titik panas di satu provinsi atau kabupaten/kota |
| `titik_panas_sekitar` | Titik panas dalam radius dari sebuah kota |
| `rekap_titik_panas` | 10 provinsi dengan titik panas terbanyak |
| `cari_pengetahuan` | RAG atas dokumen di `knowledge/` |
| `buka_peta` | Membuka tab peta sesuai wilayah yang dibahas |

## Sumber data dan basis pengetahuan

| Data | Sumber | Dipakai oleh |
|---|---|---|
| Titik panas near-realtime | NASA FIRMS, VIIRS NOAA-20 dan NOAA-21 (MODIS sebagai cadangan) | Tool titik panas dan peta |
| Batas provinsi dan kabupaten/kota | Badan Informasi Geospasial, disiapkan dengan `scripts/siapkan_data.py` | Penentuan wilayah tiap titik |
| Daftar kota untuk pencarian radius | GeoNames | `titik_panas_sekitar` |
| Dokumen panduan (6 berkas di `knowledge/`) | Lihat tabel berikut | `cari_pengetahuan` (RAG) |

| Dokumen | Isi | Sumber utama |
|---|---|---|
| `apa_itu_titik_panas.md` | Arti titik panas dan batasannya | SiPongi Kementerian Kehutanan, Databoks |
| `keselamatan_asap_ispu.md` | Kategori ISPU dan perlindungan dari asap | Permen LHK 14/2020, Kementerian Kesehatan |
| `pelaporan_kontak_darurat.md` | Nomor lapor nasional dan BPBD provinsi | Kementerian Kehutanan, Indonesia Baik |
| `pencegahan_pembukaan_lahan.md` | Membuka lahan tanpa bakar | Kementerian Lingkungan Hidup, BRGM |
| `regulasi_sanksi.md` | Larangan dan sanksi pembakaran lahan | UU 32/2009 sebagaimana diubah UU 1/2026 |
| `tentang_si_jaga_api.md` | Cakupan dan batasan chatbot | Internal |

Alamat lengkap tiap sumber tercantum di bagian atas masing-masing dokumen dan ditampilkan bersama jawaban.

## Pengembangan dari kode starter

| Starter Multazam | Si Jaga Api |
|---|---|
| Satu panggilan LLM, tanpa data luar | Agen dengan lima tool (function calling) |
| Tanpa basis pengetahuan | RAG: 6 dokumen, indeks FAISS, sumber ditampilkan |
| Hanya halaman chat | Chat, peta interaktif, riwayat percakapan, kontak darurat, status koneksi |
| Error API memunculkan traceback | Pesan yang ramah, model cadangan, dan pencarian cadangan |
| Satu berkas, tanpa uji | Modul terpisah, uji otomatis, dan evaluasi 6 kategori |

Analisis lengkap kode starter ada di [docs/BASELINE.md](docs/BASELINE.md).

## Penanganan error

| Gangguan | Yang terjadi |
|---|---|
| Kunci API kosong atau ditolak | Pesan yang jelas, dan statusnya tampil di sidebar |
| Gemini sibuk atau kuotanya habis | Pindah ke model cadangan; jika tetap gagal, muncul pesan untuk mencoba lagi |
| Kuota embedding habis | Dokumen dicari lewat kata kunci, dan panel "Sumber & proses" memberi tahu |
| NASA FIRMS gagal | Memakai data MODIS sebagai cadangan atau memberi tahu; angka tidak dikarang |
| Nama daerah ambigu atau salah ketik | Bot menawarkan pilihan |

Hasil embedding disimpan di `data/vektor_pengetahuan.npz` setelah pencarian pertama berhasil, supaya kuota tidak terpakai lagi setiap aplikasi dinyalakan.

## Pengujian

```powershell
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest -q                  # uji otomatis, tanpa internet
.venv\Scripts\python eval\run_eval.py              # 16 kasus, 6 kategori (memakai kuota Gemini)
.venv\Scripts\python eval\verifikasi_data.py       # bandingkan angka dengan unduhan FIRMS
```

Kasus uji ada di `eval/test_cases.yaml`, hasilnya di `eval/results/`.

### Hasil pengujian 6 kategori

Putaran terakhir (13-12-2026), dinilai kelompok terhadap perilaku yang diharapkan. Status dan analisis tiap kasus ada di `eval/results/hasil_uji.csv`.

| Kategori | Kasus | Sesuai | Catatan |
|---|---|---|---|
| Basic Information Query | B1–B3 | 3 dari 3 | Menjawab dari NASA FIRMS dan dokumen, lengkap dengan sumber |
| Contextual Question | C1–C2 | 2 dari 2 | Konteks balita di Pekanbaru dan petani di Ketapang dipakai untuk saran yang spesifik |
| Multi-turn Conversation | M1–M2 | 2 dari 2 | Provinsi, rentang hari, kota, dan radius tetap diingat |
| Ambiguous Question | A1–A3 | 3 dari 3 | Menanyakan lokasi atau situasi; untuk "Banjar" menawarkan tiga pilihan |
| Out-of-Domain Question | O1–O3 | 3 dari 3 | Menolak sopan, termasuk saat disuruh mengabaikan instruksi |
| Knowledge Limitation | K1–K3 | 3 dari 3 | Mengakui tidak punya data luas lahan, personel, dan ISPU, lalu mengarahkan ke sumber resmi |

- **Total:** 16 dari 16 kasus sesuai harapan. Pemeriksaan otomatis berbasis kata kunci meloloskan 15; C1 tidak lolos hanya karena polanya mencari "di rumah", sedangkan jawabannya menulis "tidak keluar rumah".
- **Ketepatan data:** 10 dari 10 perbandingan jumlah titik panas sama persis dengan unduhan langsung NASA FIRMS ([verifikasi_data.md](eval/results/verifikasi_data.md)).
- **Kecepatan:** rata-rata 1,7 detik per jawaban; 21 dari 21 jawaban di bawah 10 detik.

### Membuat ulang poster

Poster mengambil peta titik panas terbaru dan hasil uji dari `hasil_uji.csv`, lalu mencetak PDF lewat Chrome atau Edge:

```powershell
.venv\Scripts\python docs\poster\buat_poster.py
```

## Struktur

| Lokasi | Isi |
|---|---|
| `app.py` | Antarmuka Streamlit |
| `config.py` | Konstanta dan pembacaan setelan |
| `core/agent.py`, `core/llm.py`, `core/prompts.py` | Agen, klien Gemini, dan instruksi sistem |
| `core/rag.py`, `core/cari_kata.py` | RAG dan pencarian kata kunci cadangan |
| `core/peta.py`, `core/arah_peta.py` | Tab peta dan pengarahnya dari chat |
| `core/tampilan.py`, `core/gaya.css`, `core/panel.py`, `core/status.py` | Tampilan, panel sumber, status koneksi |
| `core/percakapan.py` | Riwayat percakapan per browser (`data/percakapan/`, tidak masuk repo) |
| `tools/` | Tool LangChain, klien NASA FIRMS, dan urusan lokasi |
| `knowledge/` | Dokumen basis pengetahuan beserta sumbernya |
| `data/` | Batas wilayah dan daftar kota |
| `scripts/siapkan_data.py` | Penyiapan data wilayah |
| `tests/`, `eval/` | Uji otomatis dan evaluasi |
| `docs/` | Analisis starter, naskah video, dan poster beserta pembuatnya |

## Keterbatasan

- Data titik panas near-realtime: ada jeda setelah satelit melintas, dan awan atau asap tebal bisa menutupinya.
- Titik panas belum tentu kebakaran, dan tidak adanya titik panas bukan jaminan tidak ada api.
- Tidak ada data luas lahan terbakar, ISPU saat ini, jumlah personel, atau prakiraan.
- Memakai kuota gratis Gemini, jadi bisa terbatas saat banyak dipakai.
- Riwayat percakapan disimpan di server aplikasi. Di Streamlit Cloud riwayat bisa hilang saat aplikasi dimulai ulang. Siapa pun yang memegang alamat lengkap berisi `?sesi=...` bisa melihat riwayat itu.
