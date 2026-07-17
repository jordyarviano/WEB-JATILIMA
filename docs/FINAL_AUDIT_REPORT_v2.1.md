# Laporan Final Audit Website dan UML Jati Lima OS v2.1

Tanggal audit ulang: 16 Juli 2026

## 1. Ringkasan Eksekutif

Audit ulang dilakukan terhadap website, backend, API, database, pengujian, serta diagram UML proyek Jati Lima. Audit mengikuti siklus audit awal, analisis akar masalah, perbaikan, pengujian, regression testing, dan audit ulang.

Versi v2.0 sudah berhasil memperbaiki pemesanan ganda dan notifikasi persisten. Namun, audit berdasarkan ketentuan terbaru menemukan gap dokumentasi dan pembuktian. Use Case Scenario belum tersedia. Activity Diagram Login dan Notifikasi belum tersedia. Sequence Diagram Login belum tersedia. Pengujian visual sebelumnya juga memakai fixture API sehingga belum menjadi bukti integrasi browser dengan server asli.

Perbaikan v2.1 menutup gap tersebut. Selain itu, session token kini memiliki masa berlaku delapan jam dan filter status order yang tidak valid ditolak dengan pesan aman.

**Status akhir: Layak Dipresentasikan untuk UAS.** Tidak terdapat temuan Critical atau High setelah regression testing. Status ini tidak berarti aplikasi siap dipasang pada jaringan publik.

## 2. Ruang Lingkup Audit

Audit hanya mencakup:

1. Implementasi dan fungsi website.
2. Kesesuaian website dengan kebutuhan sistem.
3. Use Case Diagram.
4. Use Case Scenario.
5. Activity Diagram.
6. Sequence Diagram.
7. Class Diagram.
8. Konsistensi UML, database, API, dan website.
9. Bukti implementasi fitur utama.
10. Black Box Testing, UAT internal, dan regression testing.

Audit tidak mencakup artikel ilmiah, jurnal, Turnitin, daftar pustaka, dokumentasi foto tim, sampul, daftar isi, pembagian role kelompok, atau Gantt Chart.

## 3. Daftar Fitur yang Diperiksa

### Fitur bersama

- Login dan logout.
- Hak akses berdasarkan Pemilik, Kasir, dan Dapur atau Barista.
- Notifikasi per pengguna.
- Badge unread dan mark as read.
- Session expiry.

### Fitur Pemilik

- Dashboard penjualan.
- Membuat pesanan.
- Melihat antrean dapur.
- Mengubah status sesuai kewenangan.
- CRUD menu.
- Melihat laporan dan detail transaksi.
- Ekspor CSV.

### Fitur Kasir

- Dashboard penjualan.
- Membuat pesanan dine in atau takeaway.
- Melihat riwayat dan detail pesanan.
- Membatalkan pesanan baru.
- Menyelesaikan pesanan yang siap.
- Melihat laporan dan ekspor CSV.

### Fitur Dapur atau Barista

- Melihat antrean pesanan.
- Mengubah `new` menjadi `preparing`.
- Mengubah `preparing` menjadi `ready`.
- Menerima dan membaca notifikasi pesanan baru.

Aplikasi merupakan POS internal. Akun pelanggan, registrasi publik, profil pelanggan, dan pengelolaan pengguna tidak termasuk ruang lingkup sistem aktual.

## 4. Temuan Website

| ID | Modul | Masalah | Penyebab | Dampak | Severity | Status |
|---|---|---|---|---|---|---|
| WEB-01 | Session | Token v2.0 tidak memiliki masa berlaku | Session hanya berupa dictionary user | Token tetap valid sampai logout atau restart | Medium | Selesai |
| WEB-02 | Filter order | Status query tidak divalidasi | Nilai query langsung dipakai pada SQL parameter | Filter salah menghasilkan data kosong dan menyulitkan diagnosis | Low | Selesai |
| WEB-03 | Bukti UI | Bukti visual v2.0 menggunakan fixture API | Test dirancang deterministik | Belum membuktikan alur browser ke backend nyata | Medium | Selesai |
| WEB-04 | UAT | Belum ada UAT stakeholder nyata | Membutuhkan pengguna operasional | Belum ada tanda tangan eksternal | Low | Terbuka |
| WEB-05 | Deployment | Session masih berada di memori proses | Prototype lokal tanpa session store | Restart memaksa login ulang | Low | Terbuka |

## 5. Temuan UML

| ID | Diagram | Masalah | Notasi yang Seharusnya | Rekomendasi | Severity | Status |
|---|---|---|---|---|---|---|
| UML-01 | Use Case Scenario | Belum tersedia pada paket v2.0 | Scenario berisi aktor, trigger, alur utama, alternatif, dan postcondition | Tambahkan tujuh scenario utama | High | Selesai |
| UML-02 | Activity Login | Belum tersedia | Initial node, action, decision, guard, loop, final node | Tambahkan halaman Draw.io terpisah | High | Selesai |
| UML-03 | Activity Notifikasi | Belum tersedia | Swimlane, decision berhasil atau gagal, `read_at`, badge | Tambahkan halaman Draw.io terpisah | High | Selesai |
| UML-04 | Sequence Login | Belum tersedia | Lifeline, message, activation, return, fragment `alt` | Tambahkan halaman Draw.io terpisah | High | Selesai |
| UML-05 | Konsistensi aktor | Prompt contoh menyebut pelanggan dan admin | Aktor harus mengikuti implementasi nyata | Tetapkan Pemilik, Kasir, Dapur sebagai aktor resmi | Medium | Selesai |

## 6. Ketidaksesuaian UML dan Website

Matriks keterlacakan lengkap tersedia pada `docs/TRACEABILITY_MATRIX.md`.

| Area | Kondisi sebelum v2.1 | Kondisi akhir |
|---|---|---|
| Login | Ada pada use case, belum memiliki activity dan sequence khusus | Activity dan Sequence Login tersedia |
| Pemesanan | Activity, sequence, class, state, dan implementasi tersedia | Konsisten |
| Notifikasi | Use case, sequence, dan class tersedia, tetapi activity belum ada | Activity Notifikasi ditambahkan |
| Scenario | Tidak tersedia | Tujuh Use Case Scenario tersedia |
| Aktor | Berisiko mengikuti contoh pelanggan atau admin | Diselaraskan dengan role database |
| Bukti | UI fixture dan API diuji terpisah | UI dan API nyata diuji dalam satu alur integrasi |

## 7. Perbaikan yang Dilakukan

### File kode

| File | Perubahan | Alasan |
|---|---|---|
| `app.py` | Menambahkan `SESSION_TTL_HOURS`, struktur session dengan `expires_at`, pembersihan token expired | Memenuhi penanganan session yang aman untuk prototype |
| `app.py` | Validasi filter status pada `GET /api/orders` | Mencegah query status tidak dikenal |
| `tests/audit_test.py` | Menambahkan pengujian session expiry dan filter status invalid | Menjamin perbaikan tidak regresi |
| `tests/live_ui_integration_test.py` | Menambahkan alur integrasi frontend, API, dan SQLite | Membuktikan fitur utama melalui browser |

### File dokumentasi

- `docs/FUNCTIONAL_REQUIREMENTS.md`.
- `docs/USE_CASE_SCENARIOS.md`.
- `docs/TRACEABILITY_MATRIX.md`.
- `docs/BLACK_BOX_UAT.md`.
- `docs/IMPLEMENTATION_EVIDENCE.md`.
- `docs/TESTING.md`.
- `docs/FINAL_AUDIT_REPORT_v2.1.md`.

### UML

Tiga halaman baru ditambahkan ke file Draw.io editable:

1. `02B Activity Login`.
2. `02C Activity Notifikasi`.
3. `04B Sequence Login`.

Paket UML akhir memiliki 15 halaman editable. Setiap diagram baru juga tersedia dalam SVG dan PNG.

## 8. Hasil Pengujian

| Pengujian | Hasil Aktual | Status |
|---|---|---|
| API dan database regression | 16 kelompok lulus | Lulus |
| Login tiga peran | Semua token dan role sesuai | Lulus |
| Session expiry | Token expired ditolak dan dibersihkan | Lulus |
| CRUD menu | Create, read, update, delete atau deactivate sesuai | Lulus |
| Pemesanan valid | Order dan detail tersimpan | Lulus |
| Total | Sesuai harga server dikali jumlah | Lulus |
| Double submission | Satu order dan satu pengurangan stok | Lulus |
| Notifikasi read | `read_at` tersimpan | Lulus |
| Notification ownership | User lain menerima 404 | Lulus |
| Status order | Transisi dan role tervalidasi | Lulus |
| Pembatalan | Stok kembali | Lulus |
| Laporan dan CSV | Data serta file valid | Lulus |
| UI smoke fixture | Desktop dan ponsel tanpa console error | Lulus |
| UI dan API live | 20 screenshot, tanpa console error atau request gagal | Lulus |
| Responsif | Desktop, tablet, dan ponsel dapat digunakan | Lulus |
| UAT internal | 12 pernyataan diterima | Lulus internal |

Black Box Testing lengkap tersedia pada `docs/BLACK_BOX_UAT.md`. Bukti screenshot tersedia pada `docs/evidence_live`.

## 9. Temuan yang Belum Selesai

| ID | Masalah | Severity | Alasan | Rekomendasi |
|---|---|---|---|---|
| OPEN-01 | Tanda tangan UAT stakeholder nyata | Low | Membutuhkan Pemilik, Kasir, dan Dapur asli | Lakukan sesi UAT terjadwal |
| OPEN-02 | Session store persisten | Low | Prototype memakai memori proses | Gunakan Redis atau database session saat deployment |
| OPEN-03 | HTTPS dan reverse proxy | Low untuk demo, High untuk produksi | Belum ada environment produksi | Gunakan HTTPS sebelum akses publik |
| OPEN-04 | Backup dan monitoring | Low untuk demo | Belum ada server produksi | Tambahkan backup, health monitoring, dan alert |
| OPEN-05 | Payment gateway | Low | QRIS hanya dicatat sebagai metode | Integrasikan gateway bila dibutuhkan bisnis |

Tidak ada temuan Critical atau High yang tersisa.

## 10. Kesimpulan Audit

Website dan UML Jati Lima OS dinyatakan **Layak Dipresentasikan** untuk kebutuhan UAS dengan alasan berikut:

1. Pemesanan dapat dibuat dan tersimpan secara konsisten.
2. Nomor pesanan unik dan total dihitung dari database.
3. Double submission dilindungi pada frontend dan backend.
4. Notifikasi memiliki `read_at`, badge, persistence, dan ownership check.
5. Hak akses tiga role berjalan pada backend.
6. CRUD menu dan status order telah diuji.
7. Tidak ditemukan error Critical atau High.
8. UI diuji pada desktop, tablet, dan ponsel.
9. Use Case, Scenario, Activity, Sequence, Class, State, dan Deployment tersedia.
10. File Draw.io tetap editable dengan halaman terpisah.
11. Kebutuhan, UML, database, endpoint, dan website memiliki matriks keterlacakan.
12. Bukti implementasi berasal dari alur browser dan server asli.

Aplikasi belum dinyatakan layak produksi publik sampai HTTPS, session store persisten, backup, monitoring, dan UAT stakeholder nyata selesai.
