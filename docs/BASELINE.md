# Baseline: Kode Starter Multazam

Dokumen ini mencatat kondisi kode starter **sebelum** dikembangkan menjadi Si Jaga Api.

- **Berkas acuan:** `00def4a0-af1f-4208-9967-5b4ecc7e94c1.py` (79 baris), contoh chatbot layanan haji "Multazam" dari mata kuliah Sains Data.
- **Versi latihan kelompok:** `app.py` (83 baris). Isinya sama, tetapi sudah menampilkan pesan jika `.env` atau `GEMINI_API_KEY` tidak ada.

## 1. Arsitektur awal

```mermaid
flowchart LR
    U[Pengguna] -->|st.chat_input| S[Streamlit]
    S -->|HumanMessage| H[(st.session_state<br/>chat_history)]
    H -->|seluruh riwayat| G[Gemini<br/>llm.invoke]
    G -->|AIMessage| H
    G -->|st.chat_message| U
```

Alur setiap pertanyaan:

1. Kunci API dibaca dari `.env`, lalu klien Gemini dibuat.
2. Jika belum ada riwayat, `SystemMessage` disimpan sebagai pesan pertama.
3. Riwayat ditampilkan ulang, kecuali `SystemMessage`.
4. Pertanyaan disimpan sebagai `HumanMessage`.
5. Seluruh riwayat dikirim ke Gemini dengan `invoke()`.
6. Jawaban disimpan sebagai `AIMessage` dan ditampilkan.

## 2. Komponen

| Komponen | Pemakaian di starter | Rencana di Si Jaga Api |
|---|---|---|
| Streamlit | Satu halaman chat | Dipertahankan, ditambah tab peta dan sidebar |
| Gemini (`ChatGoogleGenerativeAI`) | `models/gemini-3.5-flash-lite`, ditulis langsung di kode | Dipertahankan, nama model dipindah ke `config.py` |
| `SystemMessage` | Persona layanan haji, bahasa Inggris | Diganti persona dan aturan Si Jaga Api |
| `HumanMessage` / `AIMessage` | Format riwayat | Dipertahankan, ditambah `ToolMessage` |
| `st.session_state` | `chat_history` | Dipertahankan |
| `st.chat_input` / `st.chat_message` | Input dan gelembung chat | Dipertahankan, ditambah panel "Sumber & proses" |
| `llm.invoke` | Satu panggilan per pertanyaan | Menjadi loop agen dengan `bind_tools` |

## 3. Keterbatasan

| No. | Keterbatasan | Dampak bagi pengguna karhutla | Fase perbaikan |
|---|---|---|---|
| 1 | Tanpa data nyata atau tool | Tidak bisa menjawab "ada titik api di Riau hari ini?", atau malah mengarang angka | 2 |
| 2 | Tanpa retrieval (RAG) | Jawaban kontak dan regulasi tidak bersumber dan tidak bisa diperiksa | 3 |
| 3 | Prompt tidak mengatur pertanyaan ambigu, luar domain, atau data yang tidak tersedia | Tiga dari enam kategori uji tidak punya aturan | 4 |
| 4 | Tanpa peta | Lokasi titik panas tidak terlihat | 5 |
| 5 | Kesalahan API tidak ditangani | Kuota habis atau koneksi putus memunculkan traceback | 4–5 |
| 6 | Riwayat selalu dikirim utuh | Token dan waktu respons terus bertambah | 4 |
| 7 | Tidak ada tombol hapus percakapan atau indikator proses | Aplikasi tampak macet saat menunggu | 5 |
| 8 | Kunci API hanya dari `.env`; starter asli gagal jika berkas itu tidak ada | Tidak langsung siap untuk Streamlit Community Cloud | 1, 8 |
| 9 | Satu berkas tanpa fungsi, versi library tidak dikunci | Sulit diuji dan dirawat | 1, 7 |

## 4. Hasil uji baseline

Diuji 11 Desember 2026 dengan `streamlit.testing` (Python 3.12, streamlit 1.68.0, langchain-google-genai 4.6.0). Jawaban LLM **ditiru**, jadi uji ini menilai alur aplikasi, bukan mutu jawaban Gemini.

| Skenario | Starter asli | Versi latihan kelompok |
|---|---|---|
| Tanpa `.env` | Gagal: `FileNotFoundError` | Pesan error yang jelas |
| Percakapan 3 putaran | Berjalan, riwayat terjaga | Berjalan, riwayat terjaga |
| Pesan terkirim pada putaran 1, 2, 3 | 2, 4, 6 | 2, 4, 6 |
| Kesalahan kuota API (simulasi 429) | Traceback | Traceback |
| Riwayat setelah kesalahan | Pertanyaan tertinggal tanpa jawaban | Pertanyaan tertinggal tanpa jawaban |
