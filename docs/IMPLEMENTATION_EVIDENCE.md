# Bukti Implementasi Fitur Utama

Seluruh bukti pada folder `docs/evidence_live` dihasilkan melalui Chromium yang menjalankan frontend asli dan meneruskan request ke HTTP server asli serta database SQLite sementara. Pengujian tidak menggunakan fixture data untuk alur live ini.

| Bukti | Fitur | Aktor | Endpoint Utama | Tabel | Hasil |
|---|---|---|---|---|---|
| `01_login_live.png` | Login | Semua peran | `POST /api/login` | `users` | Form dapat digunakan |
| `02_dashboard_kasir_live.png` | Dashboard Kasir | Kasir | `GET /api/dashboard` | `orders`, `order_items` | KPI dan transaksi tampil |
| `03_form_pemesanan_live.png` | Form pemesanan | Kasir | `GET /api/menus` | `menus`, `categories` | Menu, meja, dan keranjang tampil |
| `04_pemesanan_berhasil_live.png` | Pesanan berhasil | Kasir | `POST /api/orders` | `orders`, `order_items`, `notifications` | Nomor dan total tampil |
| `05_riwayat_pesanan_live.png` | Riwayat pesanan | Kasir | `GET /api/reports` | `orders` | Order baru tampil |
| `06_detail_pesanan_live.png` | Detail pesanan | Kasir | `GET /api/orders/{id}` | `orders`, `order_items` | Item dan total tampil |
| `07_antrean_dapur_live.png` | Antrean Dapur | Dapur | `GET /api/orders` | `orders`, `order_items` | Order baru tampil |
| `08_status_diproses_live.png` | Perubahan status | Dapur | `PUT /api/orders/{id}/status` | `orders`, `notifications` | Status berpindah |
| `09_notifikasi_unread_live.png` | Notifikasi unread | Dapur | `GET /api/notifications` | `notifications` | Badge dan item unread tampil |
| `10_notifikasi_read_live.png` | Notifikasi read | Dapur | `PUT /api/notifications/{id}/read` | `notifications.read_at` | Status read tampil |
| `11_dashboard_pemilik_live.png` | Dashboard Pemilik | Pemilik | `GET /api/dashboard` | `orders` | Dashboard tampil |
| `12_status_pesanan_pemilik_live.png` | Perubahan status oleh Pemilik | Pemilik | `PUT /api/orders/{id}/status` | `orders` | Status menjadi siap |
| `13_kelola_menu_live.png` | Daftar menu admin | Pemilik | `GET /api/menus` | `menus` | Kartu menu tampil |
| `14_form_tambah_menu_live.png` | Form tambah menu | Pemilik | `POST /api/menus` | `menus` | Form dan validasi tersedia |
| `15_laporan_pesanan_live.png` | Laporan transaksi | Pemilik | `GET /api/reports` | `orders` | Tabel dan ringkasan tampil |
| `16_detail_pesanan_pemilik_live.png` | Detail pesanan Pemilik | Pemilik | `GET /api/orders/{id}` | `orders`, `order_items` | Detail tampil |
| `17_dashboard_tablet_live.png` | Responsif tablet | Kasir | API dashboard | Beberapa tabel | Tidak keluar layar |
| `18_pemesanan_tablet_live.png` | Pemesanan tablet | Kasir | API menu | `menus` | Form dapat digunakan |
| `17_dashboard_mobile_live.png` | Responsif ponsel | Kasir | API dashboard | Beberapa tabel | Layout menyesuaikan |
| `18_pemesanan_mobile_live.png` | Pemesanan ponsel | Kasir | API menu | `menus` | Komponen dapat digunakan |

## Potongan kode penting

| Fitur | Lokasi |
|---|---|
| Transaction dan idempotensi | `app.py`, handler `POST /api/orders` |
| Nomor pesanan unik | `app.py`, fungsi `make_order_number` |
| Authorization role | `app.py`, fungsi `require_roles` |
| Session expiry | `app.py`, fungsi `current_user` |
| Notification ownership | `app.py`, handler `PUT /api/notifications/{id}/read` |
| Loading dan double click guard | `static/app.js`, submit order dan fungsi `setLoading` |
| Badge unread | `static/app.js`, `updateNotificationBadge` |
| Output escaping | `static/app.js`, fungsi `escapeHTML` |
