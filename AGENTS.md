# GroApp Development Kit workspace

Gunakan root repo kit sebagai workspace Codex, atau salin kit ini ke workspace proyek yang sesuai. development-kit/feature/ adalah template; record aktual disimpan per fitur di development-kit/features/<slug>/ pada workspace proyek.

## Jalankan Development Kit

Baca development-kit/README.md dan skill fase terkait di .agents/skills/. Gunakan instruksi role dari .codex/agents/ bila role tersedia. Pertahankan versi PRD, keputusan, bukti, blocker, dan handoff yang sudah tercatat.

- PRD baru tanpa permintaan implementasi memulai persiapan WSDEV.
- PRD yang sudah disepakati PO dan DEV dapat memulai pekerjaan pada slice yang prasyaratnya terpenuhi.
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

Sebelum mengubah repo proyek, baca instruksi root dan aturan tambahan pada path yang terdampak, periksa status kerja, lalu tentukan sumber dan pemeriksaan yang berlaku. Untuk discovery struktur, gunakan codebase-memory bila tersedia dan verifikasi bukti penting di source atau kontrak. Catat repo/path, requirement/slice/task, hasil pemeriksaan, dan blocker pada handoff fase.

FE dan BE dapat berjalan paralel ketika scope dan prasyarat masing-masing siap. Fase 3 dan 4 dapat berjalan paralel; keputusan data-dependent harus direkonsiliasi sebelum task yang bergantung padanya dimulai. Gunakan komponen library, mapper, handler, migration, dan pola verifikasi yang sudah berlaku di repo pemilik.

Task tracking bersifat opsional dan mengikuti integrasi yang benar-benar tersedia di workspace. Jangan mengklaim status, delegasi, verifikasi, atau telemetry yang belum dikonfirmasi.

Untuk workspace yang memakai JK Work MCP, ikuti [alur telemetri token](development-kit/README.md#telemetri-token-per-sesi-jk) dan [format ringkasan JK](development-kit/README.md#ringkasan-per-iterasi-di-jk) saat menjalankan task yang terhubung. Parent mengikat thread parent dan executor ke sesi JK, menyimpan angka yang terverifikasi, dan mencatat cakupan yang belum lengkap. Simpan ID sesi dan bukti telemetri di record lokal fitur.
