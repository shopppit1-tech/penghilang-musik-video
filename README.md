# Penghilang Musik Video

Web app untuk memisahkan vokal/narasi dari musik latar menggunakan model AI Demucs, lalu menggabungkan audio vokal dengan video asli.

Aplikasi ini melakukan pemrosesan nyata di server: FFmpeg mengekstrak audio, Demucs memisahkan stem vokal, lalu FFmpeg mengganti audio video dengan hasil vokal. Tidak ada keluaran video simulasi.

## Status layanan

Repo publik tersedia di [GitHub](https://github.com/shopppit1-tech/penghilang-musik-video). Kode PWA dan backend telah disiapkan untuk Cloudflare Workers + Containers, tetapi backend Cloudflare belum diaktifkan atau dipublikasikan. Membuat repo atau meng-host halaman statis saja tidak membuat endpoint `/process` berfungsi.

## Pemrosesan dan batas file

FastAPI menerima video, FFmpeg mengekstrak audio, Demucs memisahkan stem vokal, lalu FFmpeg menggabungkan vokal dengan video asli. Unggahan dibatasi 90 MB. File kerja sementara dihapus setelah hasil selesai dikirim atau bila pemrosesan gagal. Model AI biasanya perlu diunduh pada pemrosesan pertama.

PWA menyimpan antarmuka dasar agar dapat dibuka kembali saat offline. Unggah dan pemisahan video tetap membutuhkan internet serta backend yang aktif. Video dan hasilnya tidak dimasukkan ke cache offline. Pemisahan AI tidak selalu sempurna, terutama jika narasi dan musik saling menutupi.

## Deploy ke Cloudflare

Konfigurasi memakai Worker Static Assets untuk halaman PWA, lalu meneruskan `/process` ke FastAPI dalam Container. Container berjalan sebagai `standard-3` (2 vCPU, RAM 8 GiB, disk 16 GB) dan tidur otomatis setelah 10 menit tanpa aktivitas. Akses internet Container diaktifkan agar Demucs dapat mengunduh modelnya.

**Ini bukan deploy gratis.** Cloudflare Containers memerlukan paket Workers Paid seharga dasar US$5/bulan. Paket itu mencakup 25 GiB-jam memori dan 375 menit-vCPU Container per bulan; pemakaian di atas kuota dikenai biaya tambahan. Biaya Container dihitung saat instance aktif, dan biaya dapat melampaui biaya dasar. Lihat [harga Containers Cloudflare](https://developers.cloudflare.com/containers/platform/pricing/) dan [batas Workers](https://developers.cloudflare.com/workers/platform/limits/). Atur Workers spending limit di akun sebelum membuka endpoint publik; batas tersebut dapat menolak invokasi baru ketika ambang tercapai.

Untuk menyiapkan build otomatis dari GitHub, hubungkan repo ini melalui **Workers & Pages → Create application → GitHub** di Dashboard Cloudflare, pilih branch `main`, lalu gunakan build command `npm ci && npm run build` dan deploy command `npx wrangler deploy`. Deploy command tersebut diperlukan agar Cloudflare memperbarui image Container, bukan hanya Worker. Ikuti instruksi Dashboard untuk otorisasi GitHub dan aktifkan Workers Paid terlebih dahulu. Setelah deployment berhasil, uji halaman PWA lalu proses satu video nyata sebelum menyatakan layanan live. Endpoint `/health` hanya dipakai sebagai readiness probe internal Container. Build Container membutuhkan Docker-compatible build environment; mesin sandbox lokal yang dipakai untuk pengembangan ini tidak menjalankan Docker daemon.

Batas 90 MB berada di bawah maksimum request body 100 MB pada domain Free/Pro Cloudflare. Konfigurasi membatasi pemrosesan ke satu Container sekaligus dan menerapkan rate limit ringan per alamat IP; rate limit Cloudflare bersifat perkiraan dan bukan jaminan batas biaya. Layanan tanpa login berarti siapa pun dapat mengakses endpoint publik setelah deployment. File video dikirim ke server; jangan unggah video pribadi/sensitif ke layanan yang tidak Anda kendalikan.

## Jalankan di komputer (Python 3.10)
Pastikan FFmpeg sudah terpasang dan tersedia di PATH.

```bash
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```
Buka http://127.0.0.1:8000. Browser mendukung service worker pada `localhost`; untuk instalasi pada perangkat lain gunakan HTTPS.

## Jalankan dengan Docker

```bash
docker build -t penghilang-musik-video .
docker run --rm -p 7860:7860 penghilang-musik-video
```

Buka http://localhost:7860. Pemrosesan pertama dapat lama karena Demucs perlu mengunduh model AI.

## Instal PWA

Setelah server dipublikasikan melalui HTTPS, buka alamatnya dengan browser yang mendukung PWA. Gunakan tombol **Instal aplikasi** jika tersedia, atau menu browser **Instal aplikasi / Tambahkan ke layar utama**. Di iOS/iPadOS, buka melalui Safari lalu pilih **Bagikan → Tambahkan ke Layar Utama**. Service worker men-cache halaman dan ikon dasar; endpoint `/process` tidak pernah di-cache.
