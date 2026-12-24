# CRACK ZERO CHESS — Netlify + Render

Project ini dipisah menjadi dua:
- **Netlify**: halaman web/papan catur.
- **Render**: server Python, multiplayer realtime, dan AI Stockfish.

Paket ini bisa dicoba dengan layanan gratis. Paket gratis dapat memiliki batas pemakaian dan server Render bisa tidur saat tidak dipakai. Tidak ada biaya wajib untuk mengikuti langkah di bawah, selama memilih opsi Free yang tersedia.

## 1. Siapkan akun
Buat/login akun:
- GitHub: https://github.com/
- Netlify: https://www.netlify.com/
- Render: https://render.com/

## 2. Upload project ke GitHub dari Android
1. Ekstrak ZIP ini di HP.
2. Buka GitHub dan buat repository baru bernama `crack-zero-chess`.
3. Upload seluruh isi folder project ini ke repository tersebut. Pastikan folder `backend` dan `frontend`, file `render.yaml`, dan `netlify.toml` berada di tingkat utama repository.
4. Jangan upload token/password apa pun. Project ini tidak memerlukan Discord token.

## 3. Deploy backend di Render
1. Buka https://dashboard.render.com/
2. Pilih **New** → **Blueprint**.
3. Hubungkan GitHub dan pilih repository `crack-zero-chess`.
4. Render akan membaca `render.yaml`. Pilih plan **Free** jika tersedia.
5. Jalankan deploy dan tunggu sampai selesai.
6. Salin URL layanan, bentuknya kira-kira `https://crack-zero-chess-api.onrender.com`.
7. Tes URL itu dengan membukanya. Jika berhasil, akan tampil JSON berisi `"status":"online"`.

## 4. Sambungkan frontend ke backend
1. Di GitHub, buka `frontend/config.js`.
2. Tekan Edit.
3. Ganti `https://GANTI-DENGAN-URL-RENDER.onrender.com` dengan URL Render yang kamu salin. Jangan tambahkan garis miring di akhir.
4. Simpan perubahan (Commit changes).

## 5. Deploy frontend di Netlify
1. Buka https://app.netlify.com/
2. Pilih **Add new site** → **Import an existing project**.
3. Hubungkan GitHub dan pilih repository `crack-zero-chess`.
4. Netlify membaca `netlify.toml`; folder publish adalah `frontend`.
5. Deploy. URL Netlify akan berbentuk `https://nama-acak.netlify.app`.

## 6. Tes
- Buka URL Netlify.
- Tekan **Main lawan AI**.
- Untuk main online, satu pemain tekan **Buat room online**, bagikan kode room, pemain kedua masukkan kode itu lalu tekan **Gabung room**.

## Catatan penting
- Render free dapat tidur saat tidak aktif, jadi koneksi pertama mungkin perlu menunggu server bangun.
- Room multiplayer disimpan di memori server. Jika server restart atau tidur, room yang sedang berjalan bisa hilang.
- Backend memakai satu worker supaya data room tetap konsisten.
- Untuk membatasi akses CORS setelah situs Netlify aktif, buka Render → Environment → ubah `FRONTEND_ORIGIN` menjadi URL Netlify kamu, misalnya `https://nama-situs.netlify.app`, lalu deploy ulang.
- Jangan bagikan akses akun GitHub/Netlify/Render atau password ke orang lain.
