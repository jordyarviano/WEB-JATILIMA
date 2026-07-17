# Laporan Audit Menyeluruh Website Jati Lima v2.6

Tanggal audit: 16 Juli 2026

## 1. Ringkasan audit

Audit mencakup seluruh alur aplikasi lokal Jati Lima dari UI sampai SQLite, bukan hanya pemeriksaan screenshot. Pengujian meliputi autentikasi tiga role, dashboard, POS, order item, pembayaran, stok, antrean dapur, notifikasi, laporan, CRUD menu, audit trail, resource statis, health check, persistence, concurrency, responsivitas, console, network, dan end-to-end.

| Metrik | Hasil |
|---|---:|
| Area UI diperiksa | 10 |
| Modul teknis dan bisnis diperiksa | 12 |
| Temuan awal Critical | 0 |
| Temuan awal High | 3 |
| Temuan awal Medium | 3 |
| Temuan awal Low | 1 |
| Temuan Critical tersisa | 0 |
| Temuan High tersisa | 0 |
| Checkpoint otomatis final | 46 |
| Checkpoint lulus | 46 |
| Checkpoint gagal | 0 |

## 2. Temuan UI

| ID | Halaman | Elemen | Masalah | Penyebab | Perbaikan | Status |
|---|---|---|---|---|---|---|
| UI-26-01 | Pemesanan | Panel kanan | Input, pembayaran, dan tombol dapat terpotong atau bertumpuk pada tinggi terbatas | Container lama memakai tinggi dan sticky section yang bersaing dengan isi dinamis | Mengubah panel menjadi flex column, isi form scrollable, footer checkout terpisah, `min-width:0`, dan overflow horizontal ditutup | Selesai |
| UI-26-02 | Pemesanan | Field pelanggan | Grid tidak stabil ketika ruang panel menyempit | Kolom tidak memakai `minmax(0,1fr)` dan breakpoint belum cukup | Grid dua kolom aman pada desktop dan satu kolom pada layar sempit | Selesai |
| UI-26-03 | Pemesanan | Pembayaran tunai | Nominal diterima dan kembalian belum ditampilkan atau divalidasi | Metode pembayaran sebelumnya hanya status pilihan | Menambahkan input nominal diterima, preview kembalian, validasi, dan detail pada modal sukses | Selesai |
| UI-26-04 | Sidebar | Status database | Label “Database aktif” merupakan teks statis | UI tidak menghubungi health endpoint | Menghubungkan status ke `/api/health` dan menampilkan engine, versi, schema, dan writable | Selesai |
| UI-26-05 | Seluruh halaman | Responsivitas | Risiko overflow pada kombinasi viewport desktop, tablet, dan ponsel | Layout POS sebelumnya belum diuji pada sembilan ukuran yang diwajibkan | Audit otomatis pada 1920×1080 sampai 360×800, tanpa horizontal overflow | Selesai |
| UI-26-06 | Test automation | Live browser entrypoint | Harness lama dapat menunggu pipe Playwright setelah screenshot terakhir pada runtime tertentu | Duplikasi route/browser lifecycle lama | Entry point diarahkan ke comprehensive audit v2.6 yang stabil | Selesai |

## 3. Temuan database dan alur bisnis

| ID | Tabel atau modul | Masalah | Dampak | Perbaikan | Bukti | Status |
|---|---|---|---|---|---|---|
| DB-26-01 | `payments` | Pembayaran hanya direpresentasikan pada kolom order | Audit nominal tunai dan kembalian tidak lengkap | Menambahkan tabel payment 1:1 dengan order, status, amount received, dan change | Test QRIS dan tunai, FK check | Selesai |
| DB-26-02 | `kitchen_queue` | Antrean dapur sebelumnya diturunkan dari status order | Lifecycle antrean tidak memiliki record operasional sendiri | Menambahkan queue persisten, queue number, priority, started_at, completed_at | Test waiting→preparing→ready→completed | Selesai |
| DB-26-03 | `audit_logs` | Tindakan penting belum memiliki audit trail terstruktur | Sulit menelusuri tindakan dan kegagalan | Menambahkan user, role, action, entity, status, details, timestamp | Login, order, status, menu, notification tests | Selesai |
| DB-26-04 | Takeaway | Nilai nomor meja lama divalidasi sebelum dibersihkan | Transaksi Takeaway dapat gagal walau field seharusnya tidak digunakan | Nomor meja hanya dibaca dan divalidasi untuk Dine In | Test Takeaway dengan stale table value | Selesai |
| DB-26-05 | Transaksi order | Langkah payment, queue, dan audit belum ikut dalam satu transaksi | Risiko ketidakkonsistenan jika langkah tambahan gagal | Semua insert/update dijalankan dalam satu `BEGIN IMMEDIATE` dan rollback bersama | Test pembayaran kurang dan rollback semua tabel | Selesai |
| DB-26-06 | Data lama | Schema v4 belum memiliki tabel v2.6 | Record lama tidak memiliki payment/queue | Migration v5 dan backfill idempotent | Jumlah payment dan queue sama dengan jumlah order | Selesai |

## 4. Perubahan kode

| File | Komponen atau fungsi | Perubahan | Alasan |
|---|---|---|---|
| `app.py` | Migration dan schema | Menambahkan schema v5, `payments`, `kitchen_queue`, `audit_logs`, subtotal, service fee, indeks, dan backfill | Persistensi operasional dan integritas data |
| `app.py` | `database_health()` | Health check baca dan tulis yang di-rollback | Indikator database harus berdasarkan koneksi nyata |
| `app.py` | Create order | Validasi cash, insert payment, queue, notifications, audit log, dan rollback atomik | Menjamin transaksi lengkap |
| `app.py` | Status order | Menyelaraskan queue, payment cancellation, stok, dan audit log | Konsistensi antarmodul |
| `app.py` | API | Menambahkan `/api/kitchen-queue` dan `/api/audit-logs` | Queue persisten dan audit owner |
| `static/app.js` | `renderCart()` | Struktur ulang panel POS, field cash, summary, dan footer checkout | Menghapus overlap dan meningkatkan usability |
| `static/app.js` | Health UI | Mengambil status DB nyata | Menghapus indikator palsu |
| `static/app.js` | Queue dan receipt | Menggunakan queue endpoint serta menampilkan nominal/kembalian | Konsistensi UI dengan database |
| `static/index.html` | Database status | Menambahkan elemen status dinamis | Status aksesibel dan dapat diperbarui |
| `static/styles.css` | POS layout dan responsive | Flex layout, scroll content, footer, spacing, breakpoint | Responsif tanpa clipping |
| `tests/comprehensive_audit_v26.py` | Audit komprehensif | Database, API, concurrency, 9 viewport, E2E tiga role, restart | Bukti end-to-end dan regression |
| `tests/live_ui_integration_test.py` | Entrypoint | Menggunakan comprehensive audit terpelihara | Menghindari hang harness lama |

## 5. Pengujian final

| ID | Skenario | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|
| T-01 | Database dan migration | Schema v5, semua tabel ada | Lulus, integrity `ok`, FK 0 | Lulus |
| T-02 | Health database | Read dan write probe berhasil | Connected, writable, SQLite version tersedia | Lulus |
| T-03 | Dine In QRIS | Order, item, payment, stok, queue, notif tersimpan | Seluruh record tersimpan atomik | Lulus |
| T-04 | Takeaway tunai | Table number null, cash dan kembalian benar | Sesuai | Lulus |
| T-05 | Pembayaran tunai kurang | Ditolak dan rollback | Tidak ada perubahan data atau stok | Lulus |
| T-06 | Double submit | Tidak membuat data ganda | Idempotency mengembalikan order yang sama | Lulus |
| T-07 | Stok dan cancel paralel | Stok kembali satu kali | Satu request 200, satu 400 | Lulus |
| T-08 | Antrean dapur | Lifecycle tersimpan | waiting→preparing→ready→completed | Lulus |
| T-09 | Hak akses | Role dibatasi backend | Kitchen ditolak dari laporan/audit/menu owner | Lulus |
| T-10 | Notifikasi | Role, unread, read_at persisten | Sesuai setelah refresh | Lulus |
| T-11 | Sembilan viewport | Tidak overlap atau overflow | Seluruh viewport lulus | Lulus |
| T-12 | Browser console/network | Tidak ada error atau request gagal | 0 error, 0 failed request | Lulus |
| T-13 | E2E tiga role | Kasir→Dapur→Kasir→Pemilik | Order selesai dan laporan diperbarui | Lulus |
| T-14 | Restart aplikasi | Data tetap ada | Order, payment, queue, stok tetap tersedia | Lulus |
| T-15 | Static assets | 200 dan MIME benar | CSS, JS, favicon lulus | Lulus |
| T-16 | Login | Tiga role 200, salah 401 | Sesuai | Lulus |

## 6. Bukti pengujian

- `docs/test_runs/16_comprehensive_audit_v26.txt`
- `docs/test_runs/17_api_regression_v26.txt`
- `docs/test_runs/18_final_audit_v26.txt`
- `docs/test_runs/19_order_notification_regression_v26.txt`
- `docs/test_runs/20_static_assets_v26.txt`
- `docs/test_runs/21_login_integration_v26.txt`
- `docs/test_runs/22_api_base_url_v26.txt`
- `docs/test_runs/23_ui_smoke_v26.txt`
- `docs/test_runs/24_live_ui_integration_v26.txt`
- `docs/evidence_v26/` berisi screenshot sembilan viewport, modal sukses, dan notification center.

## 7. Risiko nonblocking

Sistem telah layak untuk penggunaan lokal dan presentasi UAS. Deployment publik masih memerlukan HTTPS, session store persisten, secret management, rate limiting, backup terjadwal, monitoring, dan UAT stakeholder nyata. Hal ini bukan temuan Critical atau High untuk lingkungan demo lokal.

## 8. Status akhir

**LAYAK DIPRESENTASIKAN**

Tidak ada temuan Critical atau High yang tersisa. Database konsisten, transaksi atomik, E2E dan regression testing lulus, serta UI profesional pada seluruh ukuran yang diuji.
