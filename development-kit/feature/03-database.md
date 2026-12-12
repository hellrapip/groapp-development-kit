# Desain database

**Requirement dan slice:** REQ-… / UI-…<br>
**Handoff Slicing UI:** [02-slicing-ui.md](02-slicing-ui.md#handoff-ke-database-spec-dan-api), jika tersedia<br>
**Prototype PO (intent) per slice:** URL + route/halaman …<br>
**Source implementasi FE:** path + branch/commit atau preview implementasi …<br>
**Repo migration:** repo migration milik service yang terverifikasi<br>
**Schema pemilik dan service pemakai:** …<br>
**Referensi ERD atau migration sebelumnya:** …<br>
**Status desain dan keputusan terbuka:** Draft / Siap untuk kontrak dan plan / Terhalang …

Gunakan skill groapp-database-design dengan role database-design-lead. Fase 3 dapat berjalan paralel dengan kontrak API fase 4. Baca PRD, handoff UI, dan source bila tersedia. Pisahkan prototype sebagai intent dari implementasi dan behavior backend. Verifikasi ownership/schema melalui codebase-memory bila tersedia, SQL, dan source service. Teruskan keputusan stabil dan tandai detail yang belum pasti sebagai provisional.

| Slice | Prototype PO / route | Source FE / route | Aksi/state atau field dan kelas evidence | Status API | Dampak atau selisih terhadap PRD |
|---|---|---|---|---|---|
| UI-01 | … | … | API existing / Menunggu API / N/A | … |

Jika source UI belum tersedia, gunakan prototype untuk menyusun kandidat data shape dan lanjutkan desain yang didukung PRD/schema. Tandai hanya field, state, atau relasi yang bergantung pada source belum tersedia sebagai provisional; jangan memblokir seluruh ERD. Catat kebutuhan baca/tulis tanpa mengasumsikan payload atau persistence, verifikasi schema/API terhadap backend, dan rekonsiliasi saat source fase 2 tiba. Jika prototype berbeda dari PRD, eskalasikan ke PO/DEV; untuk perubahan tanpa UI, beri alasan `N/A` beserta bukti service.

| ID / requirement / slice | Service pemilik / schema | Tabel / kolom | Keputusan | Tipe, null, default / constraint | Bukti SQL atau source |
|---|---|---|---|---|---|---|
| DB-01 / REQ-01 / UI-01 | … | … | Reuse / Ubah / Baru / Tanpa perubahan DB | … | … |

Untuk data lintas service, catat siapa yang berwenang menulis, siapa yang membaca, dan apakah service lain menyimpan referensi atau salinan. Link ke Physical ERD bila fitur membutuhkan dokumen terpisah.

## Rencana migrasi

- **Query utama dan cakupan data:** company, workspace, lokasi, relasi, filter, dan sort yang relevan. Jelaskan indeks berdasarkan query yang akan memakainya.
- **Migrasi dan seed:** catat folder dan efek up/down. Pisahkan seed bila data awal diperlukan. Ikuti format dan perintah migration yang ditetapkan repo pemilik; cek versi terakhir di branch target sebelum menetapkan nomor.
- **Urutan rollout:** kapan kolom/tabel tersedia, kapan backfill, dan kapan pembaca atau penulis baru mulai digunakan.
- **Kompatibilitas:** dampak pada data lama dan API yang berjalan selama rollout. Catat default, penanganan data duplikat, scope backfill, serta lock atau data yang tidak bisa dikembalikan bila relevan.
- **Recovery:** jelaskan efek down migration atau langkah pemulihan lainnya jika rollback SQL tidak mengembalikan data.

## Bukti yang akan dicatat

| Database dev/lokal | Versi awal → target | Verifikasi up | Verifikasi down/recovery | Hasil |
|---|---|---|---|---|---|
| … | … | … | … | … |

- [ ] Konfirmasi host, database, dan schema sebelum perubahan.
- [ ] Cek status migration dan verifikasi constraint atau query yang dipakai fitur.

Jalankan perintah status migration yang didokumentasikan repo pemilik setelah memastikan konfigurasi mengarah ke database lokal/dev yang benar. Jangan commit file konfigurasi atau kredensial.
## Handoff ke API contract dan spesifikasi-plan

| ID | Dampak ke query, service, atau API | Urutan rollout | Keputusan tersisa dan dampak estimasi |
|---|---|---|---|
| DB-01 | … | … | … |

- [ ] Hubungkan setiap `DB-xx` dengan requirement dan slice.
- [ ] Catat kelas bukti per slice (PRD/WSDEV, prototype PO, source FE, backend/API); tandai rincian prototype-only sebagai provisional dan tindak lanjuti saat source datang.
- [ ] Catat kebutuhan data yang perlu diterjemahkan ke spec atau kontrak, termasuk perilaku untuk data lama.
- [ ] Jalankan fase 3 paralel dengan kontrak API fase 4; bagikan keputusan data yang stabil saat tersedia dan rekonsiliasikan detail kontrak yang bergantung pada schema sebelum handoff ke plan fase 5.
- [ ] Tandai verifikasi yang masih direncanakan dan yang sudah punya bukti.
