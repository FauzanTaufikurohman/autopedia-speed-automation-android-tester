# Roadmap automation per modul

Test modul dapat dijalankan sendiri. Runner skenario dapat menjalankan beberapa
alur berurutan dalam satu sesi Appium. Alur login dan logout menyiapkan titik
awal dari kondisi aplikasi saat itu; skenario yang perlu halaman modul dimulai
dari dashboard.

| Modul | File test | Cakupan saat ini | Perintah |
| --- | --- | --- | --- |
| Koneksi | `tests/test_connection.py` | Memastikan sesi Appium dan perangkat tersedia. Tidak membuka halaman aplikasi. | `.\.venv\Scripts\python.exe -m pytest tests\test_connection.py -q -s` |
| Dashboard | `tests/test_dashboard.py` | Memastikan dashboard terbuka sebagai titik awal dan tab Home menampilkan dashboard. | `.\.venv\Scripts\python.exe -m pytest tests\test_dashboard.py -q -s` |
| Skenario 1: Login | `tests/test_login.py` | Menyiapkan halaman login dari kondisi sesi saat ini, login dengan `LOGIN_EMAIL` dan `LOGIN_PASSWORD`, lalu memastikan dashboard. | `.\.venv\Scripts\python.exe -m utils.run_scenarios 1` |
| Skenario 2: Logout | `tests/test_logout.py` | Kembali ke dashboard, membuka Profil, logout, lalu berhenti di `Sesi Berakhir`. | `.\.venv\Scripts\python.exe -m utils.run_scenarios 2` |
| Skenario 3: Book In | `pages/book_in_page.py`, `pages/book_in/`, `tests/test_inspection.py` | Membuka lead pertama, mengisi hanya field wajib yang kosong melalui helper bersama, memakai pemulihan AI opsional untuk UI yang tidak dikenali, lalu memverifikasi perubahan status. | `.\.venv\Scripts\python.exe -m utils.run_scenarios 3` |
| Profil | `tests/test_profile.py` | Dari dashboard, membuka Profil dan memastikan halaman tampil. | `.\.venv\Scripts\python.exe -m pytest tests\test_profile.py -q -s` |
| Sales | `tests/test_sales.py` | Belum diimplementasikan. File halaman Sales dan test saat ini kosong. | Belum tersedia |

## Menjalankan urutan skenario

Runner `utils/run_scenarios.py` menjalankan urutan yang diberikan menggunakan
satu sesi Appium:

```powershell
.\.venv\Scripts\python.exe -m utils.run_scenarios 1,2
.\.venv\Scripts\python.exe -m utils.run_scenarios 2,1
```

Format yang sama berlaku untuk urutan lain, misalnya `1,3,2` atau `3,2,1`.
Runner mempertahankan satu sesi Appium dan menjalankan skenario sesuai urutan
yang diberikan.

```powershell
.\.venv\Scripts\python.exe -m utils.run_scenarios 3,2
.\.venv\Scripts\python.exe -m utils.run_scenarios 1,3,2
.\.venv\Scripts\python.exe -m utils.run_scenarios 2,1,3
```

## Skenario acuan

Skenario Pengecekan untuk modul login
1. Dari Sesi Berakhir pilih masuk
2. Lalu muncul Hallo! Selamat Datang pilih Mulai Sekarang
3. Login menggunakan `LOGIN_EMAIL` dan `LOGIN_PASSWORD` dari `.env` lokal.
   Jangan menuliskan kredensial di dokumentasi atau commit.
4. Stop

Skenario Logout 
1. Jika sedang didalam modul tertentu cari icon atau btton back dan kembali ke halaman beranda terlebih dahulu
2. jika sudah dihalaman beranda maka masuk ke menu profil
3. klik button dengan icon logout lalu pilih ya,keluar
   stop

halaman inspection book in
1. pilih menu book in. 
2. dihalaman book in pilih salah satu dari data yang ada.
3. masuk kehalaman detail leads. 
4. Geser untuk mulai inspeksi
5. lakukan penyesuaian disana sampai berhasil merubah status lead
6. untuk pengisian data random saja.
7. dan data di isi hanya untuk required saja

dari ke 3 skenario tersebut saya harus bisa menjalankan skenario "1","2","3" secara terpisah.
atau "1,2","3,2", "2,1" atau "1,3,2", "2,1,3", "3,2,1"

Skenario Book In mempertahankan field yang sudah berisi. Untuk field teks wajib
yang kosong, automation memakai data uji acak; pilihan dropdown diambil dari
opsi yang tersedia di aplikasi. Jika halaman yang aktif tidak sesuai, runner
menampilkan peringatan dan mencoba kembali ke dashboard sebelum skenario berjalan.
AI recovery Book In bersifat opsional, aktifkan dengan `AI_UI_ENABLED=true`
setelah mengganti API key yang pernah terekspos. AI hanya menerima hierarki UI
yang difilter dan tidak mengisi field atau menggantikan pemeriksaan status lokal.

Jalankan satu modul dengan perintah pada tabel untuk mengisolasi hasilnya.
Gunakan `.\.venv\Scripts\python.exe -m pytest -q -s` untuk menjalankan semua
test yang sudah diimplementasikan dan menampilkan peringatan halaman saat itu juga.
