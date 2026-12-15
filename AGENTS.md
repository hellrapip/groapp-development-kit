# GroApp Development Kit workspace

Gunakan root repo kit sebagai workspace agent, atau salin kit ke workspace proyek. `development-kit/feature/` berisi template. Simpan record aktual per fitur di `development-kit/features/<slug>/` pada workspace proyek.

## Jalankan Development Kit

Buka [panduan orkestrasi](development-kit/workflow.md) untuk menyiapkan atau menentukan pekerjaan siap dari `workflow.json` fitur. Untuk task terpilih, muat `SKILL.md` fase, konteks yang dilaporkan CLI, dan instruksi repo pemilik. Gunakan lead sesuai kemampuan runner. Jika runner tidak punya subagent atau role bernama, sesi utama menjalankan task siap secara berurutan dengan instruksi fase yang sama. Lihat [setup runner](development-kit/runners.md) untuk konfigurasi khusus client. Pertahankan versi PRD, keputusan, bukti, blocker, dan handoff yang sudah tercatat.

- PRD baru tanpa permintaan implementasi memulai persiapan WSDEV.
- PRD yang sudah disepakati PO dan DEV dapat memulai pekerjaan pada slice yang prasyaratnya terpenuhi.
- Jika fitur sudah berjalan, [rekonsiliasi task JK dan handoff yang ada](development-kit/workflow.md#adopsi-record-fitur-yang-sudah-berjalan) sebelum menyiapkan task baru.
- Fase 3 desain database dan fase 4 API payload contract dapat berjalan paralel. Rekonsiliasikan detail yang bergantung pada data sebelum menyelesaikan plan fase 5.
- Lanjutkan hanya task/slice yang scope dan prasyaratnya terverifikasi. Jangan menganggap prototype sebagai bukti implementasi, API runtime, atau persistence.

| Fase | Skill | Lead |
|---|---|---|
| 1. WSDEV | groapp-wsdev | wsdev-lead |
| 2. Slicing UI | groapp-ui-slicing | ui-slicing-lead |
| 3. Desain database | groapp-database-design | database-design-lead |
| 4. API payload contract | groapp-api-contract | api-contract-lead |
| 5. Spesifikasi teknis dan plan | groapp-technical-plan | technical-plan-lead |
| 6. Implementasi API | groapp-api-implementation | api-implementation-lead |
| 7. Integrasi UI | groapp-ui-integration | ui-integration-lead |

## Aturan repo dan bukti

Sebelum mengubah repo proyek, baca instruksi root dan aturan tambahan pada path yang terdampak, periksa status kerja, lalu tentukan sumber dan pemeriksaan yang berlaku. Untuk discovery struktur, pakai codebase-memory bila tersedia atau telusuri simbol dan pemanggil dari checkout. Verifikasi bukti penting di source atau kontrak. Catat repo/path, requirement/slice/task, hasil pemeriksaan, dan blocker pada handoff fase.

FE dan BE dapat berjalan paralel ketika scope dan prasyarat masing-masing siap. Fase 3 dan 4 dapat berjalan paralel; keputusan data-dependent harus direkonsiliasi sebelum task yang bergantung padanya dimulai. Gunakan komponen library, mapper, handler, migration, dan pola verifikasi yang sudah berlaku di repo pemilik.

Untuk setiap permintaan mengerjakan atau melanjutkan task pada workspace yang memakai JK Work MCP, parent menjalankan [siklus JK Work MCP](development-kit/jk-work.md) kecuali developer meminta tanpa tracking. Parent mencocokkan atau membuat task di list tujuan, mengelola timer dan status, serta menerbitkan satu komentar per iterasi. Hanya gunakan manifest fitur aktual untuk operasi tulis JK. Jalankan gate CLI sebelum menutup task. Jika akses JK belum siap, laporkan tindakan yang tertunda dan lanjutkan pekerjaan lokal yang scope-nya jelas. Untuk permintaan review, penjelasan, atau status, gunakan operasi baca.

Ikuti [alur telemetri token](development-kit/README.md#telemetri-token-per-sesi-jk) dan [format ringkasan JK](development-kit/README.md#ringkasan-per-iterasi-di-jk) untuk task yang terhubung. Parent mengikat thread parent dan executor ke sesi JK, menyimpan angka yang terverifikasi, dan mencatat cakupan yang belum lengkap. Simpan ID sesi dan bukti telemetri di record lokal fitur. Laporkan status, delegasi, verifikasi, serta telemetri berdasarkan bukti yang tersedia.
