# API payload contract

**PRD disepakati:** …  
**Bukti consumer UI dan status API:** [02-slicing-ui.md](02-slicing-ui.md#handoff-ke-database-spec-dan-api) · prototype PO (intent) … · source FE (mapping aktual) …  
**Keputusan data yang tersedia:** [03-database.md](03-database.md#handoff-ke-api-contract-dan-spesifikasi-plan)  
**Ringkasan versi dan status kontrak:** …

Gunakan `$groapp-api-contract` dengan `api-contract-lead` untuk fase 4, paralel dengan desain database fase 3. Susun kontrak dari PRD, bukti UI, route/DTO dan aturan izin service pemilik, serta keputusan fase 3 yang tersedia. Gunakan prototype PO untuk memahami intent layar. Verifikasi route dan payload pada backend serta mapping consumer pada source FE bila tersedia.

## Aturan dan pemeriksaan per service

Isi saat service pemilik dan path yang terdampak diketahui. Catat satu entri per service yang dirujuk oleh API terkait dan rincikan hasil tiap pemeriksaan. Jika aturan bertentangan, catat keputusan atau blocker. Gunakan status `Lulus`, `Gagal`, `Belum dijalankan`, atau `N/A` beserta bukti atau alasan.

| Repo pemilik / API terkait | Sumber aturan dan keputusan | Format dan lokasi artefak kanonis | Pemeriksaan wajib fase 4 | Hasil dan bukti / blocker |
|---|---|---|---|---|
| … / API-01 | Tautan SOP, constitution, atau kontrak dan source yang dirujuk … | … | … | … |

## Pemetaan aksi UI ke API

| API / REQ / UI | Aksi dan consumer | Method / path gateway | Service / route internal | Bukti existing | Keputusan |
|---|---|---|---|---|---|
| API-01 / REQ-01 / UI-01 | … | … | … | … | Reuse / baru / perubahan kompatibel / breaking / tidak perlu API |

## Salin bagian ini per endpoint

Tautkan bagian artefak kanonis yang sudah memuat detail berikut. Isi rincian yang belum tersedia atau mapping yang khusus untuk fitur ini.

**API ID, aksi user, dan service owner:** …  
**Auth, izin, serta scope:** bearer token bila diperlukan, permission, header company/workspace/location sesuai route, dan aturan kepemilikan resource.  
**Semantik field:** field tidak dikirim, `null`, string kosong, default, enum, format UUID/tanggal/angka, serta batas panjang atau jumlah.

| Lokasi | Field | Tipe / contoh | Wajib | Validasi atau default |
|---|---|---|---|---|
| path / query / header / body | … | … | Ya/Tidak | … |

### Contoh request dan respons

Tautkan atau tulis contoh request utuh yang bisa direplay di env dev, respons sukses sesuai envelope service, dan respons error yang relevan. Sertakan status HTTP, field pagination bila ada, serta state atau aksi FE untuk kasus error. Gunakan nilai contoh tanpa token atau kredensial.

| Kondisi | HTTP status | Error code dan contoh body | State atau aksi FE |
|---|---|---|---|
| … | … | … | … |

- **List jika relevan:** filter, sort, limit, cursor, dan kondisi halaman kosong.
- **Mutation jika relevan:** perubahan data, invalidasi cache, audit, idempotensi, dan efek pada entitas lain.
- **Async jika relevan:** respons penerimaan, ID job, endpoint status, state terminal, dan lokasi hasil.
- **Kompatibilitas:** dampak pada caller yang sudah memakai kontrak. Tautkan kontrak existing jika relevan.

## Handoff ke implementasi API

Gunakan versi yang sama untuk task BE dan persiapan FE. Tautkan lokasi OpenAPI atau Apidog bila sudah tersedia untuk sinkronisasi client. Catat status berdasarkan gate kesiapan di skill dan teruskan hanya bagian yang `Disepakati` sebagai kontrak final ke plan fase 5. Rekonsiliasikan task dan estimasi dengan keputusan fase 3 serta versi kontrak. Catat kasus verifikasi runtime dan hasil yang diharapkan untuk fase 6. Simpan bukti pemeriksaan kontrak fase 4 pada tabel service di atas.

| API / slice dan task BE serta FE | Versi, sumber kontrak, dan konfirmasi DEV | Prasyarat schema atau service | Kasus verifikasi dan hasil yang diharapkan | Status / blocker |
|---|---|---|---|---|
| API-01 / UI-01 / TASK-02 BE / TASK-03 FE | … | DB-… / … | … | Draft / Disepakati · … |

- [ ] Setiap payload, respons sukses, dan error penting punya contoh konkret.
- [ ] Semua aksi UI dipetakan ke endpoint atau diberi alasan jika tidak butuh API.
- [ ] Setiap endpoint atau slice yang `Disepakati` punya aturan dan artefak kanonis yang tercatat, hasil pemeriksaan fase 4 yang lulus atau `N/A` dengan alasan, serta konfirmasi versi dari DEV. Keputusan dan konflik aturan yang memengaruhi kontrak sudah selesai.
- [ ] Endpoint atau slice yang masih `Draft` mencantumkan blocker yang spesifik. Pekerjaan independen yang siap bisa diteruskan.
