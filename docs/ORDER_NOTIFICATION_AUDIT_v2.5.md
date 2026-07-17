# Laporan Audit Pemesanan Kasir dan Notifikasi Jati Lima v2.5

Tanggal audit: 16 Juli 2026  
Status akhir: **Lulus**

## Temuan

| ID | Modul | Masalah | Penyebab | Severity |
|---|---|---|---|---|
| T-01 | Checkout Kasir | Tombol hanya disabled ketika keranjang kosong | State tombol belum mempertimbangkan meja, pembayaran, stok, sesi, dan proses submit | Medium |
| T-02 | Checkout Kasir | Metode pembayaran langsung terpilih | Nilai awal `payment` menggunakan QRIS sehingga transaksi dapat dibuat tanpa pilihan eksplisit kasir | Medium |
| T-03 | Checkout Kasir | Logika validasi dan submit belum terpisah | Proses masih terkonsentrasi pada handler lama | Medium |
| T-04 | Hasil transaksi | Informasi sukses dan tindakan lanjutan belum lengkap | Modal lama berfungsi sebagai struk sederhana | Medium |
| T-05 | Notifikasi | Kasir tidak menerima notifikasi order berhasil | Backend hanya mengirim notifikasi order baru kepada role dapur | High |
| T-06 | Notifikasi | Notifikasi belum memiliki kategori | Tabel hanya menyimpan judul dan pesan tanpa field `type` | Medium |
| T-07 | Notifikasi | Notification center belum dikelompokkan dan ikon sama | Renderer lama menggunakan satu ikon bell untuk seluruh notifikasi | Medium |
| T-08 | Notifikasi | Tombol mark all mempertahankan loading setelah sukses | State tombol belum dipulihkan pada blok `finally` | Low |
| T-09 | Responsivitas | Area checkout berpotensi sulit dijangkau pada layar laptop | Panel item dan summary belum memakai pembagian flex yang tegas | Medium |
| T-10 | Kode | Fungsi submit lama masih tersisa setelah refactor | Dead code belum dihapus | Low |

## Perubahan

| File | Fungsi atau Komponen | Perubahan |
|---|---|---|
| `static/app.js` | `validateOrder()` | Validasi keranjang, meja, metode pembayaran, stok, harga, ID produk, total, dan sesi |
| `static/app.js` | `buildOrderPayload()` | Menyusun payload order secara terpusat |
| `static/app.js` | `handleCreateOrder()` | Loading state, idempotency key, API request, refresh stok, antrean, badge, reset form, toast, dan modal sukses |
| `static/app.js` | `renderCart()` | Form checkout, tombol `createOrderButton`, inline validation, dan total dinamis |
| `static/app.js` | Notification Center | Kelompok waktu, kategori, ikon, relative time, mark read, mark all, detail tujuan, dan empty state |
| `static/app.js` | Toast | Empat variant, progress bar, durasi, close action, `role`, dan `aria-live` |
| `static/styles.css` | Checkout | Panel flex, item scroll, checkout sticky, spinner, dan layout laptop/mobile |
| `static/styles.css` | Notifikasi | Header profesional, grouping, unread/read style, tone kategori, dan mobile layout |
| `static/index.html` | Status database | Mengganti istilah menjadi `SQLite database lokal` agar tidak rancu dengan browser localStorage |
| `app.py` | Migration v4 | Menambahkan kolom `notifications.type` tanpa menghapus data lama |
| `app.py` | Pembuatan order | Notifikasi kasir, dapur, serta pemilik ketika stok melewati ambang rendah dalam transaction yang sama |
| `app.py` | Perubahan status | Notifikasi kategori sesuai status kepada pembuat order dan penerima terkait |
| `tests/order_notification_audit_v25.py` | Acceptance test | Pengujian API, SQLite, role, UI, console, network, desktop, dan mobile |

## Pengujian Pesanan

| Skenario | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|
| Dine In valid | Order, detail, nomor meja, total, dan status `new` tersimpan | Seluruh data tersimpan dan nomor `JL-YYMMDD-NNN` terbentuk | Lulus |
| Takeaway valid | Order dapat dibuat tanpa nomor meja | Status 201 dan `table_number` kosong | Lulus |
| Keranjang kosong | Tombol disabled dan pesan spesifik | Tombol disabled dengan petunjuk `Pilih minimal satu produk` | Lulus |
| Dine In tanpa meja | Transaksi tidak dapat dilanjutkan | Tombol disabled dan backend mengembalikan 400 bila dipaksa | Lulus |
| Metode pembayaran belum dipilih | Tombol disabled | Tombol tetap disabled sampai QRIS atau Tunai dipilih | Lulus |
| Stok tidak cukup | Order ditolak tanpa data parsial | Status 400, jumlah order tetap, database konsisten | Lulus |
| Klik ganda | Hanya satu order tersimpan | Satu order, satu pengurangan stok, dan notifikasi tidak duplikat | Lulus |
| Order berhasil | Masuk antrean dapur dan stok berkurang | Order tersedia pada query antrean dan stok berkurang tepat sesuai qty | Lulus |
| Hasil transaksi | Modal menampilkan nomor, jenis, meja, pembayaran, total, dan status | Seluruh informasi dan empat tindakan tersedia | Lulus |
| Refresh data | Order dan detail tetap tersedia | Data tersimpan pada SQLite dan dapat dibaca kembali | Lulus |

## Pengujian Notifikasi

| Skenario | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|
| Order dibuat kasir | Kasir menerima konfirmasi transaksi | Notifikasi `order_created` dibuat untuk pembuat order | Lulus |
| Order masuk dapur | Dapur menerima antrean baru | Notifikasi `order_new` dibuat untuk role dapur | Lulus |
| Stok melewati batas rendah | Pemilik menerima peringatan | Notifikasi `stock_low` dibuat saat stok berubah dari lebih dari 5 menjadi maksimal 5 | Lulus |
| Status menjadi diproses dan siap | Kasir menerima status terbaru | Notifikasi `order_processing` dan `order_ready` tersimpan | Lulus |
| Klik notifikasi | Status menjadi read dan tujuan terbuka | `read_at` tersimpan, badge berkurang, detail order terbuka | Lulus |
| Tandai semua dibaca | Seluruh unread berubah read | Badge menjadi nol dan tombol kembali dari loading state | Lulus |
| Refresh | Status read tetap tersimpan | Data tetap read setelah query ulang | Lulus |
| Role isolation | Pengguna hanya melihat notifikasi miliknya | Query selalu menggunakan `user_id` dari session | Lulus |
| Empty state | Tampilan informatif | Empty state tersedia untuk filter unread dan semua | Lulus |
| Desktop dan mobile | Tidak bertumpuk atau overflow horizontal | Lulus pada 1366×768 dan 390×844 | Lulus |

## Regression Testing

- 16 kelompok API dan database lulus.
- 8 audit lanjutan keamanan, concurrency, aset, dan responsivitas lulus.
- 7 audit fokus Pemesanan Kasir dan Notifikasi lulus.
- Static assets dan login tiga role lulus.
- UI smoke desktop dan ponsel lulus tanpa console error.
- Live UI dengan API dan SQLite asli lulus dan menghasilkan 20 screenshot.
- `python -m py_compile` serta `node --check static/app.js` lulus.
- `PRAGMA integrity_check` menghasilkan `ok` dan `foreign_key_check` kosong.

## Status Akhir

**Lulus.** Pesanan kasir tersimpan secara atomik, masuk antrean dapur, memperbarui stok, menghasilkan notifikasi yang dapat dibaca, dan tetap tersedia setelah refresh. Tidak ditemukan masalah Critical atau High yang tersisa pada ruang lingkup modul ini.
