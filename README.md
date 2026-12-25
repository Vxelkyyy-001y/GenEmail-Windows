# MailGen Manager

Aplikasi desktop Windows berbasis Python dengan dashboard Clean White.

## Fitur

- Dashboard ringkasan data lokal.
- Generator nama acak.
- Generator kandidat alamat Gmail (tidak memeriksa ketersediaan alamat).
- Generator password.
- Kolom tanggal lahir/TTL yang diisi manual berdasarkan data sebenarnya.
- Penyimpanan lokal SQLite.
- Password dienkripsi menggunakan vault master password.
- Email Manager untuk melihat, menyalin, dan menghapus catatan.
- Notes dan ekspor TXT bernomor.
- Tombol untuk membuka halaman pendaftaran Google secara manual.

## Menjalankan di Windows

1. Instal Python 3 dan aktifkan **Add Python to PATH**.
2. Download atau clone repository ini.
3. Jalankan `run.bat`.
4. Saat pertama kali dibuka, buat master password minimal 10 karakter.

Alternatif melalui terminal:

```powershell
py -3 -m pip install -r requirements.txt
py -3 main.py
```

## Build EXE

Jalankan `build_exe.bat`. Hasil build akan berada di `dist/MailGenManager.exe`.

GitHub Actions juga membangun EXE Windows secara otomatis saat ada push ke branch `main` atau saat workflow dijalankan manual. File EXE tersedia sebagai artifact pada halaman Actions.

## Lokasi data

Data tersimpan secara lokal di `%LOCALAPPDATA%\\MailGenManager`.

## Catatan keamanan dan penggunaan

- Alamat yang dihasilkan hanya **kandidat email**. Aplikasi tidak membuat, mengklaim, atau memverifikasi akun Gmail.
- Pendaftaran dan verifikasi akun harus dilakukan sendiri melalui halaman resmi Google menggunakan informasi yang benar.
- Password tersimpan terenkripsi di database lokal. Ekspor TXT berisi password dalam bentuk teks biasa; simpan file tersebut dengan aman.
- Jangan memasukkan password akun yang sudah digunakan ulang dari layanan lain.
- Jangan mengunggah database, file vault, API key, token, atau data pribadi ke repository publik.
