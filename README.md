# Jati Lima OS

Jati Lima OS adalah sistem informasi pemesanan dan penjualan berbasis web untuk Warkop Jati Lima Rasuna. Proyek dikembangkan secara iteratif menggunakan **Agile Scrum** dengan Product Backlog, sprint kecil, pengujian, Sprint Review, Sprint Retrospective, dan regression testing.

## Fitur

- Login berbasis peran: Pemilik, Kasir, dan Dapur atau Barista
- Dashboard penjualan dan kondisi operasional
- Point of Sale untuk dine in dan takeaway
- Pembuatan pesanan menggunakan database transaction
- Idempotency key untuk mencegah order ganda akibat double click atau retry
- Nomor pesanan unik, detail item, total dari harga server, dan pengurangan stok
- Antrean dapur persisten dengan queue number, lifecycle, dan validasi transisi status
- Notifikasi per pengguna dengan badge unread, kategori, target, dan `read_at`
- Authorization agar pengguna tidak dapat mengubah notifikasi pengguna lain
- CRUD menu, laporan, pagination, detail order, dan ekspor CSV
- Pembayaran persisten untuk QRIS dan tunai, termasuk konfirmasi QRIS eksplisit, nominal diterima, dan kembalian
- Audit trail untuk tindakan penting tanpa menyimpan password atau token
- Health check SQLite nyata, migration database otomatis, dan rotating application log
- Tampilan responsif untuk desktop, tablet, dan ponsel
- Security headers, input validation, session expiry delapan jam, dan automated regression test

## Cara menjalankan

Aplikasi utama tidak membutuhkan library Python tambahan. Gunakan Python 3.10 atau lebih baru.

### Windows

Jalankan `start.bat`, lalu buka alamat yang muncul pada terminal.

### macOS atau Linux

```bash
chmod +x start.sh
./start.sh
```

Atau:

```bash
python app.py
```

Buka `http://127.0.0.1:8000`.

### Catatan server

Untuk fungsi penuh, jalankan `app.py`, `start.bat`, atau `start.sh`. Jangan menjalankan aplikasi utama hanya melalui Live Server karena Live Server tidak menyediakan endpoint `/api`. Referensi CSS, JavaScript, dan favicon kini menggunakan path relatif, sehingga tidak lagi menghasilkan 404 atau MIME `text/html` ketika halaman statis dibuka dari folder `static`.

## Akun demo

| Peran | Email | Password |
|---|---|---|
| Pemilik | owner@jati5.local | owner123 |
| Kasir | cashier@jati5.local | kasir123 |
| Dapur | kitchen@jati5.local | dapur123 |

## Pengujian

```bash
python3 tests/audit_test.py
python3 tests/static_assets_test.py
python3 tests/login_integration_test.py
python3 tests/final_audit_test.py
python3 tests/order_notification_audit_v25.py
python3 tests/final_system_audit_v27.py
node --check static/app.js
```

Hasil v2.7 mencakup pengujian API, migration schema v6, konfirmasi QRIS eksplisit, pembayaran, antrean dapur persisten, audit trail, rollback injection, race condition, aset, sembilan viewport, UI, dan end-to-end tiga role. Bukti terbaru terdapat pada `docs/FINAL_SYSTEM_AUDIT_v2.7.md`, `docs/evidence_v27/`, dan `docs/test_runs/final_system_audit_v27.txt`.

## Database dan log

Database SQLite dibuat otomatis pada `data/warkop.db`. Migration dijalankan saat aplikasi mulai dan dicatat pada tabel `schema_migrations`. Schema v6 mempertahankan tabel `payments`, `kitchen_queue`, dan `audit_logs`, memperbaiki foreign key audit log pada database lama, menambahkan indeks query penting, serta guard komponen total nonnegatif.

Log aplikasi berada pada `logs/jati_lima.log`. Log menggunakan rotasi dan tidak mencatat password atau token.

Untuk mengembalikan data demo, hentikan server lalu hapus `data/warkop.db`. Database akan dibuat kembali ketika aplikasi dijalankan.

## Dokumentasi Agile

- `docs/AGILE_SCRUM.md`
- `docs/PRODUCT_BACKLOG.md`
- `docs/SPRINT_REPORT.md`
- `docs/MIGRATIONS.md`
- `docs/API.md`
- `docs/TESTING.md`
- `docs/FINAL_REVISION_REPORT_v2.2.md`
- `docs/FINAL_AUDIT_REPORT_v2.4.md`
- `docs/FINAL_SYSTEM_AUDIT_v2.7.md`
- `docs/FUNCTIONAL_REQUIREMENTS.md`
- `docs/USE_CASE_SCENARIOS.md`
- `docs/TRACEABILITY_MATRIX.md`
- `docs/BLACK_BOX_UAT.md`
- `docs/IMPLEMENTATION_EVIDENCE.md`

## Struktur

```text
Jati_Lima_OS_Final_Audited_v2.7/
|-- app.py
|-- static/
|   |-- index.html
|   |-- styles.css
|   |-- app.js
|   `-- favicon.ico
|-- data/
|-- logs/
|-- docs/
|   |-- FINAL_SYSTEM_AUDIT_v2.7.md
|   |-- FINAL_AUDIT_REPORT_v2.1.md
|   |-- FUNCTIONAL_REQUIREMENTS.md
|   |-- USE_CASE_SCENARIOS.md
|   |-- TRACEABILITY_MATRIX.md
|   |-- BLACK_BOX_UAT.md
|   |-- IMPLEMENTATION_EVIDENCE.md
|   |-- TESTING.md
|   |-- evidence_live/
|   `-- test_runs/
|-- tests/
|   |-- audit_test.py
|   |-- ui_smoke_test.py
|   |-- live_ui_integration_test.py
|   `-- static_assets_test.py
|-- start.bat
`-- start.sh
```

## Batasan

Sistem masih merupakan prototype lokal. Sebelum produksi diperlukan UAT pengguna nyata, session store persisten, HTTPS, CSRF protection, backup otomatis, monitoring, dan konfigurasi deployment yang aman.


## Menjalankan frontend melalui Live Server

Backend tetap harus dijalankan menggunakan `start.bat`, `start.sh`, atau `python app.py` pada port bawaan `8000`. Frontend yang dibuka dari `http://127.0.0.1:5500` secara otomatis mengirim request API ke `http://127.0.0.1:8000`. Untuk port backend lain, tetapkan `window.JATI_API_BASE_URL` sebelum `app.js` dimuat atau jalankan aplikasi langsung dari alamat backend.
