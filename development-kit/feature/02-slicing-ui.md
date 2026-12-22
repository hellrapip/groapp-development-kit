# Slicing UI

**PRD disepakati:** …  
**Handoff WSDEV:** [01-wsdev.md](01-wsdev.md#handoff-ke-slicing-ui)  
**Prototype PO (intent desain):** URL dan route per slice bila tersedia …  
**Source/preview implementasi FE:** branch/commit, route, atau tautan …  
**Repo FE:** …

Gunakan `$groapp-ui-slicing` dengan `ui-slicing-lead` dari root workspace. Berikan PRD yang disepakati, file WSDEV, dan desain layar bila ada.

**Workspace:** Fase 2 tidak mewajibkan worktree. Kerjakan slicing di workspace aktif dan implementasi UI pada checkout biasa repo FE pemilik dengan branch yang ditetapkan. Jangan membuat worktree khusus hanya untuk fase 2; pertahankan perubahan lokal yang sudah ada.

Susun slice berdasarkan aksi yang bisa diperagakan ke PO. Contohnya “user melihat daftar” dan “user menyimpan perubahan”. Catat komponen yang bisa dipakai ulang di dalam slice yang memakai komponen tersebut.

Ambil requirement dan kriteria penerimaan dari handoff WSDEV. Untuk slice yang masih menunggu keputusan, catat ID blocker dan dampaknya di kolom urutan.

| Slice | Requirement | Layar / aksi user | Data & API | Role / scope | Kriteria penerimaan | Urutan / status |
|---|---|---|---|---|---|---|---|
| UI-01 | REQ-01 | … | API existing atau kebutuhan data … | … | Jika … ketika … maka … | Siap / Draft / Terhalang … |

## Komponen PXS Lib

Ambil komponen UI dari `@pxs/lib`. Gunakan tools MCP `pxs` untuk mencari dokumentasi, API, props/variant, dan contoh pemakaian. Verifikasi versi package, export, dan penggunaan aktual lewat CBM serta source repo FE pemilik; catat bukti MCP terpisah dari bukti package/source. Komposisi halaman dan perilaku fitur dirakit di aplikasi dengan komponen tersebut. Jika MCP tidak tersedia atau tidak memberi jawaban, catat keterbatasannya dan lanjutkan dari CBM/source tanpa menebak API. Jika PXS Lib belum menyediakan komponen atau perilaku yang diperlukan, catat gap dan teruskan ke maintainer PXS.

| Slice | Komponen atau pola | Bukti MCP PXS | Package / bukti file | Keputusan | Gap yang perlu ditangani |
|---|---|---|---|---|---|
| UI-01 | … | Tool/rujukan MCP atau N/A + alasan | Versi package, export, source … | Pakai komponen PXS / Komposisi komponen PXS / Gap PXS | … |

## Detail per slice

- **Trigger dan navigasi:** entry point, aksi, dan tujuan setelah berhasil.
- **State UI:** initial, loading, success, empty, validation error, error jaringan, forbidden. Pilih yang berlaku.
- **Input dan output:** nilai awal, format, validasi, data yang tampil, refresh/cache setelah mutation.
- **Izin dan scope:** kapan aksi terlihat, kapan boleh dijalankan, company/workspace/location yang aktif.
- **Dependensi:** komponen existing, desain, API, atau data uji. Catat yang masih draft.

## Handoff ke database, spec, dan API

Untuk tiap slice data-bearing, catat prototype PO/route sebagai intent dan source FE/route sebagai bukti implementasi dalam kolom terpisah. Jika source atau API belum siap, tetap handoff slice yang berbasis PRD/prototype dengan status implementasi/API pending; prototype tidak membuktikan persistence, permission enforcement, atau behavior API. BE/DDL dapat mulai dari bukti yang tersedia, lalu cocokkan ulang saat source tiba.

| Slice / requirement | Prototype PO dan route (intent) | Source FE dan route (implementasi) | Status API | Data yang dibaca, diubah, atau disimpan | Kontrak existing atau gap API | Blocker dan dampak estimasi |
|---|---|---|---|---|---|---|
| UI-01 / REQ-01 | … | … | API existing / Menunggu API / N/A | … | … | … |

- [ ] Setiap slice punya requirement, aksi user, dan hasil yang bisa diperiksa.
- [ ] Pemakaian komponen PXS Lib memiliki bukti MCP dan package/source; bila MCP tidak tersedia, keterbatasan serta fallback dicatat. Gap yang ditemukan dicatat.
- [ ] Slice data-bearing memisahkan referensi prototype PO dari source/preview FE. Jika source belum ada, prototype dapat menjadi konteks desain; status implementasi tetap pending.
- [ ] Kebutuhan data dan gap API yang masih perlu dirancang terbawa ke fase berikutnya.
