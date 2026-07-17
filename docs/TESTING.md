# Dokumentasi Pengujian Jati Lima OS v2.2

## Ringkasan

| Jenis pengujian | Hasil |
|---|---|
| API, database, migration, dan authorization | 16 kelompok lulus |
| UI smoke test deterministik | Lulus pada desktop dan ponsel |
| UI dan API integration test | Lulus dengan 20 screenshot live |
| Static asset HTTP test | CSS, JavaScript, dan favicon lulus status serta MIME |
| JavaScript syntax | Lulus `node --check` |
| Python syntax | Lulus `py_compile` |
| SQLite integrity | Lulus `PRAGMA integrity_check` |
| UAT internal berbasis peran | 12 pernyataan diterima |

## Perintah pengujian

```bash
python3 tests/audit_test.py
python3 tests/ui_smoke_test.py
python3 tests/live_ui_integration_test.py
python3 tests/static_assets_test.py
python3 -m py_compile app.py tests/*.py
node --check static/app.js
```

## Kelompok regression test API

1. Upgrade skema legacy tanpa menghapus data.
2. Migration database dan indeks idempotensi.
3. Health check dan security headers.
4. Login gagal dan sesi tanpa autentikasi.
5. Login tiga peran.
6. Kedaluwarsa sesi dan pembersihan token.
7. Hak akses Pemilik, Kasir, dan Dapur.
8. CRUD menu dan validasi input.
9. Idempotensi pesanan dan pencegahan double submission.
10. Notifikasi `read_at`, read all, badge count, dan isolasi pengguna.
11. Pemesanan, pengurangan stok, dan transisi dapur.
12. Pembatalan pesanan dan pemulihan stok.
13. Laporan, rentang tanggal, dan ekspor CSV.
14. Proteksi traversal file dan CSP.
15. Logout dan invalidasi sesi.
16. Persistensi pesanan dan status notifikasi setelah server dimulai ulang.

## Pengujian UI dan API nyata

`live_ui_integration_test.py` menjalankan HTTP server asli dengan database SQLite sementara. Karena kebijakan sandbox memblokir Chromium mengakses localhost secara langsung, request browser diteruskan melalui route bridge Playwright ke server lokal. Frontend, handler API, transaction, database, dan respons yang diuji tetap merupakan implementasi asli.

Alur yang diverifikasi:

1. Login Kasir.
2. Membuka dashboard.
3. Memilih menu dan membuat pesanan.
4. Memastikan nomor pesanan tampil.
5. Membuka riwayat dan detail pesanan.
6. Login Dapur.
7. Memastikan order baru masuk antrean.
8. Mengubah status menjadi diproses.
9. Membaca notifikasi dan memeriksa status read.
10. Login Pemilik.
11. Membuka pengelolaan menu dan laporan.
12. Mengulang pemeriksaan tampilan pada tablet dan ponsel.

Tidak ditemukan JavaScript console error, page error, atau request gagal tanpa penanganan pada alur tersebut.

## Black Box dan UAT

Tabel lengkap tersedia pada `docs/BLACK_BOX_UAT.md`.

## Bukti

Bukti live tersedia pada `docs/evidence_live`. Bukti fixture deterministik tetap disimpan pada `docs/preview` sebagai regression visual tambahan.

## Pengujian resource statis

`static_assets_test.py` membuka server asli dan memverifikasi:

| Resource | Status | Content-Type | Hasil |
|---|---:|---|---|
| `/styles.css` | 200 | `text/css; charset=utf-8` | Lulus |
| `/app.js` | 200 | `text/javascript; charset=utf-8` | Lulus |
| `/favicon.ico` | 200 | `image/vnd.microsoft.icon` | Lulus |
| `/resource-tidak-ada.css` | 404 | `text/plain; charset=utf-8` | Lulus |

Body CSS dan JavaScript juga diperiksa agar tidak diawali dokumen HTML. Dengan demikian server tidak lagi mengembalikan `index.html` untuk aset yang hilang.
