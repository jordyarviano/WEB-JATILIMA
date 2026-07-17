# Black Box Testing dan UAT Internal

## Black Box Testing

| ID | Fitur | Skenario | Data Uji | Langkah Pengujian | Hasil yang Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|---|---|---|
| BB-01 | Login | Kredensial valid | Akun Pemilik | Kirim email dan password valid | HTTP 200 dan token | Token serta role diterima | Lulus |
| BB-02 | Login | Password salah | Password `salah` | Kirim login | HTTP 401 | HTTP 401 dengan pesan aman | Lulus |
| BB-03 | Login | Tanpa token | GET `/api/me` | Akses endpoint | HTTP 401 | HTTP 401 | Lulus |
| BB-04 | Login | Sesi kedaluwarsa | Token expired | Akses `/api/me` | Sesi ditolak dan dibersihkan | HTTP 401 dan token dihapus | Lulus |
| BB-05 | Hak akses | Dapur membuka dashboard | Token Dapur | GET dashboard | HTTP 403 | HTTP 403 | Lulus |
| BB-06 | Menu | Tambah menu valid | Nama unik, harga dan stok valid | POST menu | Menu tersimpan | HTTP 201 | Lulus |
| BB-07 | Menu | Nama duplikat | Nama sama | POST menu | Ditolak | HTTP 400 | Lulus |
| BB-08 | Menu | Warna tidak valid | `javascript` | POST menu | Ditolak | HTTP 400 | Lulus |
| BB-09 | Menu | Edit menu | Harga dan stok baru | PUT menu | Nilai berubah | Database dan respons sesuai | Lulus |
| BB-10 | Menu | Hapus menu | Menu belum digunakan | DELETE menu | Data terhapus | HTTP 200 | Lulus |
| BB-11 | Pemesanan | Data valid | Dine in, meja, item tersedia | POST order | Order dan item tersimpan | HTTP 201 | Lulus |
| BB-12 | Pemesanan | Meja kosong | Dine in tanpa meja | POST order | Ditolak | HTTP 400 | Lulus |
| BB-13 | Pemesanan | Jumlah nol atau negatif | Qty tidak valid | POST order | Ditolak | HTTP 400 | Lulus |
| BB-14 | Pemesanan | Produk tidak tersedia | ID tidak ada atau stok kurang | POST order | Ditolak dan rollback | HTTP 400 | Lulus |
| BB-15 | Pemesanan | Klik atau request berulang | `client_request_id` sama | Kirim dua kali | Satu order dan satu pengurangan stok | Request kedua mengembalikan order lama | Lulus |
| BB-16 | Pemesanan | Total pesanan | Qty dua item | Bandingkan dengan harga database | Total sesuai | Total sesuai | Lulus |
| BB-17 | Status | Transisi tidak valid | `new` ke `completed` | PUT status | Ditolak | HTTP 400 | Lulus |
| BB-18 | Status | Dapur memulai pesanan | `new` ke `preparing` | PUT status | Berhasil | HTTP 200 | Lulus |
| BB-19 | Status | Dapur menyelesaikan pesanan | `ready` ke `completed` | PUT status | Ditolak karena role | HTTP 403 | Lulus |
| BB-20 | Pembatalan | Batalkan order baru | `new` ke `cancelled` | PUT status | Stok kembali | Stok dipulihkan | Lulus |
| BB-21 | Notifikasi | Membuka daftar | Token Dapur | GET notifikasi | Hanya data milik user | Sesuai | Lulus |
| BB-22 | Notifikasi | Membaca notifikasi | ID milik user | PUT read | `read_at` tersimpan | Sesuai | Lulus |
| BB-23 | Notifikasi | Refresh setelah read | Restart server dengan DB sama | GET notifikasi | Tetap read | Tetap read | Lulus |
| BB-24 | Notifikasi | Akses notifikasi user lain | Token Kasir dan ID Dapur | PUT read | Ditolak tanpa bocor | HTTP 404 | Lulus |
| BB-25 | Notifikasi | Empty state | Filter tanpa unread | Buka daftar | Empty state tampil | Tersedia pada UI | Lulus |
| BB-26 | Laporan | Rentang terbalik | Start lebih besar dari end | GET report | Ditolak | HTTP 400 | Lulus |
| BB-27 | Laporan | Ekspor CSV | Rentang valid | GET CSV | File UTF-8 CSV | Respons CSV valid | Lulus |
| BB-28 | Keamanan | Path traversal | `../../etc/passwd` | GET path | File sistem tidak terbaca | SPA aman dikirim | Lulus |
| BB-29 | UI | Alur pemesanan live | Browser dan API nyata | Login, pilih menu, submit | Struk dan riwayat tampil | Berhasil tanpa console error | Lulus |
| BB-30 | Responsif | Desktop, tablet, ponsel | 1440, 768, 390 piksel | Buka dashboard dan pemesanan | Komponen dapat digunakan | Berhasil | Lulus |

## UAT Internal Berbasis Peran

UAT berikut dilakukan sebagai simulasi pengguna oleh auditor dengan akun demo dan API nyata. UAT ini bukan tanda tangan stakeholder eksternal.

| ID | Pernyataan UAT | Aktor | Diterima | Tidak Diterima | Catatan |
|---|---|---|---|---|---|
| UAT-01 | Pengguna dapat login dan logout | Tiga peran | Ya |  | Diverifikasi pada browser dan API |
| UAT-02 | Kasir dapat melihat dashboard | Kasir | Ya |  | Screenshot live tersedia |
| UAT-03 | Kasir dapat membuat pesanan | Kasir | Ya |  | Order tersimpan pada database sementara |
| UAT-04 | Nomor pesanan unik tampil pada struk | Kasir | Ya |  | Format `JL-YYMMDD-NNN` |
| UAT-05 | Pesanan tampil pada riwayat dan detail | Kasir | Ya |  | Modal detail menampilkan item dan total |
| UAT-06 | Dapur melihat pesanan baru | Dapur | Ya |  | Order yang dibuat Kasir tampil di kanban |
| UAT-07 | Dapur dapat memulai pesanan | Dapur | Ya |  | Status berubah menjadi preparing |
| UAT-08 | Notifikasi berubah menjadi read | Dapur | Ya |  | `read_at` tersimpan dan class UI menjadi read |
| UAT-09 | Pemilik dapat mengelola menu | Pemilik | Ya |  | Daftar dan form tambah dibuka |
| UAT-10 | Pemilik dapat melihat laporan | Pemilik | Ya |  | Ringkasan dan transaksi tampil |
| UAT-11 | Tampilan dapat digunakan pada tablet | Kasir | Ya |  | 768 x 1024 piksel |
| UAT-12 | Tampilan dapat digunakan pada ponsel | Kasir | Ya |  | 390 x 844 piksel |

## Catatan penerimaan

UAT internal lulus untuk kebutuhan demonstrasi UAS. Persetujuan Pemilik, Kasir, dan Dapur yang benar-benar menggunakan sistem tetap direkomendasikan sebelum sistem digunakan secara operasional.
