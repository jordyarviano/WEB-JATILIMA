# Metode Pengembangan Agile Scrum Jati Lima OS

## Alasan perubahan metode

Pengembangan Jati Lima OS menggunakan Agile Scrum karena kebutuhan operasional dapat berubah setelah Pemilik, Kasir, dan Dapur mencoba sistem. Pekerjaan tidak lagi dianggap sebagai rangkaian tahap linear yang selesai sekali jalan. Setiap temuan dimasukkan ke Product Backlog, diprioritaskan, dikerjakan dalam sprint, diuji, ditinjau, lalu diperbaiki kembali bila acceptance criteria belum terpenuhi.

## Peran Scrum

| Peran | Tanggung jawab pada proyek |
|---|---|
| Product Owner | Menentukan nilai bisnis, prioritas backlog, dan menerima atau menolak hasil sprint. Pada proyek akademik, peran ini direpresentasikan oleh kebutuhan pengguna dan hasil konsultasi stakeholder. |
| Scrum Master | Menjaga alur sprint, menghapus hambatan, dan memastikan review serta retrospective dilakukan. |
| Development Team | Menganalisis, mengimplementasikan, menguji, mendokumentasikan, dan memperbaiki frontend, backend, database, serta UML. |

Satu mahasiswa dapat menjalankan beberapa peran untuk kebutuhan tugas, tetapi keputusan penerimaan fitur tetap harus berdasarkan acceptance criteria dan bukti pengujian.

## Artefak Scrum

### Product Backlog

Product Backlog berada pada `docs/PRODUCT_BACKLOG.md`. Setiap item memiliki ID, prioritas, acceptance criteria, status, dan sprint target agar perubahan dapat dilacak.

### Sprint Backlog

Sprint Backlog berisi item Product Backlog yang dipilih untuk satu sprint. Item tidak dinyatakan selesai hanya karena kode telah ditulis. Item harus memenuhi Definition of Done.

### Increment

Increment adalah versi aplikasi yang dapat dijalankan dan telah lulus pengujian terkait. Increment saat ini mencakup alur pemesanan transaksional, idempotency untuk mencegah duplikasi, notifikasi per pengguna, audit hak akses, migration, laporan, serta UML yang dapat diedit.

## Pembagian sprint

| Sprint | Fokus | Hasil utama |
|---|---|---|
| Sprint 0 | Audit dan persiapan | Struktur aplikasi dipetakan, baseline test dijalankan, backlog dan risiko disusun. |
| Sprint 1 | Pemesanan | Validasi, transaction, nomor pesanan, total, stok, idempotency key, loading state, detail pesanan, dan pengujian diperkuat. |
| Sprint 2 | Notifikasi dan UI kecil | Tabel notifikasi, `read_at`, badge unread, endpoint read, authorization per pengguna, tampilan riwayat, dan error handling ditambahkan. |
| Sprint 3 | Audit website | Hak akses, validasi, security headers, persistence, laporan, responsif, console, dan regression test diperiksa. |
| Sprint 4 | UML | Sequence diagram notifikasi ditambahkan dan dokumentasi diagram diperbarui. |
| Sprint 5 | Final verification | Semua test dijalankan ulang, bukti visual dibuat, risiko sisa dicatat, dan laporan final disusun. |

## Siklus setiap sprint

`Implementasi -> Pengujian -> Audit -> Perbaikan -> Regression Testing -> Sprint Review -> Sprint Retrospective`

Temuan baru tidak disembunyikan. Temuan tersebut dikembalikan ke Product Backlog dengan prioritas yang sesuai.

## Sprint Review

Sprint Review memeriksa increment terhadap acceptance criteria. Status yang digunakan adalah:

- **Accepted** jika seluruh acceptance criteria dan Definition of Done terpenuhi.
- **Accepted with limitation** jika fungsi inti lulus tetapi ada batasan lingkungan atau pekerjaan non-kritis yang terdokumentasi.
- **Rejected** jika masih terdapat masalah Critical atau High.

## Sprint Retrospective

Retrospective mencatat penyebab hambatan dan perbaikan proses. Temuan penting pada revisi ini adalah pengujian lama hanya menguji API dan belum membuktikan notifikasi per pengguna maupun pencegahan duplikasi di backend. Perbaikannya adalah menambahkan pengujian idempotency, authorization notifikasi, persistence `read_at`, syntax check JavaScript, dan bukti tampilan desktop serta ponsel.

## Definition of Done

Satu backlog item selesai apabila:

1. Kode telah diimplementasikan dan dapat dijalankan.
2. Tidak ada error JavaScript pada alur yang diuji.
3. Error server ditangani tanpa membocorkan detail internal.
4. Data tersimpan konsisten dan perubahan database tercatat melalui migration.
5. Pengujian terkait lulus.
6. Acceptance criteria terpenuhi.
7. Regression testing lulus.
8. Dokumentasi dan API diperbarui.
9. Tampilan diperiksa pada desktop dan ponsel.
10. Bukti pengujian tersedia.
