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
| `tasks` | ID `TASK`, fase, scope, status, repo pemilik, path yang akan ditulis, referensi, dependency, dan handoff. |
| `required_checks` dan `checks` | Jenis pemeriksaan wajib serta status dan path bukti untuk masing-masing. |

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
2. Untuk tiap task terpilih, gunakan prompt yang memuat ID dan acceptance criteria dari plan, skill/role fase, path dari `context_allowlist`, serta aturan repo/path pemilik. Resolusi path skill `.agents/` dari root workspace dan path handoff dari folder manifest. Muat bukti lain ketika dibutuhkan untuk keputusan task tersebut. Parent tetap memegang update manifest dan operasi JK.
3. Gunakan `parallel_batch_tasks` untuk memilih task dengan ruang edit independen. Delegasikan melalui fitur runner bila tersedia, atau kerjakan task siap secara berurutan dalam sesi utama. Pastikan file, branch, repo, dan gate untuk tiap executor. Atur ukuran batch mengikuti kapasitas agent dan batas sesi aktif JK. Jika ada target tulis bersama, jalankan task terkait secara berurutan. Terapkan kebijakan pemilihan model workspace jika ada.
4. Kumpulkan handoff dan hasil pemeriksaan, perbarui manifest, jalankan gate task, lalu sinkronkan JK. Jalankan kembali pemilihan setelah handoff selesai agar task yang baru siap dapat berjalan dalam scope yang sudah diberikan.

## Quality gate

Daftarkan pemeriksaan yang berlaku dari setiap repo pemilik, misalnya lint, build, test, validasi migrasi, atau integrasi UI dengan endpoint nyata. Executor menjalankan perintah resmi repo untuk scope itu dan mengembalikan status beserta path bukti. Bukti perlu menyebut perintah atau skenario, revisi yang diperiksa, environment bila relevan, dan hasil. Perbarui bukti setelah revisi yang memengaruhi pemeriksaan. CLI memeriksa konsistensi manifest dan mengumpulkan alasan gate tertahan. Pemeriksaan repo tetap dijalankan melalui tool dan pipeline repo pemilik.

Pada repo kit publik, GitHub Actions memeriksa workflow dengan data sintetis. Fitur nyata, bukti proyek, dan kredensial JK tetap berada di workspace proyek.

`validate` memeriksa ID dan relasi yang dideklarasikan di manifest, termasuk UI yang ditandai membutuhkan API, serta path sumber dan anchor eksplisit bila dicantumkan. Pemeriksaan ini mengandalkan relasi yang ditulis saat menyusun handoff. Agent masih membaca dokumen sumber untuk menilai apakah isi handoff memenuhi acceptance criteria.
