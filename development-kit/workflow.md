# Orkestrasi workflow

`workflow.json` menyimpan identitas task, status pekerjaan, dependency, referensi requirement/slice/schema/API, dan bukti pemeriksaan untuk satu fitur. Handoff Markdown tetap menyimpan keputusan, detail desain, dan bukti untuk dibaca manusia. JK Work menyimpan status tracking, timer, dan komentar. Gunakan ID task yang sama di manifest, plan, dan pemetaan lokal JK.

## Siapkan fitur

1. Salin template dari `development-kit/feature/` ke `development-kit/features/<slug>/`. Contoh manifest memuat data sintetis. Minta agent menggantinya dengan scope dari PRD dan keputusan fitur. Untuk fitur lama, ambil ID dan dependency dari catatan yang sudah ada serta pertahankan mapping JK yang sudah diverifikasi.
2. Buat task sesuai batas deliverable. Gunakan dependency eksplisit untuk handoff, kontrak, keputusan schema, atau endpoint per slice. UI yang membutuhkan API dapat merujuk ID kontrak yang sedang disiapkan. Status kontrak dan verifikasi tetap mengikuti bukti task yang menghasilkannya. Pisahkan analisis yang dapat dimulai dari PRD dari task yang membutuhkan keputusan schema final atau implementasi UI. Fase 3 dan 4 dapat memiliki task siap bersamaan begitu prasyarat bersama terpenuhi.
3. Minta agent menggunakan manifest untuk menjalankan scope yang dipilih. Jika perlu backlog JK, berikan target list yang bisa diverifikasi. Ikuti [siklus JK Work MCP](jk-work.md#siklus-yang-dijalankan-sesi-utama).

| Field | Isi |
|---|---|
| `feature` | Slug serta bukti kesepakatan PRD. Ubah `synthetic` menjadi `false` saat isi manifest sudah berasal dari fitur nyata. |
| `reference_catalog` dan `reference_links` | Daftar ID `REQ`, `UI`, `DB`, dan `API`, path sumber relatif dari folder fitur, dan relasi antar-ID. Setiap entri UI memiliki `requires_api`. Nilai `true` mewajibkan relasi `API-xx → UI-xx`. |
| `repositories` | Alias dan path relatif repo dalam workspace. Direktori bersama untuk dokumen fitur juga bisa diberi alias. |
| `tasks` | ID, fase, scope, status, `owner_repo`, `owner_repos` bila lintas repo, referensi, dependency, dan `write_paths` per repo. |
| `inputs` dan `expected_outputs` | Input wajib atau opsional dan keluaran yang harus dibuktikan saat task selesai. Path file relatif terhadap repo yang disebut. Input dari dependency juga menyebut `task_id` dan `output_id`. Output dapat menyebut `handoff` relatif terhadap folder fitur. |
| `required_approvals` dan `approvals` | Checkpoint dengan hasil dan bukti yang dicatat terpisah dari status task. `jk_peer_review` memerlukan `completed`. `ddl_officer` dan `seed_role_data` memerlukan `approved`. |
| `required_checks`, `required_checks_by_repo`, dan `checks` | Pemeriksaan umum dan tambahan per repo. Bukti hasil dicatat per repo dan jenis pemeriksaan. |
| `deliverables` dan `repo_evidence` | Bukti keluaran dan bukti per repo yang menyebut revisi. Sertakan target bila relevan. |

## Adopsi record fitur yang sudah berjalan

Untuk fitur yang sudah punya task JK, mulai dari [snapshot baca saja](jk-work.md#adopsi-fitur-yang-sudah-berjalan). Rekonsiliasi ID dan handoff yang sudah ada sebelum menggunakan alur provisioning task baru. Contoh berikut memeriksa mapping dan artefak fase 4 serta 5 tanpa menulis ke JK.

```text
python development-kit/reconcile-jk.py --snapshot development-kit/features/catatan-produk/jk-work-snapshot.local.json --mapping development-kit/features/catatan-produk/jk-work.local.json --slug catatan-produk --planned-ids TASK-04 TASK-05 --feature-dir development-kit/features/catatan-produk --artifact-path 04-api-contract.md --artifact-path 05-spesifikasi-plan.md
```

Setelah `workflow.json` ada, gunakan `--manifest <path>` untuk membandingkan task dari manifest. Tambahkan `--artifact TASK-xx=<path>` untuk menelusuri artefak fase dari folder fitur. Baca `summary` dan `artifacts` walaupun perintah selesai dengan kode `0`. Jika dokumen yang dirujuk JK belum ditemukan, tandai sebagai artefak yang perlu dipulihkan. Ketika snapshot tidak mencakup seluruh list atau detail task, pertahankan hasil yang belum konklusif sebagai tidak terverifikasi.

## Jalankan dari runner pilihan

Jalankan dari root workspace dengan Python 3.11 atau lebih baru. Ganti `catatan-produk` dengan slug fitur yang dipilih.

```text
python development-kit/workflow.py validate development-kit/features/catatan-produk/workflow.json
python development-kit/workflow.py ready development-kit/features/catatan-produk/workflow.json
python development-kit/workflow.py ready --phase 2 development-kit/features/catatan-produk/workflow.json
python development-kit/workflow.py resume TASK-02 development-kit/features/catatan-produk/workflow.json
python development-kit/workflow.py gate TASK-02 development-kit/features/catatan-produk/workflow.json
```

Untuk mencoba CLI dari checkout kit, jalankan `python development-kit/workflow.py ready` untuk membaca contoh sintetis bawaan. Contoh ini menempatkan desain database, rancangan kontrak API, dan draf plan independen dalam satu batch. Rekonsiliasi plan, implementasi API, dan integrasi UI menunggu dependency masing-masing. `python development-kit/workflow.py gate TASK-API-06` menunjukkan alasan implementasi contoh belum dapat ditutup.

1. Untuk permintaan melanjutkan fitur, validasi manifest dan baca daftar task siap. Jika developer memilih task yang `in_progress`, gunakan `resume` untuk memeriksa dependency dan konteks task tersebut, lalu rekonsiliasi sesi JK sebelumnya. Batasi pekerjaan pada scope yang diminta. Gunakan alasan yang dilaporkan CLI untuk menjelaskan task yang menunggu, termasuk keputusan produk, prasyarat repo, atau persetujuan eksternal.
2. Untuk tiap task terpilih, gunakan prompt yang memuat ID dan acceptance criteria dari plan, skill/role fase, path dari `context_allowlist`, serta aturan repo/path pemilik. Baca skill dan path repo dari root workspace. Baca referensi dan handoff yang dicatat relatif terhadap folder manifest dari folder tersebut. Manifest v2 hanya menyertakan file yang tersedia dalam daftar konteks. Sesi utama memegang update manifest dan operasi JK.
3. Gunakan `parallel_batch_tasks` untuk memilih task dengan ruang edit independen. Delegasikan melalui fitur runner bila tersedia, atau kerjakan task siap secara berurutan dalam sesi utama. Pastikan file, branch, repo, dan gate untuk tiap executor. Atur ukuran batch mengikuti kapasitas agent dan batas sesi aktif JK. Jika ada target tulis bersama, jalankan task terkait secara berurutan. Terapkan kebijakan pemilihan model workspace jika ada.
4. Kumpulkan handoff dan hasil pemeriksaan, perbarui manifest, jalankan gate task, lalu sinkronkan JK. Jalankan kembali pemilihan setelah handoff selesai agar task yang baru siap dapat berjalan dalam scope yang sudah diberikan.

## Quality gate

Daftarkan pemeriksaan yang berlaku dari setiap repo pemilik, misalnya lint, build, test, validasi migrasi, atau integrasi UI dengan endpoint nyata. Executor menjalankan perintah resmi repo untuk scope itu dan mengembalikan status beserta path bukti. Bukti perlu menyebut perintah atau skenario, revisi yang diperiksa, environment bila relevan, dan hasil. Perbarui bukti setelah revisi yang memengaruhi pemeriksaan. CLI memeriksa konsistensi manifest dan mengumpulkan alasan gate tertahan. Pemeriksaan repo tetap dijalankan melalui tool dan pipeline repo pemilik.

Manifest v2 membedakan input yang diperlukan saat mulai dari output yang baru dibuat saat mengerjakan task. Persetujuan teknis yang belum dipenuhi menahan task yang mencantumkannya sebagai syarat. Untuk task gabungan, kumpulkan bukti keluaran serta hasil pemeriksaan per repo. Fase independen dapat dilanjutkan selama input dan persetujuan yang berlaku pada task itu terpenuhi. Gunakan `required_checks` untuk pemeriksaan yang berlaku pada semua repo pelaksana dan `required_checks_by_repo` untuk tambahan spesifik. Repo yang hanya menyimpan keluaran dokumen tetap memerlukan bukti keluarannya.

CLI memeriksa keberadaan repo dan artefak lokal serta format revisi yang dicatat. Executor tetap perlu memastikan bukti memang berasal dari revisi dan lingkungan yang disebut, dan memenuhi acceptance criteria. Manifest v1 dapat dibaca untuk inventaris dan rekonsiliasi. Gunakan manifest v2 untuk menutup task nyata. Contoh migrasi strukturnya ada di `development-kit/feature/workflow.json`.

Pada repo kit publik, GitHub Actions memeriksa workflow dengan data sintetis. Fitur nyata, bukti proyek, dan kredensial JK tetap berada di workspace proyek.

`validate` memeriksa ID dan relasi yang dideklarasikan di manifest, termasuk UI yang ditandai membutuhkan API, serta path sumber dan anchor eksplisit bila dicantumkan. Pemeriksaan ini mengandalkan relasi yang ditulis saat menyusun handoff. Agent masih membaca dokumen sumber untuk menilai apakah isi handoff memenuhi acceptance criteria.
