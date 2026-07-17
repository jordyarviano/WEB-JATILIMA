# Product Backlog Jati Lima OS

| ID | Prioritas | Backlog item | Acceptance criteria ringkas | Sprint | Status |
|---|---|---|---|---|---|
| PB-001 | Critical | Pemesanan dapat dibuat | Order, detail, total, nomor, status awal, dan stok tersimpan dalam satu transaction | 1 | Done |
| PB-002 | High | Cegah double submission | Tombol terkunci dan request yang sama hanya menghasilkan satu order | 1 | Done |
| PB-003 | High | Detail dan riwayat pesanan | Order baru menampilkan detail dan order pada laporan dapat dibuka | 1 | Done |
| PB-004 | High | Notifikasi berubah menjadi read | `read_at` tersimpan, badge berkurang, status tetap setelah restart | 2 | Done |
| PB-005 | High | Authorization notifikasi | Pengguna hanya dapat membaca atau mengubah notifikasi miliknya | 2 | Done |
| PB-006 | High | Migration database | Perubahan skema dapat diterapkan pada database lama tanpa menghapus data | 2 | Done |
| PB-007 | High | Audit hak akses endpoint | Endpoint menu, dashboard, status, laporan, dan notifikasi mengikuti peran | 3 | Done |
| PB-008 | Medium | Loading, empty, success, error state | State tersedia pada alur utama dan pesan mudah dipahami | 3 | Done |
| PB-009 | Medium | Responsif desktop dan ponsel | Halaman utama tidak overflow pada viewport audit | 3 | Done |
| PB-010 | Medium | UML sequence notifikasi | Alur get, mark read, update badge, authorization, sukses dan gagal tergambar | 4 | Done |
| PB-011 | Medium | Dokumentasi Agile Scrum | Backlog, sprint, review, retrospective, DoD, dan hasil test tersedia | 5 | Done |
| PB-012 | Low | UAT pengguna nyata | Pemilik, Kasir, dan Dapur menjalankan skenario serta memberi penilaian | Berikutnya | Pending |
| PB-013 | Low | Session store produksi | Session dipindahkan dari memori ke penyimpanan persisten dan aman | Berikutnya | Pending |
| PB-014 | Low | HTTPS, CSRF, backup, monitoring | Kontrol keamanan dan operasional produksi diterapkan | Berikutnya | Pending |

## Prioritas

- **Critical** menghentikan transaksi utama atau merusak data.
- **High** menyebabkan data tidak konsisten, celah authorization, atau kegagalan alur penting.
- **Medium** memengaruhi kualitas penggunaan, maintainability, atau dokumentasi.
- **Low** tidak menghambat demo lokal, tetapi perlu sebelum penggunaan produksi.

## Tambahan backlog audit v2.1

| ID | Prioritas | Backlog item | Acceptance criteria ringkas | Sprint | Status |
|---|---|---|---|---|---|
| PB-015 | High | Use Case Scenario utama | Tujuh fitur utama memiliki scenario lengkap dan konsisten | 6 | Done |
| PB-016 | High | Activity Login dan Notifikasi | Initial, action, decision, guard, final, dan swimlane tersedia | 6 | Done |
| PB-017 | High | Sequence Login | Lifeline, message, activation, return, dan fragment alt tersedia | 6 | Done |
| PB-018 | Medium | Bukti integrasi browser ke API nyata | Alur utama berjalan dengan server dan SQLite asli | 6 | Done |
| PB-019 | Medium | Session expiry | Token expired ditolak dan dihapus | 6 | Done |
| PB-020 | Medium | Matriks keterlacakan | Kebutuhan terhubung ke UML, endpoint, database, dan website | 6 | Done |
