## Nama Anggota Kelompok
1. **Brava Marenno Ardhani (2606806332)** (`@bravamarenno`) — *Interface Web Streamlit (HTML & CSS), Backend OOP & Simulasi Logika (`models.py`, `app.py`)*
2. **Mikaal Hafii Ramadhan (2606805935)** (`@mikaalhafii-csui`) — *Penyimpanan Supabase & Analitik Data (`storage.py`, `analytics.py`)*
3. **Intan Auliyaa Sari (2606887802)** (`@intanauliyaa`) — *Interface Web Streamlit, Deployment & Dokumentasi (`app.py`, `README.md`)*

# EZPARK - Smart Parking Monitor

EZPARK adalah aplikasi web berbasis Python untuk memantau ketersediaan slot parkir di lingkungan Fakultas Ilmu Komputer Universitas Indonesia (Fasilkom UI) secara *real-time*, dilengkapi dengan fitur rekomendasi pindah zona otomatis, pelacakan lokasi kendaraan, dan analitik kepadatan parkir.

Proyek ini dikembangkan untuk memenuhi tugas akhir *Authentic Assessment* mata kuliah **Dasar-Dasar Pemrograman 1 (DDP 1)**.

## Latar Belakang Masalah
Mahasiswa dan civitas akademika Fasilkom UI sering mengalami kesulitan mengetahui ketersediaan lahan parkir (baik di area **Motor Gedung Baru**, **Motor Gedung Lama**, maupun **Mobil Fasilkom**) sebelum masuk ke area parkir. Hal ini sering menyebabkan penumpukan kendaraan di satu titik ketika lahan ternyata sudah penuh.

## Fitur Utama
1. **Simulasi Sensor Gerbang (Masuk & Keluar):** Mencatat kendaraan masuk beserta timestamp otomatis dan memindahkan data ke log riwayat saat kendaraan keluar.
2. **Peta Visual Slot Real-Time:** Menampilkan status tiap kode slot (`GB-01`, `GL-01`, `MB-01`, dst.); plat nomor disamarkan untuk pengunjung dan ditampilkan lengkap hanya bagi Admin.
3. **Sistem Rekomendasi Otomatis:** Menyarankan zona parkir dengan slot tersedia terbanyak.
4. **Pencarian Lokasi Kendaraan:** Admin Satpam dapat melacak posisi slot dan waktu masuk kendaraan berdasarkan plat nomor.
5. **Analitik Kepadatan & Penyimpanan Persisten:** Menampilkan grafik kepadatan menggunakan `Pandas` serta menyimpan state bersama ke Supabase PostgreSQL.
6. **Pantauan Durasi & Tarif:** Selain menampilkan status slot kosong atau terisi, sistem otomatis menghitung durasi parkir sejak kendaraan masuk beserta estimasi tarifnya (mulai Rp3.000). Fitur ini membantu pengendara memantau biaya parkir mereka sekaligus memudahkan petugas untuk mendeteksi kendaraan yang parkir terlalu lama (overstay di atas 12 jam).

   <img width="1304" height="646" alt="PHOTO-2026-12-09-21-12-10" src="https://github.com/user-attachments/assets/c6fe8bc2-ea97-4e28-831e-162c05b8dcf9" />

 <img width="1304" height="646" alt="PHOTO-2026-12-09-21-14-51" src="https://github.com/user-attachments/assets/c546265d-b968-424d-acaa-631bbaee7283" />

   <img width="1304" height="646" alt="PHOTO-2026-12-09-21-15-05" src="https://github.com/user-attachments/assets/0255c5cc-be37-4b86-890f-58b5203c22d1" />

   
## Mode Publik dan Admin Satpam

Pengunjung langsung masuk ke mode publik tanpa login. Pengunjung dapat melihat
status slot dengan nomor plat tersamar, biaya berjalan, dan mengirim laporan
kendala. Admin Satpam login melalui sidebar untuk check-in/check-out, mengatur
status `Blocked / Maintenance` atau `Reserved / VIP`, memindahkan kendaraan
dengan drag-and-drop tanpa mengubah waktu masuk, dan menindaklanjuti laporan.
Kendaraan yang melewati 12 jam diberi peringatan overstay.

### Menyiapkan Supabase

Data bersama disimpan di Supabase agar semua sesi membaca state yang sama.
Setiap perubahan parkir menggunakan versi state agar dua tindakan bersamaan
tidak saling menimpa.

1. Buat project Supabase, lalu buka **SQL Editor** dan jalankan seluruh isi
   `supabase/schema.sql`.
2. Salin URL project dan `service_role` key dari Supabase. Simpan keduanya
   hanya di Streamlit Secrets; jangan masukkan key ke source code atau commit.
3. Tambahkan Secrets berikut pada **Streamlit Community Cloud → App settings →
   Secrets** (contoh lokal tersedia di `.streamlit/secrets.toml.example`):

   ```toml
   [supabase]
   url = "https://YOUR_PROJECT_ID.supabase.co"
   service_role_key = "YOUR_SUPABASE_SERVICE_ROLE_KEY"

   [admin]
   username = "satpam"
   password = "GUNAKAN_PASSWORD_UNIK_YANG_PANJANG"
   ```

4. Untuk menjalankan lokal, salin contoh tersebut menjadi
   `.streamlit/secrets.toml`, isi nilai sebenarnya, lalu jalankan
   `streamlit run app.py`. File Secrets lokal diabaikan oleh Git.
5. Commit `requirements.txt`, folder `supabase/`, dan perubahan aplikasi, lalu
   redeploy. Pada inisialisasi pertama, aplikasi mengimpor `parking_data.json`
   lokal jika tersedia; jika tidak, aplikasi membuat area parkir kosong
   dengan kapasitas bawaan.

Browser memperbarui tampilan otomatis setiap 5 detik. Aksi admin dan laporan
disimpan langsung ke Supabase. Nomor plat lengkap hanya digunakan server dan
tampilan Admin; mode publik hanya menampilkan plat tersamar. API key
`service_role` harus tetap menjadi secret server dan tidak boleh dibagikan
melalui browser atau repository.

## Tautan Demo & Video Presentasi
* **Live Website:** `our-ddp1-final-project.streamlit.app`
* **Video Demonstrasi (YouTube):** `(https://youtube.com/watch?v=UuieXDJBvr8&si=S6yJIEHIdnyzfyk1)`

