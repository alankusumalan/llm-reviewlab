# Mulai dari sini — Panduan Bahasa Indonesia

Semua **aplikasi, hasil ekspor, README, naskah demo, dan studi kasus memakai bahasa Inggris**. File panduan ini saja menggunakan bahasa Indonesia supaya lebih mudah mengunggah dan menjalankan proyek.

## 1. Buat repository GitHub

1. Buka GitHub, pilih **New repository**.
2. Isi nama: **`llm-reviewlab`** (atau `llm-reviewlab-ai`, keduanya boleh).
3. Visibility: **Public** jika ingin dipamerkan dan tidak berisi data rahasia.
4. Klik **Create repository**. Tidak perlu menambah README otomatis karena sudah ada dalam ZIP.
5. Ekstrak ZIP dan unggah **semua isi folder proyek** ke root repository. Folder `.github` dan `.streamlit` harus ikut diunggah. Jangan unggah satu folder pembungkus di dalam repository.
6. Setelah commit, buka tab **Actions** dan periksa workflow **LLM ReviewLab CI**.

## 2. Jalankan di komputer

Pastikan Python 3.11 atau lebih baru. Dari folder proyek:

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Jika Windows tidak mengenali `python`, coba `py -m pip ...` dan `py -m streamlit run streamlit_app.py`.

**Tidak perlu GROQ_API_KEY**. Versi ini melatih cara manusia mengevaluasi jawaban AI, belum membuat jawaban baru melalui API.

## 3. Deploy ke Streamlit Community Cloud

1. Buka https://share.streamlit.io dan masuk dengan GitHub.
2. Pilih **Create app** → **Deploy a public app from GitHub** (label bisa sedikit berubah).
3. Pilih repository baru `llm-reviewlab`.
4. Main file path: **`streamlit_app.py`**.
5. Deploy. Tidak perlu menambahkan Secrets pada versi ini.

Jika aplikasi tidak berjalan, periksa log deployment dan kirim screenshot error yang muncul. Ingat: sesi Streamlit bersifat sementara; ekspor JSONL sebelum keluar.

## 4. Urutan uji untuk portfolio

1. Buka `G001` di **Review workspace**.
2. Baca pertanyaan dan sumber; nilai Answer A dan B.
3. Pilih **B**, **unsupported_claim**, severity **major**.
4. Isi evidence note dan alasan, lalu tulis corrected answer.
5. Klik **Save human review**.
6. Buka practice-key feedback setelah review disimpan.
7. Buka **Results & exports** dan download JSONL/CSV.
8. Uji kasus `G003` yang jawabannya **Neither**, dan `A003` yang **Tie**.

## 5. Apa yang belum boleh diklaim

- Angka kecocokan dengan practice key **bukan akurasi model**.
- Contoh bersifat **fiktif** dan dibuat sebagai latihan, bukan pekerjaan klien sungguhan.
- Belum ada AI judge, eksekusi kode dalam sandbox, database permanen, atau evaluasi oleh dua penilai independen.

Target setelah versi 0.1: lengkapi anotasi untuk 15 kasus sebagai latihan, lalu tingkatkan menjadi 100 kasus dengan sumber dan metode evaluasi yang jelas.
