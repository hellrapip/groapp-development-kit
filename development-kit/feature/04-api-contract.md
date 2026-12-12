# API payload contract

**PRD disepakati:** …<br>
**Bukti consumer UI dan status API:** [02-slicing-ui.md](02-slicing-ui.md#handoff-ke-database-spec-dan-api) · prototype PO (intent) … · source FE (mapping aktual) …<br>
**Keputusan data yang tersedia:** [03-database.md](03-database.md#handoff-ke-api-contract-dan-spesifikasi-plan)<br>
**Versi dan status kontrak:** draft / disepakati …<br>
**Lokasi kontrak rujukan dan DEV yang mengonfirmasi versi:** …

Gunakan `$groapp-api-contract` dengan `api-contract-lead` untuk fase 4, paralel dengan desain database fase 3. Susun kontrak dari PRD, bukti UI, route/DTO dan aturan izin service pemilik, serta keputusan fase 3 yang tersedia. Gunakan prototype PO untuk memahami intent layar; verifikasi route/payload pada backend dan mapping consumer pada source FE bila tersedia. Jika desain database atau perilaku consumer belum pasti, tandai hanya detail terdampak sebagai draft sementara kontrak untuk kebutuhan stabil dapat berlanjut. Rekonsiliasikan hasil kontrak bersama handoff fase 3 untuk plan fase 5.

| API / REQ / UI | Aksi dan consumer | Method / path gateway | Service / route internal | Bukti existing | Keputusan |
|---|---|---|---|---|---|
| API-01 / REQ-01 / UI-01 | … | … | … | … | Reuse / baru / perubahan kompatibel / breaking / tidak perlu API |

## Salin bagian ini per endpoint

**API ID, aksi user, dan service owner:** …<br>
**Auth, izin, serta scope:** bearer token bila diperlukan, permission, header company/workspace/location sesuai route, dan aturan kepemilikan resource.<br>
**Semantik field:** field tidak dikirim, `null`, string kosong, default, enum, format UUID/tanggal/angka, serta batas panjang atau jumlah.

| Lokasi | Field | Tipe / contoh | Wajib | Validasi atau default |
|---|---|---|---|---|
| path / query / header / body | … | … | Ya/Tidak | … |

### Contoh request dan respons

Salin satu request utuh yang bisa direplay di env dev. Tulis JSON sukses sesuai envelope service yang dipakai, termasuk status HTTP dan field pagination jika relevan. Gunakan nilai contoh tanpa token atau kredensial.

~~~json
{
  "code": "success",
  "message": "<pesan sesuai kontrak>",
  "data": {}
}
~~~

| Kondisi | HTTP status | Error code dan contoh body | State atau aksi FE |
|---|---|---|---|
| … | … | … | … |

- **List jika relevan:** filter, sort, limit, cursor, dan kondisi halaman kosong.
- **Mutation jika relevan:** perubahan data, invalidasi cache, audit, idempotensi, dan efek pada entitas lain.
- **Async jika relevan:** respons penerimaan, ID job, endpoint status, state terminal, dan lokasi hasil.
- **Kompatibilitas:** dampak pada caller yang sudah memakai kontrak. Tautkan kontrak existing jika relevan.

## Handoff ke implementasi API

Gunakan versi yang sama untuk task BE dan persiapan FE. Catat lokasi OpenAPI atau Apidog ketika sudah tersedia untuk sinkronisasi client. Saat versi berubah, selaraskan kembali task dan mapping yang terdampak. Di kolom **Kasus verifikasi dan hasil yang diharapkan**, tautkan aturan kontrak dari service pemilik dan catat hasil pemeriksaan wajib untuk artefak yang diserahkan.

| API / task BE dan FE | Versi dan sumber kontrak | Prasyarat schema atau service | Kasus verifikasi dan hasil yang diharapkan | Blocker / status |
|---|---|---|---|---|
| API-01 / TASK-02 BE / TASK-03 FE | … | DB-… / … | … | … |

- [ ] Setiap payload, respons sukses, dan error penting punya contoh konkret.
- [ ] Semua aksi UI dipetakan ke endpoint atau diberi alasan jika tidak butuh API.
- [ ] DEV mengonfirmasi versi, dan task atau estimasi yang terdampak diperbarui di plan fase 5.
- [ ] Perubahan yang masih draft atau menunggu keputusan ditandai sebelum task diteruskan.
