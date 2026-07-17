# Sprint Review dan Retrospective

## Sprint 0: Audit dan persiapan

**Review:** Baseline memiliki 11 kelompok pengujian API yang lulus. Namun, tidak terdapat fitur notifikasi persisten, `read_at`, endpoint authorization notifikasi, migration terstruktur, dan idempotency backend.

**Retrospective:** Audit tidak boleh hanya mengandalkan laporan lama. Kode, skema, endpoint, JavaScript, serta bukti tampilan harus diverifikasi langsung.

## Sprint 1: Pemesanan

**Perubahan:** Menambahkan `client_request_id`, unique index per pengguna, pemeriksaan request yang pernah diproses, logging proses order, detail order dari laporan, dan pemetaan payload item yang eksplisit.

**Review:** Pembuatan order valid menghasilkan satu order, satu set detail, total yang benar, dan stok berkurang sekali. Pengiriman request kedua dengan idempotency key yang sama mengembalikan order lama tanpa mengurangi stok kembali.

**Retrospective:** Disable button saja tidak cukup karena retry jaringan dapat tetap membuat duplikasi. Perlindungan harus ada di frontend dan database.

## Sprint 2: Notifikasi

**Perubahan:** Menambahkan tabel `notifications`, field `read_at`, endpoint daftar, count, mark as read, read all, badge UI, riwayat, serta validasi kepemilikan notifikasi.

**Review:** Notifikasi milik Dapur dapat ditandai read oleh Dapur, tetapi tidak dapat diubah oleh Kasir. Status read tetap tersimpan setelah server dimulai ulang.

**Retrospective:** Optimistic removal tanpa konfirmasi server berisiko menghilangkan notifikasi ketika request gagal. UI sekarang baru berpindah atau memperbarui data setelah response sukses.

## Sprint 3: Audit keseluruhan

**Perubahan:** Error database dan unexpected error dicatat pada rotating log, tetapi client menerima pesan generik. Security headers, role access, CRUD menu, status order, reports, CSV, traversal protection, persistence, dan responsif diuji ulang.

**Review:** Regression test API lulus. JavaScript lulus `node --check`. Chromium smoke test dengan fixture deterministik tidak menghasilkan console error pada alur dashboard, pemesanan, notifikasi, laporan, dan detail order.

**Retrospective:** Uji visual perlu dipisahkan dari uji API agar kegagalan UI tidak tertutup oleh API yang lulus.

## Sprint 4: UML

**Perubahan:** Sequence Diagram Notifikasi ditambahkan sebagai halaman Draw.io terpisah dan sebagai SVG serta PNG. Dokumentasi UML dan hasil audit notasi diperbarui.

**Review:** Diagram memuat Pengguna, Halaman Notifikasi, Notification API, Database, activation bar, synchronous message, return message, dan fragment alternatif sukses atau gagal.

## Sprint 5: Final verification

**Review:** Tidak terdapat temuan Critical atau High pada skenario otomatis. UAT pengguna nyata dan kesiapan produksi tetap berstatus Pending dan tidak dinyatakan lulus tanpa bukti stakeholder.

**Rekomendasi:** Sprint berikutnya berfokus pada UAT, session persistence, CSRF, HTTPS, backup, dan deployment monitoring.

## Sprint 6: Audit ulang website dan UML v2.1

**Temuan:** Use Case Scenario, Activity Login, Activity Notifikasi, dan Sequence Login belum tersedia. Session belum memiliki expiry. Bukti UI masih memakai fixture API.

**Perubahan:** Menambahkan tujuh Use Case Scenario, matriks keterlacakan, tiga halaman UML baru, session expiry delapan jam, validasi filter status, Black Box Testing, UAT internal, serta pengujian integrasi browser ke HTTP server dan SQLite asli.

**Review:** Regression test meningkat menjadi 16 kelompok. Pengujian integrasi live menghasilkan 20 screenshot tanpa console error atau request gagal. File Draw.io valid dengan 15 halaman dan seluruh diagram memiliki ekspor PNG serta SVG.

**Retrospective:** Bukti visual harus dibedakan antara fixture untuk determinisme dan integrasi nyata untuk pembuktian. Contoh aktor pada instruksi tugas tidak boleh langsung dipakai jika bertentangan dengan role pada kode dan database.
