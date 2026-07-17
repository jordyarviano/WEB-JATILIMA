# Use Case Scenario Jati Lima OS

## UC-01 Melakukan Login

| Elemen | Isi |
|---|---|
| ID Use Case | UC-01 |
| Nama Use Case | Melakukan Login |
| Aktor | Pemilik, Kasir, Dapur atau Barista |
| Tujuan | Memperoleh akses sesuai peran |
| Prasyarat | Akun tersedia dan belum memiliki sesi aktif |
| Trigger | Pengguna menekan tombol Masuk |
| Alur Utama | 1. Pengguna mengisi email dan password. 2. Halaman mengirim `POST /api/login`. 3. Backend mencari akun berdasarkan email. 4. Backend memverifikasi password hash. 5. Backend membuat token sesi dengan masa berlaku. 6. Sistem membuka halaman awal sesuai peran. |
| Alur Alternatif | A1. Field kosong ditolak oleh form. A2. Email atau password salah menghasilkan HTTP 401. A3. Sesi kedaluwarsa mengarahkan pengguna untuk login kembali. |
| Postcondition | Token tersimpan pada browser dan endpoint sesuai role dapat digunakan |
| Keterangan | Password disimpan menggunakan PBKDF2 HMAC SHA-256 |

## UC-02 Membuat Pesanan

| Elemen | Isi |
|---|---|
| ID Use Case | UC-02 |
| Nama Use Case | Membuat Pesanan |
| Aktor | Pemilik atau Kasir |
| Tujuan | Mencatat pesanan pelanggan secara konsisten |
| Prasyarat | Aktor sudah login dan menu tersedia |
| Trigger | Aktor menekan tombol Simpan pesanan |
| Alur Utama | 1. Aktor memilih menu. 2. Aktor menentukan jenis pesanan, meja, pembayaran, dan catatan. 3. Frontend memvalidasi keranjang. 4. Frontend mengirim `client_request_id`. 5. Backend memvalidasi ulang payload. 6. Backend membuka transaction. 7. Backend mengambil harga dan stok dari database. 8. Backend membuat nomor pesanan. 9. Order dan item disimpan. 10. Stok dikurangi. 11. Notifikasi dapur dibuat. 12. Transaction di-commit. 13. Struk dan nomor pesanan ditampilkan. |
| Alur Alternatif | A1. Dine in tanpa meja ditolak. A2. Jumlah tidak valid ditolak. A3. Menu tidak tersedia atau stok kurang ditolak. A4. Kegagalan penyimpanan memicu rollback. A5. Request berulang dengan idempotency key yang sama mengembalikan order lama. |
| Postcondition | Order, detail, total, status `new`, stok, dan notifikasi tersimpan konsisten |
| Keterangan | Total dihitung dari harga server, bukan nilai frontend |

## UC-03 Melihat Riwayat Pesanan

| Elemen | Isi |
|---|---|
| ID Use Case | UC-03 |
| Nama Use Case | Melihat Riwayat Pesanan |
| Aktor | Pemilik atau Kasir |
| Tujuan | Melihat transaksi dan detail item |
| Prasyarat | Aktor sudah login |
| Trigger | Aktor membuka menu Laporan |
| Alur Utama | 1. Sistem mengambil transaksi berdasarkan tanggal. 2. Sistem menampilkan ringkasan dan tabel. 3. Aktor memilih nomor pesanan. 4. Sistem memanggil `GET /api/orders/{id}`. 5. Modal detail menampilkan item dan total. |
| Alur Alternatif | A1. Rentang tanggal tidak valid ditolak. A2. Order tidak ditemukan menghasilkan HTTP 404. A3. Data kosong menampilkan empty state. |
| Postcondition | Data tidak berubah |
| Keterangan | Laporan juga dapat diekspor menjadi CSV |

## UC-04 Membaca Notifikasi

| Elemen | Isi |
|---|---|
| ID Use Case | UC-04 |
| Nama Use Case | Membaca Notifikasi |
| Aktor | Pemilik, Kasir, Dapur atau Barista |
| Tujuan | Mengetahui kejadian operasional dan membuka halaman terkait |
| Prasyarat | Aktor sudah login dan memiliki notifikasi |
| Trigger | Aktor memilih satu notifikasi |
| Alur Utama | 1. Sistem mengambil notifikasi berdasarkan user aktif. 2. Badge menampilkan jumlah unread. 3. Aktor memilih notifikasi. 4. Frontend mengirim `PUT /api/notifications/{id}/read`. 5. Backend memverifikasi kepemilikan. 6. Backend menyimpan `read_at`. 7. Frontend mengurangi badge. 8. Sistem membuka halaman tujuan. |
| Alur Alternatif | A1. Notifikasi pengguna lain dikembalikan sebagai 404. A2. Kegagalan API menampilkan error dan data tetap ada. A3. Notifikasi yang sudah read menghasilkan respons idempotent. |
| Postcondition | `read_at` tersimpan dan notifikasi tidak lagi masuk daftar unread |
| Keterangan | Status tetap read setelah refresh dan restart server |

## UC-05 Mengelola Menu

| Elemen | Isi |
|---|---|
| ID Use Case | UC-05 |
| Nama Use Case | Mengelola Menu |
| Aktor | Pemilik |
| Tujuan | Menambah, memperbarui, menonaktifkan, atau menghapus menu |
| Prasyarat | Pemilik sudah login |
| Trigger | Pemilik membuka menu Kelola Menu |
| Alur Utama | 1. Sistem menampilkan daftar menu. 2. Pemilik membuka form tambah atau edit. 3. Sistem memvalidasi nama, kategori, harga, stok, dan warna. 4. Data disimpan. 5. Daftar diperbarui. |
| Alur Alternatif | A1. Nama duplikat ditolak. A2. Nilai harga atau stok tidak valid ditolak. A3. Menu yang pernah digunakan dinonaktifkan agar histori transaksi tidak rusak. |
| Postcondition | Data menu konsisten dengan database |
| Keterangan | Kasir dan Dapur tidak dapat menulis endpoint menu |

## UC-06 Mengelola Antrean Pesanan

| Elemen | Isi |
|---|---|
| ID Use Case | UC-06 |
| Nama Use Case | Mengelola Antrean Pesanan |
| Aktor | Pemilik, Kasir, Dapur atau Barista |
| Tujuan | Memantau pesanan baru, diproses, dan siap |
| Prasyarat | Aktor sudah login |
| Trigger | Aktor membuka menu Antrean Dapur |
| Alur Utama | 1. Sistem mengambil order aktif. 2. Sistem mengelompokkan order ke kolom status. 3. Sistem menampilkan item, meja, pelanggan, dan catatan. 4. Data dimuat ulang otomatis. |
| Alur Alternatif | A1. Request gagal menampilkan tombol coba lagi. A2. Tidak ada order menampilkan empty state. |
| Postcondition | Data tidak berubah sampai aktor memilih aksi status |
| Keterangan | Halaman tersedia untuk tiga peran, tetapi aksi dibatasi role |

## UC-07 Mengubah Status Pesanan

| Elemen | Isi |
|---|---|
| ID Use Case | UC-07 |
| Nama Use Case | Mengubah Status Pesanan |
| Aktor | Pemilik, Kasir, Dapur atau Barista sesuai kewenangan |
| Tujuan | Memindahkan pesanan melalui status yang valid |
| Prasyarat | Pesanan tersedia dan belum selesai atau dibatalkan |
| Trigger | Aktor memilih tombol aksi status |
| Alur Utama | 1. Frontend mengirim status tujuan. 2. Backend mengambil order. 3. Backend memeriksa transition map dan role. 4. Backend memperbarui status dalam transaction. 5. Sistem membuat notifikasi kepada pembuat order jika diperlukan. 6. Kanban diperbarui. |
| Alur Alternatif | A1. Transisi langsung dari `new` ke `completed` ditolak. A2. Role tidak berwenang menghasilkan HTTP 403. A3. Pembatalan mengembalikan stok. A4. Pembatalan berulang ditolak. |
| Postcondition | Status, stok, dan notifikasi konsisten |
| Keterangan | Alur utama adalah `new` ke `preparing` ke `ready` ke `completed` |
