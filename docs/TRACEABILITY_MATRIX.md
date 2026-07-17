# Matriks Keterlacakan Jati Lima OS v2.7

| Fitur | Website/API | Database | Use Case | Activity | Sequence | Class/Component | Status |
|---|---|---|---|---|---|---|---|
| Login dan session | `POST /api/login`, `GET /api/me`, logout | `users`, `audit_logs` | 01, 02, 03 | 04 | 08 | `User`, Authentication & Session | Sesuai |
| Katalog dan stok | Pemesanan, Manajemen Menu | `categories`, `menus` | 01, 02, 03 | 05 | 09 | `Category`, `Menu`, Menu & Stock Module | Sesuai |
| Membuat pesanan | `POST /api/orders` | `orders`, `order_items` | 01, 02 | 05 | 09 | `Order`, `OrderItem`, Order Transaction Module | Sesuai |
| Konfirmasi QRIS | Checkbox UI dan validasi backend | `orders.payment_status`, `payments` | 02 | 05 | 09 | `Payment`, Payment Module | Sesuai |
| Pembayaran tunai | Nominal diterima dan kembalian | `payments` | 02 | 05 | 09 | `Payment` | Sesuai |
| Antrean dapur | `GET /api/kitchen-queue` | `kitchen_queue` | 01 | 06 | 11 | `KitchenQueue`, Kitchen Queue Module | Sesuai |
| Perubahan status | `PUT /api/orders/{id}/status` | `orders`, `kitchen_queue`, `payments` | 01, 03 | 06 | 11 | `Order`, `KitchenQueue`, `Payment` | Sesuai |
| Notifikasi | Notification Center dan endpoint read | `notifications`, `audit_logs` | 01, 02, 03 | 07 | 10 | `Notification`, Notification Module | Sesuai |
| Laporan | Ringkasan, filter tanggal, CSV | Query order, item, payment | 01, 03 | 06 | 11 | Dashboard & Reporting | Sesuai |
| Audit trail | Endpoint khusus Pemilik | `audit_logs` | Tidak menjadi fitur operasional aktor umum | 04, 05, 06, 07 | 08, 09, 10, 11 | `AuditLog`, Audit Trail Module | Sesuai |
| Migration | Otomatis saat startup | `schema_migrations` versi 6 | Tidak berlaku | Tidak berlaku | Tidak berlaku | Desain Database | Sesuai |

## Status pesanan

Status aktual pada website, backend, database, dan UML adalah:

`new → preparing → ready → completed`

Alur alternatif:

`new → cancelled`

Saat dibatalkan, stok dikembalikan tepat satu kali, antrean dan payment menjadi `cancelled`, notifikasi dibuat, serta audit trail dicatat.
