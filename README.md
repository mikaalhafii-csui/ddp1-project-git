## 👥 Anggota Kelompok
1. **[Brava Marenno Ardhani (2606806332)]** (`@bravamarenno`) — *Interface Web Streamlit (HTML & CSS), Backend OOP & Simulasi Logika (`models.py`, `app.py`)*
2. **[Mikaal Hafii Ramadhan (2606805935)]** (`@mikaalhafii-csui`) — *Penyimpanan JSON & Analitik Data (`storage.py`, `analytics.py`)*
3. **[Intan Auliyaa Sari (2606887802)]** (`@intanauliyaa`) — *Interface Web Streamlit, Deployment & Dokumentasi (`app.py`, `README.md`)*

# 🅿️ Smart Parking Monitor — Fasilkom UI

Aplikasi web berbasis Python untuk memantau ketersediaan slot parkir di lingkungan Fakultas Ilmu Komputer Universitas Indonesia (Fasilkom UI) secara *real-time*, dilengkapi dengan fitur rekomendasi pindah zona otomatis, pelacakan lokasi kendaraan, dan analitik kepadatan parkir.

Proyek ini dikembangkan untuk memenuhi tugas akhir *Authentic Assessment* mata kuliah **Dasar-Dasar Pemrograman 1 (DDP 1)**.

## 🎯 Latar Belakang Masalah
Mahasiswa dan civitas akademika Fasilkom UI sering mengalami kesulitan mengetahui ketersediaan lahan parkir (baik di area **Motor Gedung Baru**, **Motor Gedung Lama**, maupun **Mobil Fasilkom**) sebelum masuk ke area parkir. Hal ini sering menyebabkan penumpukan kendaraan di satu titik ketika lahan ternyata sudah penuh.

## ✨ Fitur Utama
1. **Simulasi Sensor Gerbang (Masuk & Keluar):** Mencatat kendaraan masuk beserta timestamp otomatis dan memindahkan data ke log riwayat saat kendaraan keluar.
2. **Peta Visual Slot Real-Time:** Menampilkan status tiap kode slot (`GB-01`, `GL-01`, `MB-01`, dst.) dengan indikator warna hijau (Kosong) dan merah (Terisi beserta plat nomor).
3. **Sistem Rekomendasi Otomatis:** Memberikan peringatan dan menyarankan zona parkir alternatif dengan kuota terbanyak ketika suatu zona hampir atau sudah penuh (sisa ≤ 2 slot).
4. **Pencarian Lokasi Kendaraan:** Memudahkan pengguna melacak posisi slot dan waktu masuk kendaraan hanya dengan mengetikkan plat nomor.
5. **Analitik Kepadatan & Penyimpanan Persisten:** Menampilkan grafik batang perbandingan slot terisi vs kosong menggunakan `Pandas` serta menyimpan seluruh state ke file `JSON`.

## 🚀 Cara Menjalankan di Komputer Lokal (macOS / Windows)
1. **Clone repository ini:**
  `git clone https://github.com/USERNAME_KETUA/fasilkom-smart-parking.git`
2. **Buat dan aktifkan Virtual Environment:**
  - macOS / Linux: `python3 -m venv venv && source venv/bin/activate`
  - Windows: `python -m venv venv` lalu `venv\Scripts\activate`
3. **Install library:** `pip install -r requirements.txt`
4. **Jalankan aplikasi:** `streamlit run app.py`

## 🌐 Tautan Demo & Video Presentasi
* **Live Website:** `[Tempelkan Link Streamlit Cloud Kalian di Sini]`
* **Video Demonstrasi (YouTube):** `[Tempelkan Link Video YouTube Kalian di Sini]`

