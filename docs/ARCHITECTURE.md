# Arsitektur dan kontribusi

## Pembagian tanggung jawab

```mermaid
flowchart LR
    W[WPF / WebView2] --> B[Blazor HUD dan menu]
    B <--> S[GameStateService]
    S --> J[save.json versi 2]
    B <-->|Event permainan| E[Three.js engine]
    E --> R[Grafis dan animasi]
    E --> I[Keyboard / Gamepad]
    E --> A[Audio dan soundtrack]
    E --> D[Dunia bioma dan cuaca]
```

Di Windows, WPF menangani jendela dan penyimpanan saat penutupan. Di Linux/macOS, UI Razor dan `GameStateService` yang sama dikompilasi sebagai Blazor WebAssembly (`PetualangAir.Web`) dan dijalankan dalam Electron (`desktop/`); lihat bagian [Host Linux dan macOS](#host-linux-dan-macos). Blazor mengelola UI dan aturan domain C#. Engine JS menjalankan simulasi/render loop lokal; C# menerima event koleksi, tabrakan, pergantian dermaga, telemetry satu detik, dan stamina setiap 300 ms. Interop tidak dipanggil untuk setiap vertex atau frame.

## Modul utama

| Lokasi | Tanggung jawab |
| --- | --- |
| `Services/GameStateService.cs` | Katalog 12 misi, ekonomi, inventaris, reputasi, unlock, options, migrasi, save |
| `Components/GamePage.razor` | Menu utama, HUD, pasar, jurnal, options, credits, interop |
| `wwwroot/js/petualangEngine.js` | Simulasi, buoyancy, animasi, kamera, lifecycle |
| `world.js`, `nature.js` | Bioma, GLB, rintangan, koleksi, vegetasi |
| `graphics.js` | Water reflection, PBR environment, post-processing, preset |
| `sky.js`, `cloudField.js` | Kubah langit bergerak: gradien per bioma/cuaca, dua lapis awan tertiup angin, matahari/bulan, bintang |
| `weather.js`, `weatherRules.js` | Partikel dan aturan fase cuaca |
| `input.js`, `touch.js` | Keyboard, deadzone, pemetaan gamepad, navigasi menu, stik virtual dan tombol turbo layar sentuh |
| `audio.js` | Web Audio buses, soundtrack, efek, crossfade |
| `tools/` | Pembuat aset/musik, uji runtime, pembuat installer |
| `Services/IAppShell.cs` | Operasi jendela (keluar, layar penuh, label edisi) yang disediakan tiap host |
| `PetualangAir.Web/` | Host Blazor WebAssembly: `Program.cs`, `BrowserShell`, `SaveMirror`, `index.html`, `shell.js` |
| `desktop/` | Host Electron: `main.cjs`, `preload.cjs`, uji asap, konfigurasi electron-builder |
| `android/` | Host Android: proyek Gradle, `MainActivity` (WebView), `AndroidHost` (save), `GameAssetHandler` (aset APK) |

## Aturan penting

- Harga, bahan barter, syarat dermaga, reward sekali, dan unlock divalidasi di C#.
- Counter misi dipisahkan dari stok inventaris: penjualan tidak mengurangi progres.
- Progres ditulis ke file sementara lalu diganti atomik. Save versi awal dimigrasikan tanpa mencabut bioma yang telah dikunjungi.
- Kegagalan membuat cadangan menghentikan reset ekspedisi. Reset tidak menghapus options.
- Event JS diserialkan melalui antrean. Event koleksi dengan bioma yang sudah tidak aktif diabaikan.
- Render target, geometry, material, listener, audio context, dan referensi interop dibersihkan saat lifecycle berakhir.

## Host Linux dan macOS

`PetualangAir.Web` tidak menyalin kode: komponen Razor dan `Services/` ditautkan dari `PetualangAir.Wpf`, sedangkan engine JS, CSS, model, audio, dan Three.js disalin dari `PetualangAir.Wpf/wwwroot` saat publish. Hanya `index.html` yang berbeda (memuat `blazor.webassembly.js` dan `shell.js`).

- Komponen tidak boleh memanggil API WPF secara langsung. Operasi jendela melewati `IAppShell` (`WpfShell` di Windows, `BrowserShell` di WebAssembly).
- File I/O WebAssembly berada di memori. `SaveMirror` memuat save dari host sebelum `GameStateService` dibuat, lalu menulis kembali `save.json` dan `save.json.previous` setiap kali isinya berubah. `GameStateService` sendiri tidak diubah.
- Electron menyajikan hasil publish dari origin privat `app://petualang` (tanpa port HTTP lokal) dan menulis save secara atomik ke `<appData>/PetualangAir/save.json`, format yang sama dengan Windows. Halaman berjalan dengan `contextIsolation` dan `sandbox`; preload hanya membuka baca/tulis dua file save, keluar, dan layar penuh.
- Electron dipilih karena membawa Chromium yang sama dengan WebView2, sehingga WebGL2, Web Audio, dan Gamepad API berperilaku seragam. Host berbasis WebView sistem (WebKitGTK/WKWebView) tidak dipakai karena dukungan WebGL2 dan decoding Ogg-nya bervariasi antar distribusi.

## Host Android

`android/` adalah proyek Gradle (Java, tanpa Kotlin) yang membungkus hasil publish `PetualangAir.Web` yang sama dengan Electron. Task `publishWebAssets` menjalankan `dotnet publish` lalu menempatkan `wwwroot` ke `assets/wwwroot` di APK.

- `MainActivity` memuat game dari origin privat `https://appassets.androidplatform.net` melalui `WebViewAssetLoader` (tanpa jaringan dan tanpa port lokal). Permintaan ke origin lain ditolak; tautan https dibuka di browser. Aplikasi tidak meminta izin `INTERNET`.
- `GameAssetHandler` memberi MIME eksplisit (WebAssembly harus `application/wasm`). Samakan daftarnya dengan `contentTypes` di `desktop/main.cjs` saat menambah jenis aset. aapt secara bawaan membuang folder berawalan `_`; `ignoreAssetsPattern` di `app/build.gradle.kts` menjaga `_framework`.
- `AndroidHost` tersedia sebagai `window.petualangAndroid`; `shell.js` menyesuaikannya ke bentuk `petualangHost` milik Electron. Save ditulis atomik (`AtomicFile`) ke `files/PetualangAir/save.json` dan ikut Cadangan Android (`data_extraction_rules.xml`).
- Tombol Kembali memanggil `petualangShell.back()`: di menu utama aplikasi ke latar belakang, selain itu berperilaku seperti Escape.
- Save baru di Android memakai preset sesuai GPU (`petualangShell.defaultQuality`: Low untuk GPU kelas pemula seperti Mali-G51, Medium untuk GPU lebih kuat) dan volume 70%; save lama tidak diubah. Audio mendapat penguatan +9,5 dB dengan limiter (`audioBoost`) karena speaker ponsel/tablet kecil.
- Layar sentuh: stik virtual dan tombol TURBO muncul setelah sentuhan pertama (langsung di Android) dan tersembunyi saat menu terbuka; kamera tetap memakai geser/cubit milik OrbitControls. Kelas `touch-mode` menyembunyikan petunjuk keyboard (`kbd`, `.key-hint`).
- Orientasi dikunci lanskap. Android 16+ mengabaikan kunci orientasi di layar besar, kecuali untuk aplikasi `appCategory="game"` seperti ini.

## Pengembangan

Gunakan indentasi empat spasi, PascalCase untuk C#, camelCase untuk JavaScript, dan kebab-case untuk CSS. Pertahankan nama domain Indonesia. Jangan commit `.mcp.json`, `.claude/`, save pribadi, hasil build, atau cache WebView2. Panduan awal repositori di `AGENTS.md` dipertahankan; struktur aktual dijelaskan di dokumen ini.

Dependensi Three.js dipatok pada 0.170.0 dan dibundel lokal. `Water.js` mempunyai modifikasi lokal kecil untuk membebaskan reflection render target. Lisensi aslinya tetap disertakan.
