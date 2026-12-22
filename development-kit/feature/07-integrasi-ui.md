# Integrasi UI ke API

**Repo dan branch UI:** …  
**Base URL / environment:** …  
**Referensi slice:** [02-slicing-ui.md](02-slicing-ui.md)  
**Versi kontrak dan PR API:** [04-api-contract.md](04-api-contract.md) / …  
**Handoff API:** [06-implementasi-api.md](06-implementasi-api.md#handoff-ke-integrasi-ui)  
**Skenario data uji:** …

Persiapan client dan mapping dapat dimulai selama BE mengerjakan API. Gunakan kontrak fase 4 yang disepakati dan sumber OpenAPI yang sesuai untuk sinkronisasi client. Catat dependensi yang belum siap per aksi.

## Sinkronisasi client FE

**Repo pemilik client dan branch:** …  
**Sumber Apidog (proyek, branch, revisi):** …  
**Hasil sync atau bukti output sudah sesuai:** …  
**Operasi/tipe yang diverifikasi dan versi client yang dipakai aplikasi:** …

- [ ] Cek repo pemilik client melalui import FE dan `package.json`. `lib-groapp-web-frontend` dan `fe-groapp-accounting-web` menyediakan `npm run api:sync`. Jika aplikasi mengambil client dari `@groapp/lib`, pakai alur konsumsi library yang berlaku di repo aplikasi.
- [ ] Cocokkan sumber Apidog dengan kontrak fase 4. Jalankan `npm run api:sync` dari root repo pemilik jika sumber atau transformer berubah, atau output belum tersedia atau tertinggal. Jika output sudah sesuai, catat bukti yang diperiksa.
- [ ] Periksa diff snapshot OpenAPI di `docs/openapi/generated/` serta operasi, tipe, dan export Orval di `src/core/api/generated/`. Jika endpoint hilang atau berbeda, selesaikan mismatch pada sumber kontrak atau konfigurasi generator. Gunakan output generator untuk integrasi.

## Hubungkan dan verifikasi UI

- [ ] Cocokkan environment, versi kontrak dan status `API terverifikasi` pada handoff untuk semua endpoint yang dibutuhkan satu aksi. Uji aksi yang sudah siap dan catat yang masih menunggu endpoint.
- [ ] Telusuri route, state/query, adapter, dan caller lewat CBM serta source. Hubungkan UI hasil fase 2 ke generated client melalui alur repo. Cek path gateway, autentikasi, header scope, dan tipe payload.
- [ ] Jika task mengubah atau memverifikasi komponen PXS, gunakan MCP `pxs` untuk API/props dan contoh, cocokkan dengan versi package, export, dan source di repo FE, lalu catat kedua jenis bukti terpisah. Jika MCP tidak tersedia, catat keterbatasannya dan fallback yang digunakan.
- [ ] Cocokkan mapping request/response dengan kontrak, termasuk default, nullable, pagination, dan error code.
- [ ] Jalankan pemeriksaan FE yang relevan dan catat hasilnya. Untuk debugging, cek request/response di browser Network dan cocokkan dengan log service bila tersedia. Gunakan ID request/job pada bukti jika relevan.
- [ ] Verifikasi state yang relevan dengan API asli: loading, sukses, empty, validasi, akses ditolak, gagal jaringan, atau job asinkron.
- [ ] Verifikasi perubahan data setelah save, navigasi, reload, dan refresh cache sesuai acceptance criteria.
- [ ] Catat bukti dan tautkan PR, migration, kontrak, serta issue. Jika ada selisih antara UI dan API, catat langkah reproduksi dan siapa yang memperbaiki.

| Requirement / slice / API terkait | Status client | Data dan langkah reproduksi | Ekspektasi UI dan API | Hasil / bukti / blocker |
|---|---|---|---|---|
| REQ-01 / UI-01 / API-01 … | Tersinkron / terhalang / belum dijalankan | … | … | Lulus dengan API asli / gagal / menunggu endpoint … |

**Handoff untuk demo/review:** tautkan rekaman atau screenshot, sebutkan urutan rollout per repo, dan catat kriteria penerimaan yang masih terbuka.
