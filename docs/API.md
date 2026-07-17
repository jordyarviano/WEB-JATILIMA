# Ringkasan API Jati Lima OS

Semua endpoint selain login dan health membutuhkan header:

```text
Authorization: Bearer <token>
```

Request JSON menggunakan `Content-Type: application/json`.

## Autentikasi

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| POST | `/api/login` | Publik | Membuat sesi login |
| POST | `/api/logout` | Login | Menghapus sesi aktif |
| GET | `/api/me` | Login | Mengambil profil pengguna aktif |
| GET | `/api/health` | Publik | Memeriksa layanan dan database |

## Dashboard dan katalog

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| GET | `/api/dashboard` | Pemilik, Kasir | KPI dan ringkasan operasional |
| GET | `/api/categories` | Semua peran | Daftar kategori |
| GET | `/api/menus` | Semua peran | Daftar menu |
| POST | `/api/menus` | Pemilik | Menambah menu |
| PUT | `/api/menus/{id}` | Pemilik | Mengubah menu |
| DELETE | `/api/menus/{id}` | Pemilik | Menghapus atau menonaktifkan menu |

## Pesanan

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| GET | `/api/orders` | Semua peran | Daftar pesanan, dapat difilter dengan `status` |
| GET | `/api/orders/{id}` | Semua peran | Detail pesanan dan item |
| POST | `/api/orders` | Pemilik, Kasir | Membuat pesanan secara transaksional |
| PUT | `/api/orders/{id}/status` | Berdasarkan peran | Mengubah status sesuai state transition |

Contoh payload pembuatan pesanan:

```json
{
  "customer_name": "Naya",
  "order_type": "dine_in",
  "table_number": "05",
  "payment_method": "qris",
  "payment_confirmed": true,
  "notes": "Tanpa sedotan",
  "client_request_id": "a7cfb199-62a6-4b9b-9ed3-25fc97539db3",
  "items": [
    {"menu_id": 1, "qty": 2, "notes": "Hangat"}
  ]
}
```

`client_request_id` digunakan sebagai idempotency key. Request ulang dari pengguna yang sama dengan nilai yang sama mengembalikan order yang sudah tersimpan dan tidak mengurangi stok kembali.

## Notifikasi

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| GET | `/api/notifications?unread=1&limit=100` | Login | Daftar notifikasi milik pengguna aktif |
| GET | `/api/notifications/count` | Login | Jumlah notifikasi unread |
| PUT | `/api/notifications/{id}/read` | Pemilik notifikasi | Menyimpan `read_at` secara idempotent |
| PUT | `/api/notifications/read-all` | Login | Menandai seluruh notifikasi milik pengguna sebagai read |

Pengguna yang mencoba mengubah notifikasi pengguna lain menerima respons 404 agar kepemilikan data tidak terungkap.

## Laporan

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| GET | `/api/reports?start=YYYY-MM-DD&end=YYYY-MM-DD` | Pemilik, Kasir | Ringkasan dan data transaksi |
| GET | `/api/reports.csv?start=YYYY-MM-DD&end=YYYY-MM-DD` | Pemilik, Kasir | Ekspor CSV |

## Masa berlaku sesi

Login berhasil mengembalikan `expires_at` dan `expires_in_seconds`. Nilai default adalah delapan jam dan dapat diubah melalui environment variable `JATI_SESSION_TTL_HOURS`. Token yang kedaluwarsa dihapus saat digunakan dan menghasilkan HTTP 401.

## Validasi filter status order

`GET /api/orders?status=...` hanya menerima `new`, `preparing`, `ready`, `completed`, dan `cancelled`. Nilai lain menghasilkan HTTP 400.

## Endpoint v2.7

### GET `/api/health`

Mengembalikan status database nyata: connected, engine, versi SQLite, schema version, writable, dan nama file database. Write probe dilakukan dalam transaction yang di-rollback.

### GET `/api/kitchen-queue`

Mengembalikan antrean dapur persisten dengan order, item, queue number, priority, dan status lifecycle. Memerlukan autentikasi.

### GET `/api/audit-logs?limit=100`

Mengembalikan audit trail terbaru. Hanya dapat diakses Pemilik.

### POST `/api/orders`

Selain menyimpan order dan item, endpoint sekarang menyimpan payment, kitchen queue, notifikasi role, audit log, serta memperbarui stok dalam satu transaction. Untuk pembayaran tunai, payload menerima `cash_received` dan menolak nilai di bawah total. Untuk QRIS tanpa payment gateway, `payment_confirmed` wajib bernilai `true` setelah kasir memverifikasi pembayaran pada aplikasi pembayaran. Request QRIS tanpa konfirmasi ditolak sebelum transaction dimulai.
