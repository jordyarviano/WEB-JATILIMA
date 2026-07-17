# Database Migration

Migration dijalankan otomatis oleh `apply_migrations()` ketika aplikasi dimulai. Riwayat dicatat pada tabel `schema_migrations`.

| Versi | Nama | Perubahan |
|---|---|---|
| 1 | `baseline_schema` | Menandai skema dasar aplikasi. |
| 2 | `order_idempotency_key` | Menambahkan `orders.client_request_id` dan unique index `(created_by, client_request_id)`. |
| 3 | `user_notifications_read_at` | Menambahkan tabel `notifications`, `read_at`, foreign key, dan index unread per pengguna. |
| 4 | `notification_categories` | Menambahkan tipe kategori notifikasi. |
| 5 | `payments_kitchen_queue_audit_logs` | Menambahkan payment, kitchen queue, audit log, subtotal, service fee, dan backfill order lama. |
| 6 | `audit_log_fk_indexes_and_order_component_guards` | Memperbaiki foreign key audit log database lama, menambah indeks query, dan trigger subtotal/service fee nonnegatif. |

Migration bersifat idempotent. Aplikasi memeriksa kolom lama melalui `PRAGMA table_info` sebelum menjalankan `ALTER TABLE`, sehingga database yang sudah memiliki data tidak perlu dihapus.

## Migration v5, 16 Juli 2026

Migration v5 menambahkan persistensi operasional yang sebelumnya belum dipisahkan dari order:

- Kolom `orders.subtotal` dan `orders.service_fee`.
- Tabel `payments` dengan relasi unik satu payment untuk satu order.
- Tabel `kitchen_queue` dengan queue number, status, priority, dan timestamp lifecycle.
- Tabel `audit_logs` untuk tindakan penting pengguna dan sistem.
- Indeks query payment, kitchen queue, dan audit log.
- Backfill idempotent untuk order lama sehingga setiap order lama memiliki payment dan kitchen queue.

Migration dijalankan otomatis dan aman dipanggil ulang.

## Migration v6, 16 Juli 2026

Migration v6 menutup perbedaan antara database baru dan database hasil upgrade lama:

- Membangun ulang `audit_logs` bila foreign key ke `users` belum tersedia.
- Mempertahankan log lama dan mengubah `user_id` yatim menjadi `NULL`.
- Menambahkan indeks `orders(status, created_at)`, `order_items(order_id)`, `order_items(menu_id)`, dan `menus(category_id, is_available)`.
- Menambahkan trigger yang menolak `subtotal` atau `service_fee` negatif.
- Menaikkan schema version menjadi 6.

Migration tetap idempotent dan telah diuji pada database lama serta database baru.
