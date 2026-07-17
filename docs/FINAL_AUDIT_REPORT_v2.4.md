# Laporan Audit Keseluruhan Website Jati Lima v2.4

Tanggal audit: 16 Juli 2026

## Status Akhir

**LULUS untuk demonstrasi dan penggunaan lokal UAS.**

Tidak ada temuan Critical atau High yang tersisa setelah perbaikan dan regression testing.

## Ruang Lingkup

Audit mencakup frontend, backend HTTP API, autentikasi tiga peran, pemesanan, stok, antrean dapur, notifikasi, CRUD menu, laporan, ekspor CSV, database SQLite, resource statis, keamanan dasar, responsivitas, console browser, dan integrasi Live Server ke backend.

## Temuan dan Perbaikan

| ID | Severity | Temuan | Dampak | Perbaikan | Status |
|---|---|---|---|---|---|
| WEB-24-01 | High | Dua request pembatalan bersamaan dapat mengembalikan stok dua kali | Stok dapat melebihi nilai sebenarnya | Pembacaan status, validasi, pemulihan stok, dan update dipindahkan ke satu transaksi `BEGIN IMMEDIATE` dengan kondisi status lama | Selesai |
| WEB-24-02 | Medium | Pemeriksaan path statis menggunakan awalan string | Folder saudara dengan nama berawalan `static` berpotensi lolos pemeriksaan | Menggunakan `Path.relative_to()` untuk memastikan file benar-benar berada di dalam folder static | Selesai |
| WEB-24-03 | Medium | Data pengguna pada CSV dapat diawali formula spreadsheet | Risiko formula injection ketika CSV dibuka | Menambahkan sanitasi cell yang diawali `=`, `+`, `-`, `@`, tab, atau carriage return | Selesai |
| WEB-24-04 | Medium | JSON user pada localStorage yang rusak dapat menghentikan inisialisasi JavaScript | Website dapat berhenti pada layar kosong atau gagal login | Menambahkan pembacaan storage aman, pemulihan otomatis, dan pembersihan token tidak konsisten | Selesai |
| WEB-24-05 | Medium | CRUD menu paralel belum menggunakan transaksi terkunci | Potensi data nama menu ganda atau konflik write | Create, update, dan delete menu menggunakan `BEGIN IMMEDIATE`, rollback, busy timeout, dan WAL | Selesai |
| WEB-24-06 | Medium | Pagination laporan melebar pada viewport 320 px | Horizontal overflow pada ponsel kecil | Kontrol pagination disusun menjadi dua baris pada lebar maksimal 420 px | Selesai |
| WEB-24-07 | Low | Tombol tandai semua notifikasi bergantung pada count lama | Tombol dapat disabled ketika unread sudah tersedia | Count unread disinkronkan setelah daftar notifikasi dimuat | Selesai |
| WEB-24-08 | Low | Request API tidak memiliki batas waktu | UI dapat terlihat terus menunggu saat koneksi bermasalah | Menambahkan timeout 15 detik dan pesan kegagalan yang jelas | Selesai |
| WEB-24-09 | Low | Kredensial demo terisi otomatis pada input login | Password terlihat pada source HTML dan form awal | Menghapus nilai otomatis. Tombol akun demo tetap tersedia | Selesai |
| WEB-24-10 | Low | Header isolasi origin belum lengkap | Hardening browser belum maksimal | Menambahkan COOP dan CORP serta mempertahankan CSP, nosniff, frame deny, dan permissions policy | Selesai |

## Hasil Pengujian

| Kelompok | Hasil |
|---|---|
| Python compile seluruh proyek | Lulus |
| JavaScript syntax | Lulus |
| API dan database regression | 16 dari 16 kelompok lulus |
| Login Pemilik, Kasir, dan Dapur | 200 JSON untuk seluruh role |
| Kredensial salah | 401 JSON |
| Static assets | CSS, JS, dan favicon 200 dengan MIME benar |
| Resource tidak ditemukan | 404 tanpa fallback HTML |
| UI smoke desktop dan ponsel | Lulus tanpa console error |
| Live UI dan SQLite integration | Lulus, 20 screenshot |
| Extended final audit | 8 dari 8 kelompok lulus |
| Concurrent cancellation | Satu request 200, satu 400, stok kembali tepat sekali |
| Concurrent menu creation | Satu data dibuat, duplikat ditolak |
| CSV formula injection | Lulus |
| Static path traversal | Ditolak 403 |
| Database `integrity_check` | `ok` |
| Database `foreign_key_check` | Tidak ada pelanggaran |
| Viewport 320 px | Tidak ada horizontal overflow setelah revisi |
| Corrupted localStorage | Pulih tanpa JavaScript crash |
| Error pada application log setelah final regression | 0 |

Output lengkap tersimpan pada `docs/test_runs/11_full_audit_v24.txt`.

## Catatan Lingkungan Pengujian

Navigasi Chromium langsung menuju alamat loopback Live Server dibatasi oleh lingkungan eksekusi. Karena itu, aset dan CORS Live Server port 5501 diuji melalui HTTP langsung, resolver port diuji dengan JavaScript, dan alur browser diuji melalui bridge Playwright ke backend dan SQLite nyata. Pengujian aplikasi langsung dari backend tetap dilakukan oleh live UI integration.

## Risiko Nonblocking

Aplikasi masih merupakan prototype lokal. Untuk deployment publik tetap diperlukan HTTPS, session store persisten, manajemen secret, backup terjadwal, monitoring, rate limiting login, dan UAT pengguna nyata. Risiko tersebut tidak menghambat demonstrasi UAS pada lingkungan lokal.

## Kesimpulan

Website Jati Lima v2.4 tidak memiliki temuan Critical atau High yang tersisa pada ruang lingkup audit. Fitur utama, validasi, hak akses, database, resource statis, responsivitas, dan alur browser telah lulus regression testing.
