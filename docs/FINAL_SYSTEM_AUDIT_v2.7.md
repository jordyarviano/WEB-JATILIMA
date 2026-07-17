# Laporan Audit Ulang Menyeluruh Jati Lima OS v2.7

## Ringkasan

Audit dilakukan pada aplikasi yang benar-benar dijalankan menggunakan SQLite sementara dan server HTTP nyata. Pengujian meliputi API, database, UI browser, sembilan viewport, rollback paksa, restart aplikasi, tiga role, serta 15 file UML Draw.io.

| Metrik | Hasil |
|---|---:|
| Halaman atau area website utama | 7 |
| File UML diperiksa | 15 |
| Tabel database diperiksa | 10 |
| Kelompok test otomatis | 48 |
| Test lulus | 48 |
| Test gagal final | 0 |
| Critical tersisa | 0 |
| High tersisa | 0 |
| Medium tersisa | 0 |
| Low tersisa | 0 pada ruang lingkup demo lokal |

**Status akhir: LULUS.**

## Temuan website

| ID | Halaman/Modul | Masalah | Akar Masalah | Severity | Perbaikan | Status |
|---|---|---|---|---|---|---|
| WEB-27-01 | Checkout QRIS | QRIS langsung dicatat `paid` tanpa konfirmasi eksplisit | Sistem tidak memiliki payment gateway, tetapi backend menganggap pilihan metode sebagai bukti pembayaran | High | Menambahkan checkbox konfirmasi, field `payment_confirmed`, validasi frontend dan backend, serta test database tidak berubah saat belum dikonfirmasi | Selesai |
| WEB-27-02 | Test browser lama | Harness v2.6 dapat selesai menguji tetapi proses headless tidak selalu berhenti | Lifecycle Playwright dan server lama tidak deterministik pada runtime tertentu | Medium | Menambahkan `final_system_audit_v27.py` dan menjadikan entrypoint lama compatibility launcher | Selesai |

## Temuan database

| ID | Tabel/Store | Masalah | Dampak | Perbaikan | Bukti | Status |
|---|---|---|---|---|---|---|
| DB-27-01 | `audit_logs` | Database upgrade lama dapat memiliki tabel tanpa FK ke `users` | Schema aktual tidak selalu sama dengan desain | Migration v6 membangun ulang tabel dan mempertahankan data valid | `PRAGMA foreign_key_list`, `foreign_key_check` | Selesai |
| DB-27-02 | `orders` | Kolom subtotal dan service fee hasil ALTER belum memiliki guard nonnegatif | Nilai tidak valid dapat masuk melalui SQL langsung | Trigger insert dan update menolak nilai negatif | Test trigger dan integrity check | Selesai |
| DB-27-03 | Query operasional | Indeks status order, order item, dan kategori menu belum lengkap | Query membesar lebih lambat | Menambahkan empat indeks schema v6 | Pemeriksaan `sqlite_master` | Selesai |

## Temuan UML

| ID | File | Masalah | Notasi atau isi yang seharusnya | Perbaikan | Status |
|---|---|---|---|---|---|
| UML-27-01 | 12 Class Diagram | Belum memiliki `Payment`, `KitchenQueue`, dan `AuditLog` | Class harus mengikuti domain aktual | Menambah tiga class, atribut, method, association, dan multiplicity | Selesai |
| UML-27-02 | 13 Desain Database | Masih menyatakan tidak ada tabel payment | Harus memuat seluruh schema v6 | Menambah `payments`, `kitchen_queue`, `audit_logs`, indeks, trigger, dan migration | Selesai |
| UML-27-03 | 05, 09 Pemesanan | Belum menggambarkan payment, queue, audit log, dan konfirmasi QRIS | Alur transaction harus lengkap | Activity dan Sequence dibuat ulang dengan commit, rollback, dan guard condition | Selesai |
| UML-27-04 | 06, 11 Status Pesanan | Sinkronisasi queue dan payment belum lengkap | Status seluruh modul harus konsisten | Menambah update queue, cancel payment, restore stok, notification, dan audit | Selesai |
| UML-27-05 | 04, 07, 08, 10 | Audit login dan baca notifikasi belum tergambar | Audit trail harus konsisten dengan kode | Menambah tindakan dan message audit log | Selesai |
| UML-27-06 | 15 Component Diagram | Modul payment, queue, dan audit belum ada | Component harus mengikuti backend aktual | Menambah modul dan hubungan SQL | Selesai |

## Pengujian utama

| ID | Skenario | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| T-27-01 | Login tiga role | Token dan dashboard sesuai role | Sesuai | Lulus |
| T-27-02 | QRIS tanpa konfirmasi | Ditolak, database dan stok tidak berubah | HTTP 400, seluruh count tetap | Lulus |
| T-27-03 | Dine In QRIS terkonfirmasi | Order, item, payment, queue, notifikasi, audit, stok tersimpan | Seluruh record tersedia dalam satu transaction | Lulus |
| T-27-04 | Takeaway tunai | Meja kosong, uang dan kembalian tersimpan | Sesuai | Lulus |
| T-27-05 | Tunai kurang | Ditolak tanpa data parsial | Sesuai | Lulus |
| T-27-06 | Stok tidak cukup | Ditolak dan stok tidak berubah | Sesuai | Lulus |
| T-27-07 | Klik atau retry berulang | Satu order saja | Idempotency mengembalikan order lama | Lulus |
| T-27-08 | Forced notification failure | Seluruh transaction rollback | Order, item, payment, queue, notif, dan stok kembali seperti awal | Lulus |
| T-27-09 | Status dapur | `new → preparing → ready → completed` | Order dan queue sinkron | Lulus |
| T-27-10 | Baca notifikasi | `read_at` tersimpan dan badge turun | Sesuai, akses pengguna lain ditolak | Lulus |
| T-27-11 | Laporan | Menggunakan transaksi aktual | Jumlah dan pendapatan meningkat | Lulus |
| T-27-12 | Responsivitas | Tidak ada overlap atau horizontal overflow | Lulus pada sembilan viewport | Lulus |
| T-27-13 | Console dan Network | Tidak ada error atau request gagal | 0 console error, 0 failed request | Lulus |
| T-27-14 | Restart | Data bisnis tetap tersedia | Order, payment, queue, notif, dan stok persisten | Lulus |
| T-27-15 | UML | 15 file editable dan konsisten | Seluruh validasi struktur lulus | Lulus |

## Viewport yang diuji

- 1920 × 1080
- 1440 × 900
- 1366 × 768
- 1280 × 720
- 1024 × 768
- 768 × 1024
- 430 × 932
- 390 × 844
- 360 × 800

## Daftar file utama yang diubah

| File | Komponen | Perubahan | Alasan |
|---|---|---|---|
| `app.py` | Payment dan migration | Validasi QRIS, schema v6, FK, indeks, trigger | Integritas pembayaran dan database |
| `static/app.js` | Checkout | State dan checkbox konfirmasi QRIS | Mencegah QRIS dianggap diterima secara otomatis |
| `static/styles.css` | Checkout | Desain konfirmasi QRIS responsif | Keterbacaan dan aksesibilitas |
| `tests/final_system_audit_v27.py` | Pengujian | API, database, browser, E2E, rollback, persistence | Bukti aktual menyeluruh |
| `tests/comprehensive_audit_v26.py` | Compatibility | Mengarah ke audit v2.7 | Menghilangkan hang harness lama |
| `tests/live_ui_integration_test.py` | Compatibility | Mengarah ke audit v2.7 | Satu sumber pengujian E2E deterministik |
| 15 file `.drawio` | UML | Sinkronisasi schema dan alur v2.7 | Konsistensi website, database, dan UML |

## Catatan produksi

Aplikasi lulus untuk penggunaan lokal dan presentasi UAS. Deployment publik tetap memerlukan HTTPS, session store persisten, rate limiting login, backup otomatis, monitoring, dan UAT stakeholder nyata.
