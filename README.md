# Penghilang Musik Video

Web app untuk memisahkan vokal/narasi dari musik latar menggunakan model AI Demucs, lalu menggabungkan audio vokal dengan video asli.

Aplikasi ini melakukan pemrosesan nyata di server: FFmpeg mengekstrak audio, Demucs memisahkan stem vokal, lalu FFmpeg mengganti audio video dengan hasil vokal. Tidak ada keluaran video simulasi.

## Penting
- **GitHub hanya menyimpan kode.** Agar dapat diakses dan dipasang sebagai PWA, deploy aplikasi ini ke server yang menyediakan HTTPS serta menjalankan Python, FFmpeg, dan Demucs.
- PWA menyimpan antarmuka dasar agar dapat dibuka kembali saat offline. Pengunggahan dan pemisahan video tetap membutuhkan internet dan backend yang hidup; file video dan hasilnya tidak dimasukkan ke cache offline.
- Pemisahan AI tidak selalu sempurna, terutama jika narasi dan musik saling menutupi.
- File video dikirim ke dan diproses di server. Jangan unggah video pribadi/sensitif ke server yang tidak Anda kendalikan.
- Model Demucs dapat membutuhkan RAM/CPU besar; GPU akan mempercepat proses. Hosting gratis mungkin punya batas waktu, memori, dan ukuran upload.
- Versi ini belum mempunyai login, kuota, atau batas ukuran upload. Terapkan kontrol tersebut sebelum membuka layanan untuk umum.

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
