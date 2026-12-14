# Materi Google Play — Petualang Air

Semua yang diperlukan untuk mengisi Play Console, untuk versi 1.2.0 (`versionCode` 10200, `studio.syubadubin.petualangair`).

| Kebutuhan Play Console | Berkas | Spesifikasi |
| --- | --- | --- |
| App bundle | `android/app/build/outputs/bundle/release/app-release.aab` (hasil build, tidak di-commit) | AAB bertanda tangan upload key, target API 36, min API 26 |
| Ikon aplikasi | [graphics/icon-512.png](graphics/icon-512.png) | 512×512 PNG 32-bit, < 1 MB |
| Feature graphic | [graphics/feature-graphic-1024x500.png](graphics/feature-graphic-1024x500.png) | 1024×500 PNG tanpa alpha |
| Screenshot ponsel | [graphics/screenshots/phone](graphics/screenshots/phone) | 8 × 1920×1080 (16:9), tata letak ponsel (420 dpi) |
| Screenshot tablet 7" | [graphics/screenshots/tablet-7](graphics/screenshots/tablet-7) | 8 × 1920×1080, 320 dpi |
| Screenshot tablet 10" | [graphics/screenshots/tablet-10](graphics/screenshots/tablet-10) | 8 × 1920×1080, 280 dpi |
| Teks listing | [listing/id-ID.md](listing/id-ID.md) (default), [listing/en-US.md](listing/en-US.md) | Nama ≤ 30, deskripsi singkat ≤ 80, lengkap ≤ 4000, catatan rilis ≤ 500 karakter |
| Kebijakan privasi | [privacy-policy.html](privacy-policy.html) | Harus dipublikasikan di URL publik (lihat di bawah) |
| Data safety, rating konten, deklarasi | [data-safety-and-rating.md](data-safety-and-rating.md) | Jawaban formulir *App content* |

Screenshot diambil dari game yang berjalan di perangkat Android (Huawei MatePad, `adb screencap`) dengan save QA pertengahan kampanye, bukan mockup. Ikon dan feature graphic dirender di Blender dari model game sendiri (Bang Jopi, rakit bambu, dayung) lalu disusun dengan judul bergaya menu utama.

## Langkah di Play Console

1. **Buat aplikasi**: nama *Petualang Air*, bahasa default *Indonesia – id-ID*, jenis **Game**, **Gratis**. Centang deklarasi kebijakan developer dan hukum ekspor AS.
2. **Penandatanganan**: biarkan **Play App Signing** aktif (Google membuat kunci aplikasi). Upload key Syubadubin Studios ada di `%USERPROFILE%\.petualang-air\` (`upload-keystore.jks` + `keystore.properties`). **Cadangkan kedua berkas itu ke tempat aman** (password manager / penyimpanan terenkripsi); jika hilang, upload key dapat di-reset melalui dukungan Play, tetapi rilis tertunda.
3. **Kebijakan privasi**: publikasikan `privacy-policy.html` di URL publik, misalnya GitHub Pages repositori (`https://syubadubinstudios.github.io/Petualang.Air/play-store/privacy-policy.html` bila Pages diaktifkan dari folder `docs/`), lalu isi URL-nya di *App content → Privacy policy* dan di *Store listing*.
4. **App content**: isi sesuai [data-safety-and-rating.md](data-safety-and-rating.md): tanpa iklan, tanpa pengumpulan data, akses penuh tanpa login, kuesioner IARC (hasil yang diharapkan: 3+/Semua Umur).
5. **Target audiens**: keputusan penerbit. Game cocok untuk semua umur dan tidak memuat iklan atau data, sehingga memenuhi syarat Families jika memilih rentang usia di bawah 13 tahun; konsekuensinya, listing ditinjau dengan kebijakan Families. Memilih **13+** memperpendek peninjauan tetapi membuat game tidak ditawarkan kepada anak.
6. **Kategori & kontak**: kategori **Game → Petualangan** (alternatif: Kasual), tag *Eksplorasi*, *Offline*, *Santai*. Email kontak wajib diisi di *Store settings*; situs web: `https://github.com/SyubadubinStudios/Petualang.Air`.
7. **Store listing**: salin teks dari `listing/id-ID.md`, tambah terjemahan `en-US`, unggah ikon, feature graphic, dan ketiga set screenshot.
8. **Pengujian**: unggah AAB ke **Internal testing** dahulu. Akun developer pribadi yang dibuat setelah November 2023 wajib menjalankan **Closed testing dengan minimal 12 penguji selama 14 hari berturut-turut** sebelum dapat mengajukan akses Production.
9. **Production**: buat rilis dari AAB yang sama, salin catatan rilis dari listing, pilih negara (minimal Indonesia), lalu kirim untuk ditinjau.

## Membuat ulang materi

```powershell
# AAB + APK rilis (butuh android/keystore.properties atau variabel PETUALANG_*)
cd android; ./gradlew bundleRelease assembleRelease lintRelease; cd ..

# Ikon adaptif, ikon Play, feature graphic (Blender 5.2 + Pillow)
blender --background --python tools/build_icon.py -- artifacts/icon
python tools/build_store_art.py artifacts/icon

# Screenshot (build debug terpasang, perangkat terhubung USB)
python tools/capture_android_store.py docs/play-store/graphics/screenshots/phone --density 420
python tools/capture_android_store.py docs/play-store/graphics/screenshots/tablet-7 --density 320
python tools/capture_android_store.py docs/play-store/graphics/screenshots/tablet-10 --density 280
```

Naikkan `<Version>` di `PetualangAir.Web/PetualangAir.Web.csproj` untuk setiap rilis; `versionCode` mengikutinya otomatis.
