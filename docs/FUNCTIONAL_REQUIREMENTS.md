# Daftar Kebutuhan Fungsional Jati Lima OS

## Batas sistem

Jati Lima OS merupakan aplikasi operasional internal untuk Warkop Jati Lima Rasuna. Aktor sistem yang benar berdasarkan kode dan database adalah **Pemilik**, **Kasir**, dan **Dapur atau Barista**. Sistem tidak menyediakan akun pelanggan, registrasi publik, profil pelanggan, atau perubahan password melalui website. Kasir membuat pesanan atas nama pelanggan yang datang ke warkop.

| ID | Kebutuhan Fungsional | Aktor | Tersedia di UML | Tersedia di Website | Status |
|---|---|---|---|---|---|
| KF-01 | Pengguna melakukan login | Pemilik, Kasir, Dapur | Ya | Ya | Sesuai |
| KF-02 | Pengguna melakukan logout | Pemilik, Kasir, Dapur | Ya | Ya | Sesuai |
| KF-03 | Melihat dashboard penjualan | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-04 | Melihat katalog menu | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-05 | Membuat pesanan dine in atau takeaway | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-06 | Menghitung total dari harga database | Sistem | Ya | Ya | Sesuai |
| KF-07 | Menyimpan order dan detail order | Sistem | Ya | Ya | Sesuai |
| KF-08 | Melihat antrean pesanan | Pemilik, Kasir, Dapur | Ya | Ya | Sesuai |
| KF-09 | Memperbarui status pesanan | Pemilik, Kasir, Dapur sesuai kewenangan | Ya | Ya | Sesuai |
| KF-10 | Membatalkan pesanan baru | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-11 | Melihat notifikasi milik sendiri | Pemilik, Kasir, Dapur | Ya | Ya | Sesuai |
| KF-12 | Menandai notifikasi sebagai dibaca | Pemilik, Kasir, Dapur | Ya | Ya | Sesuai |
| KF-13 | Mengelola menu | Pemilik | Ya | Ya | Sesuai |
| KF-14 | Melihat laporan dan detail transaksi | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-15 | Mengekspor laporan CSV | Pemilik, Kasir | Ya | Ya | Sesuai |
| KF-16 | Menyimpan pembayaran dan kembalian | Sistem | Ya | Ya | Sesuai |
| KF-17 | Menyimpan antrean dapur persisten | Sistem | Ya | Ya | Sesuai |
| KF-18 | Mencatat audit trail tindakan penting | Sistem, Pemilik | Ya | Ya | Sesuai |
| KF-19 | Mengonfirmasi QRIS secara eksplisit | Kasir, Pemilik | Ya | Ya | Sesuai |

## Fitur yang tidak menjadi bagian sistem

| Fitur | Status | Alasan |
|---|---|---|
| Registrasi pelanggan | Tidak tersedia | Aplikasi merupakan POS internal |
| Login pelanggan | Tidak tersedia | Pelanggan tidak menjadi pengguna aplikasi |
| Mengubah profil | Tidak tersedia | Belum termasuk kebutuhan operasional prototype |
| Mengubah password melalui UI | Tidak tersedia | Belum termasuk kebutuhan operasional prototype |
| Pengelolaan pengguna | Tidak tersedia | Akun demo dibuat melalui seed database |
| Payment gateway QRIS | Tidak tersedia | Kasir wajib mengonfirmasi pembayaran QRIS secara eksplisit sebelum transaksi disimpan |

Fitur di atas tidak dinilai sebagai bug karena tidak muncul pada kebutuhan sistem aktual dan tidak tersedia pada implementasi awal. Penambahan fitur tersebut harus melalui Product Backlog baru agar tidak mengubah ruang lingkup tanpa dasar.
