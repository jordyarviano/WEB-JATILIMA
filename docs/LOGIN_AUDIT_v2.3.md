# Audit dan Perbaikan Login Jati Lima OS v2.3

Tanggal pemeriksaan: 16 Juli 2026

## Ringkasan

Masalah `Login gagal - Permintaan gagal (405)` bukan disebabkan oleh akun, email, password, atau verifikasi hash. Akar masalah terdapat pada alamat request frontend.

`app.js` sebelumnya memanggil endpoint relatif `/api/login`. Ketika `index.html` dibuka melalui Live Server pada `http://127.0.0.1:5500`, browser membentuk request ke `http://127.0.0.1:5500/api/login`. Port 5500 hanya melayani frontend statis dan tidak memiliki route autentikasi POST, sehingga request ditolak dengan 405.

Backend Jati Lima menggunakan `JATI_PORT` dengan nilai bawaan `8000` dan memiliki route yang benar, yaitu `POST /api/login`.

## Temuan sebelum perbaikan

| ID | Komponen | Temuan | Dampak | Severity |
|---|---|---|---|---|
| LOGIN-01 | Frontend API | Endpoint relatif mengikuti origin Live Server port 5500 | Login valid menghasilkan 405 | High |
| LOGIN-02 | Backend CORS | Belum tersedia preflight `OPTIONS` untuk origin Live Server | Request JSON lintas port dapat diblokir browser | High |
| LOGIN-03 | Error handling | Status 401, 404, 405, dan kegagalan koneksi memakai pesan umum | Akar masalah sulit dikenali | Medium |
| LOGIN-04 | Ekspor laporan | Request CSV masih memakai URL relatif | Dapat mengalami masalah origin yang sama | Medium |

## Penyebab utama

Alur sebelumnya:

```text
Frontend dibuka: http://127.0.0.1:5500
fetch('/api/login')
Request aktual: POST http://127.0.0.1:5500/api/login
Hasil: 405 dari Live Server
```

Alur setelah perbaikan:

```text
Frontend dibuka: http://127.0.0.1:5500
Resolver API mendeteksi port Live Server
Request aktual: POST http://127.0.0.1:8000/api/login
Hasil akun valid: 200 application/json
Hasil kredensial salah: 401 application/json
```

## Perubahan kode

### `static/app.js`

1. Menambahkan `API_BASE_URL` dan `apiUrl()`.
2. Port Live Server `5500` dan `5501` diarahkan ke backend pada host yang sama, port `8000`.
3. Menambahkan override `window.JATI_API_BASE_URL` untuk port backend khusus.
4. Memastikan login menggunakan `POST`, `Content-Type: application/json`, dan `Accept: application/json`.
5. Membedakan pesan untuk 401, 404, 405, dan backend yang tidak dapat dihubungi.
6. Menggunakan basis URL yang sama pada ekspor CSV.
7. Password tidak pernah dicetak ke console atau log.

### `app.py`

1. Menambahkan daftar origin CORS lokal yang terbatas.
2. Menambahkan handler preflight `OPTIONS`.
3. Menambahkan header CORS pada respons JSON dan CSV.
4. Tetap mempertahankan autentikasi token Bearer dan masa sesi delapan jam.
5. Route login tetap `POST /api/login`.
6. Password tetap diverifikasi menggunakan PBKDF2 hash.

## Audit form login

| Pemeriksaan | Hasil |
|---|---|
| Form memiliki handler submit | Ya |
| `event.preventDefault()` dipanggil | Ya |
| Tombol menggunakan `type="submit"` | Ya |
| Request method | POST |
| Payload | `email`, `password` |
| Password tidak dicetak | Ya |
| Loading state | Ya |
| Token disimpan setelah respons berhasil | Ya |
| Redirect tampilan sesuai role | Ya |

## Pengujian Network dan API

| Skenario | Request URL atau Origin | Method | Status | Content-Type | Status audit |
|---|---|---:|---:|---|---|
| Resolver frontend Live Server | `127.0.0.1:5500` menuju `127.0.0.1:8000` | POST | Sesuai konfigurasi | JSON | Lulus |
| Preflight Live Server | Origin `http://127.0.0.1:5500` | OPTIONS | 204 | Tanpa body | Lulus |
| Login Pemilik | `/api/login` | POST | 200 | `application/json; charset=utf-8` | Lulus |
| Login Kasir | `/api/login` | POST | 200 | `application/json; charset=utf-8` | Lulus |
| Login Dapur atau Barista | `/api/login` | POST | 200 | `application/json; charset=utf-8` | Lulus |
| Password salah | `/api/login` | POST | 401 | `application/json; charset=utf-8` | Lulus |

## Session dan authorization

- Respons login menghasilkan token acak.
- Token memiliki waktu kedaluwarsa.
- Token dikirim melalui header `Authorization: Bearer`.
- Logout menghapus sesi aktif.
- Route terlindungi menolak request tanpa token.
- Dashboard dan menu disesuaikan dengan role Pemilik, Kasir, dan Dapur atau Barista.
- CSRF tidak digunakan karena autentikasi memakai Bearer token, bukan cookie session browser.

## Regression testing

| Pengujian | Hasil |
|---|---|
| Resolver API port 5500 | Lulus |
| Login API dan CORS | Lulus |
| Login tiga role | Lulus |
| Kredensial salah menghasilkan 401 | Lulus |
| Static assets dan MIME | Lulus |
| 16 kelompok API dan database | Lulus |
| UI smoke desktop dan ponsel | Lulus, console error 0 |
| Live UI dengan API dan SQLite asli | Lulus, 20 screenshot |
| JavaScript syntax | Lulus |
| Python compile | Lulus |

## Catatan lingkungan pengujian

Lingkungan browser otomatis tidak mengizinkan navigasi langsung ke alamat loopback port 5500 karena kebijakan sandbox. Oleh karena itu, resolusi URL port 5500 diuji langsung melalui eksekusi JavaScript, sedangkan CORS diuji dengan header Origin `http://127.0.0.1:5500`. Alur browser tiga role diuji terpisah terhadap API dan SQLite asli dalam lingkungan browser terkontrol. Ketiga lapisan pengujian tersebut lulus.

## Status akhir

**LULUS**

Tidak ditemukan lagi kesalahan konfigurasi yang mengarahkan login ke Live Server. Request login valid menggunakan POST ke backend, menghasilkan JSON 200, membuat token, dan membuka ruang kerja sesuai role.
