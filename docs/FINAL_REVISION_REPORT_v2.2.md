# Laporan Audit dan Revisi UML serta Website Jati Lima v2.2

## Ringkasan

Audit difokuskan pada 15 file UML Draw.io terpisah dan resource statis website. Revisi dilakukan tanpa menggabungkan diagram kembali menjadi satu file. Sumber kebenaran UML tetap mengikuti implementasi website Jati Lima OS, yaitu peran Pemilik, Kasir, dan Dapur atau Barista.

Status akhir: **Lulus pada pengujian struktural, visual render, HTTP, API, database, dan browser automation**.

Catatan batasan: aplikasi GUI Draw.io tidak tersedia pada lingkungan eksekusi. Editabilitas dan buka ulang diuji melalui XML native Draw.io, simulasi edit shape, teks, connector, penyimpanan, serta parsing ulang. Setiap file tetap berisi satu diagram dan dapat dibuka sebagai file Draw.io native.

## Temuan UML

| ID | File | Elemen Bermasalah | Bentuk Masalah | Perbaikan | Status |
|---|---|---|---|---|---|
| UML-01 | 01 Use Case Keseluruhan | Relasi use case | Hampir seluruh fitur dihubungkan dengan `include` melalui use case payung | Use case payung dihapus. Aktor dihubungkan langsung ke tujuan masing-masing. Hanya ekspor laporan memakai `extend` | Lulus |
| UML-02 | 02 Use Case Pelanggan | Relasi teknis | Validasi dan perhitungan total diperlakukan sebagai use case | Elemen teknis dihapus. Satu `include` dipertahankan untuk pengisian data yang wajib. Detail menu dan detail pesanan memakai `extend` | Lulus |
| UML-03 | 03 Use Case Admin | CRUD menu dan pesanan | Menambah, mengubah, menghapus, melihat detail, serta mengubah status menggunakan `include` | Relasi diubah menjadi `extend` karena tindakan terjadi secara opsional di dalam proses pengelolaan | Lulus |
| UML-04 | 06 Activity Kelola Pesanan | Decision dan error action | Shape saling menimpa beberapa piksel | Posisi action kesalahan dipindahkan dan diberi jarak | Lulus |
| UML-05 | 08–11 Sequence Diagram | Aktor dan garis judul | Aktor terlalu tinggi sehingga mendekati atau memotong garis pemisah judul | Posisi aktor diturunkan tanpa mengubah lifeline dan message | Lulus |
| UML-06 | 14 State Machine | Final node | Final node menimpa state Selesai | Final node digeser dan tetap berada dalam batas halaman | Lulus |

## Audit Relasi Use Case

| Use Case Utama | Use Case Terkait | Relasi Lama | Relasi Baru | Alasan |
|---|---|---|---|---|
| Menjalankan Transaksi POS | Membuat Pesanan, Riwayat, Laporan, Notifikasi | `include` | Use case payung dihapus, association langsung | Fitur dapat diakses terpisah dan bukan seluruhnya bagian wajib transaksi |
| Mengelola Operasional | Dashboard, Menu, Pesanan, Ekspor | `include` | Use case payung dihapus, association langsung | Nama terlalu luas dan tidak mewakili satu tujuan bisnis yang jelas |
| Memproses Pesanan | Antrean, Status, Notifikasi | `include` | Use case payung dihapus, association langsung | Membaca notifikasi tidak selalu wajib saat memproses pesanan |
| Membuat Pesanan | Mengisi Data Pemesanan | `include` | `include` dipertahankan | Pengisian data selalu diperlukan untuk menyelesaikan pesanan |
| Melihat Detail Menu | Melihat Katalog Menu | Association teknis | `extend` | Detail dibuka secara opsional setelah katalog ditampilkan |
| Melihat Detail Pesanan | Melihat Riwayat Pesanan | `include` | `extend` | Detail hanya dibuka apabila pengguna memilih salah satu pesanan |
| Menambah, Mengubah, Menghapus Menu | Mengelola Menu | `include` | `extend` | Setiap tindakan adalah opsi di dalam pengelolaan menu |
| Melihat Detail dan Mengubah Status Pesanan | Mengelola Pesanan | `include` | `extend` | Tidak selalu dilakukan pada setiap pembukaan daftar pesanan |
| Mengekspor Laporan CSV | Melihat Laporan | `include` | `extend` | Ekspor bersifat opsional setelah laporan ditampilkan |

## Hasil Audit 15 File UML

| No | Nama File | Satu Diagram | Shape Overlap | Explicit Edge Crossing | Font Minimum | Editable dan Reopen | Status |
|---:|---|---|---:|---:|---:|---|---|
| 1 | 01-Use-Case-Keseluruhan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 2 | 02-Use-Case-Pelanggan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 3 | 03-Use-Case-Admin.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 4 | 04-Activity-Login.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 5 | 05-Activity-Pemesanan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 6 | 06-Activity-Kelola-Pesanan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 7 | 07-Activity-Notifikasi.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 8 | 08-Sequence-Login.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 9 | 09-Sequence-Pemesanan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 10 | 10-Sequence-Notifikasi.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 11 | 11-Sequence-Ubah-Status-Pesanan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 12 | 12-Class-Diagram.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 13 | 13-Desain-Database.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 14 | 14-State-Machine-Pesanan.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |
| 15 | 15-Component-Diagram-Sistem.drawio | Ya | 0 | 0 | 12 pt | Ya | Lulus |

Tidak terdapat gambar tertanam, file kosong, isi duplikat, atau objek di luar batas halaman.

## Temuan Website

| ID | Resource | Path Lama | Path Benar | Status Sebelum | Status Sesudah |
|---|---|---|---|---|---|
| WEB-01 | CSS | `/styles.css` | `./styles.css` | Dapat menuju root yang salah saat dibuka dari subfolder | 200, `text/css` |
| WEB-02 | JavaScript | `/app.js` | `./app.js` dengan `defer` | 404 dan browser menerima HTML | 200, MIME JavaScript valid |
| WEB-03 | Favicon | Tidak tersedia | `./favicon.ico` | 404 | 200, `image/vnd.microsoft.icon` |
| WEB-04 | Static fallback | Aset hilang diarahkan ke `index.html` dengan 200 | Aset berekstensi menghasilkan 404 `text/plain` | CSS atau JS dapat menerima `text/html` | Tidak ada fallback HTML untuk aset |
| WEB-05 | Traversal | Path tidak valid menggunakan fallback shell | Path traversal ditolak | Perilaku tidak eksplisit | 403 |

## Pengujian Network

| Resource | HTTP Status | Content-Type | Response Sesuai | Status |
|---|---:|---|---|---|
| `/` | 200 | `text/html; charset=utf-8` | Dokumen aplikasi | Lulus |
| `/styles.css` | 200 | `text/css; charset=utf-8` | Isi CSS, bukan HTML | Lulus |
| `/app.js` | 200 | `text/javascript; charset=utf-8` | Isi JavaScript, bukan HTML | Lulus |
| `/favicon.ico` | 200 | `image/vnd.microsoft.icon` | File icon valid | Lulus |
| `/resource-tidak-ada.css` | 404 | `text/plain; charset=utf-8` | Tidak diarahkan ke index.html | Lulus |

## Regression Testing Website

- Python dan JavaScript syntax: lulus.
- API, migration, authorization, pesanan, notifikasi, laporan, dan persistensi: **16 kelompok lulus**.
- Static asset HTTP test: lulus.
- UI smoke test desktop dan ponsel: lulus tanpa console error.
- Live UI dan API integration: lulus dengan 20 screenshot.
- Browser menerima CSS dan JavaScript dengan status 200 dan MIME yang benar.
- Favicon menghasilkan status 200.
- Pemesanan, antrean dapur, perubahan status, notifikasi read, CRUD menu, laporan, dan logout diuji ulang.

## File Website yang Diubah

- `static/index.html`
- `static/favicon.ico`
- `app.py`
- `tests/audit_test.py`
- `tests/ui_smoke_test.py`
- `tests/live_ui_integration_test.py`
- `tests/static_assets_test.py`
- `README.md`
- `docs/TESTING.md`
- `VERSION`
- `CHANGELOG_v2.2.md`

## Kesimpulan

**Status: Lulus.**

Relasi Use Case tidak lagi didominasi `include`. Seluruh 15 file Draw.io tetap terpisah, editable, tidak memiliki shape overlap terdeteksi, tidak memiliki explicit connector yang melewati shape, dan tidak memiliki objek di luar halaman. Website tidak lagi mengembalikan HTML untuk request CSS atau JavaScript. Seluruh resource utama menghasilkan status dan Content-Type yang benar, serta fitur utama tetap lulus setelah regression testing.
