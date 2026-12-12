# Spesifikasi teknis dan plan

**PRD disepakati:** …<br>
**Slicing dan bukti UI tersedia:** [02-slicing-ui.md](02-slicing-ui.md#handoff-ke-database-spec-dan-api) · prototype PO (intent) … · source/preview FE (implementasi) …<br>
**Desain DB:** [03-database.md](03-database.md#handoff-ke-api-contract-dan-spesifikasi-plan) · draft / …<br>
**Kontrak API dan versi:** [04-api-contract.md](04-api-contract.md) · draft / …<br>
**Tujuan perubahan:** …<br>
**Status dan versi spec:** Draft / Menunggu rekonsiliasi DB/API / Menunggu keputusan / Siap untuk implementasi …

Gunakan `$groapp-technical-plan` dengan `technical-plan-lead` untuk fase 5. Susun spec dan plan dari PRD, bukti UI yang tersedia, handoff desain database fase 3, dan kontrak API fase 4. Prototype dapat membantu menyusun alur dan task; pisahkan dari behavior source yang terverifikasi. Tandai detail yang masih menunggu sebagai provisional. Fase 2/source yang belum siap hanya menahan task yang benar-benar bergantung padanya. Rekonsiliasikan task terdampak dengan kedua handoff sebelum task terkait dimulai.

## Spesifikasi

Gunakan keputusan `DB-xx`, urutan rollout, dan blocker data dari handoff desain database. Jika desain belum lengkap, jangan mengasumsikan schema/ownership yang belum disepakati; tandai keputusan dan task terkait provisional. Jika fase 3 mencatat tanpa perubahan DB, tautkan alasan dan bukti schema atau query yang sudah mencukupi.

- **Alur utama:** UI → route → middleware → handler/DTO → service → repository/client → response.
- **Aturan bisnis:** validasi, hak akses, scope data, perubahan state, dan hasil untuk setiap cabang penting.
- **Batas transaksi:** yang harus sukses bersama, penanganan sebagian gagal, retry atau idempotensi jika relevan.
- **Integrasi:** panggilan antarservice, audit, job worker, cache, atau file jika relevan. Catat siapa pemilik data.
- **Kompatibilitas dan rollout:** urutan perubahan DDL, API, dan UI serta dampaknya terhadap caller lama.
- **Keputusan terbuka:** tautkan BQ dari WSDEV, sebutkan task yang terhalang, dan tandai endpoint yang masih draft.

| Requirement / slice | Repo dan path file | Simbol atau pola yang dipakai ulang | Perubahan yang direncanakan | Caller yang ikut berubah |
|---|---|---|---|---|
| REQ-01 / UI-01 | … | … | … | … |

| Keputusan | Bukti, pilihan, dan dampak | PIC | Task atau fase yang menunggu |
|---|---|---|---|
| BQ-01 | … | … | … |

## Plan implementasi

| Task | Requirement / slice | Layer, repo dan PIC | Perubahan | Prasyarat dan status | Estimasi aktif / waktu tunggu | Verifikasi dan hasil yang diharapkan |
|---|---|---|---|---|---|---|
| TASK-01 | REQ-01 / UI-01 | FE · … | Layout dan validasi input | PRD disepakati · Siap | … | Field dan validasi input bisa diperiksa |
| TASK-02 | REQ-01 / UI-01 | BE · … | Implementasi endpoint | Kontrak API-01 dan DB-01 jika diperlukan · … | … | API-01 terverifikasi di target |
| TASK-03 | REQ-01 / UI-01 | FE · … | Client dan mapping | Kontrak API-01, sumber OpenAPI untuk sync · … | … | Client, tipe, dan mapping sesuai kontrak |
| TASK-04 | REQ-01 / UI-01 | FE + BE · … | Verifikasi UI dengan API asli | TASK-02 dan TASK-03 · … | … | Skenario UI-01 berhasil di target |

Gunakan contoh di atas sebagai pola dan sesuaikan task dengan fitur. Tandai task siap, dikerjakan, terhalang, atau selesai. Cantumkan prasyarat spesifik seperti `DB-xx`, versi `API-xx`, `TASK-xx`, atau keputusan `BQ-xx` dan lanjutkan task yang prasyaratnya sudah terpenuhi. Setelah kontrak disepakati atau direvisi, cocokkan versi dan perilakunya pada task FE serta BE yang terdampak. Catat bukti yang dapat diulang untuk setiap task.

Pada kolom **Verifikasi dan hasil yang diharapkan**, tautkan aturan yang berlaku di setiap repo pemilik dan sebutkan pemeriksaan wajib yang memengaruhi desain, implementasi, atau handoff. Jika satu task menyentuh beberapa repo, catat syarat tiap repo secara terpisah di baris yang sama atau melalui tautan ke tabel bukti fase terkait.

### State dan pemetaan JK Work

Rekam task, referensi, dependency, dan pemeriksaan di `workflow.json` fitur sesuai panduan `development-kit/workflow.md`. Codex menyimpan pemetaan ID lokal ke JK yang sudah diverifikasi di `jk-work.local.json` fitur. Untuk task gabungan, catat scope dan kriteria selesai bersama dalam plan serta gunakan satu ID JK. Minta Codex menyiapkan task JK dari plan yang disepakati untuk list yang ditentukan sesuai `development-kit/jk-work.md`.
## Rekonsiliasi dengan API payload contract

| API / requirement / slice | Aksi dan kebutuhan data | Service pemilik dan bukti route existing | Izin, aturan atau risiko | Referensi dan keputusan kontrak fase 4 |
|---|---|---|---|---|
| API-01 / REQ-01 / UI-01 | … | … | … | Reuse / draft perubahan / tidak perlu API … |

- [ ] Setiap aksi UI yang membutuhkan API punya rujukan atau kebutuhan kontrak yang tercatat pada fase 4.
- [ ] Task FE dan BE yang bisa berjalan paralel tercatat, beserta prasyarat spesifik untuk task yang masih menunggu kontrak, schema, atau endpoint terverifikasi.
- [ ] Setelah keputusan database fase 3 dan kontrak fase 4 tersedia, tempel referensinya dan catat perubahan spec, task, dependency, atau estimasi yang diakibatkannya sebelum task terkait dimulai.
