# GroApp Development Kit

Gunakan satu salinan template feature/ per fitur. Mulai dari PRD dan keputusan workshop, lalu lanjutkan melalui slicing UI, desain database, kontrak API, implementasi, dan integrasi UI. Simpan setiap keputusan sekali pada dokumen yang tepat dan tautkan dari handoff berikutnya.

## Mulai dari percakapan

Buka root workspace yang berisi AGENTS.md. Baca instruksi workspace ini dan skill fase yang sesuai.

| Contoh masukan | Pekerjaan yang dimulai |
|---|---|
| Ini PRD fitur baru. | Buat atau lanjutkan record fitur dan siapkan pre-read WSDEV. |
| PRD ini sudah disepakati PO dan DEV. Mulai development. | Mulai task pada slice yang prasyaratnya siap. |
| Lanjut fase 2. | Slice UI, implementasikan bagian FE yang siap, dan teruskan discovery independen. |
| Kerjakan task [tautan atau ID]. | Cocokkan scope dan prasyarat; gunakan task tracker bila tersedia. |
| Lanjut fase berikutnya. | Baca record fitur aktif dan lanjutkan dari handoff atau task yang siap. |

## Paket dan record fitur

~~~text
repo-root/
├── development-kit/   panduan dan template fitur
├── .agents/skills/    skill per fase
├── .codex/agents/     role yang disertakan
└── AGENTS.md          instruksi workspace
~~~

development-kit/feature/ berisi template. Salin template itu ke development-kit/features/<slug>/ pada workspace proyek yang sesuai. Repo kit publik ini sengaja tidak menyimpan record fitur nyata, PRD, prototype, issue link, bukti implementasi, atau catatan sesi task.

Buat record fitur dengan PowerShell dari root workspace:

~~~powershell
$feature = 'nama-fitur'
$target = Join-Path 'development-kit/features' $feature
if (Test-Path -LiteralPath $target) { throw "Folder fitur sudah ada: $target" }
[IO.Directory]::CreateDirectory((Join-Path (Get-Location).Path $target)) | Out-Null
Copy-Item -Path 'development-kit/feature/*' -Destination $target
~~~

Di workspace Linux:

~~~bash
feature='nama-fitur'
mkdir -p -- development-kit/features
mkdir -- "development-kit/features/$feature" &&
  cp -- development-kit/feature/*.md "development-kit/features/$feature/"
~~~

Isi versi PRD, tautan issue, dan bukti persetujuan pada record fitur. Untuk bagian yang tidak relevan, tulis N/A beserta alasannya. Jangan menyimpan data fitur nyata pada repo kit publik.

## Agent dan model

Gunakan lead fase yang disertakan bila tersedia. Pilih model dan reasoning effort menurut kebijakan workspace dan kompleksitas task. Pisahkan analisis dari perubahan kode bila kebijakan model atau risiko task mensyaratkannya. Catat model yang benar-benar dipakai dan batas verifikasi pada handoff. Jangan menyatakan delegasi atau telemetry yang tidak terjadi.

| Fase | Skill | Lead |
|---|---|---|
| 1. WSDEV | groapp-wsdev | wsdev-lead |
| 2. Slicing UI | groapp-ui-slicing | ui-slicing-lead |
| 3. Desain database | groapp-database-design | database-design-lead |
| 4. API payload contract | groapp-api-contract | api-contract-lead |
| 5. Spesifikasi teknis dan plan | groapp-technical-plan | technical-plan-lead |
| 6. Implementasi API | groapp-api-implementation | api-implementation-lead |
| 7. Integrasi UI | groapp-ui-integration | ui-integration-lead |

## Alur fase

| Fase | Keluaran dan handoff |
|---|---|
| 1. WSDEV | Versi PRD, estimasi per layer, pertanyaan PO, dan keputusan untuk slicing. |
| 2. Slicing UI | Slice dan acceptance criteria, state, shared component usage, bukti UI, kebutuhan data, serta blocker per slice. |
| 3. Desain database | Ownership schema, dampak query, migrasi/backfill, kompatibilitas, dan kasus verifikasi. Dapat berjalan paralel dengan fase 4. |
| 4. API payload contract | Versi kontrak bersama, field presence/nullability, permission, error behavior, dan kasus verifikasi. Dapat berjalan paralel dengan fase 3. |
| 5. Spesifikasi teknis dan plan | Task FE/BE/DDL dengan owner, prasyarat, dependency, estimasi, dan bukti selesai. Rekonsiliasikan hasil fase 3 dan 4. |
| 6. Implementasi API | Implementasi per task dan handoff per endpoint dengan versi kontrak, environment, request/response contoh yang disanitasi, dan bukti verifikasi. |
| 7. Integrasi UI | Client dan mapping sesuai kontrak, verifikasi aksi UI dengan API nyata, serta bukti per acceptance criterion. |

Mulai hanya task yang prasyaratnya terpenuhi. Fase 3 dan fase 4 berjalan paralel; detail yang bergantung pada keputusan schema/data tetap provisional sampai direkonsiliasi sebelum fase 5. Jika satu task tertahan, lanjutkan task independen yang siap.

## Aturan repo dan bukti verifikasi

1. Sebelum mengubah repo, identifikasi root dan path pemilik. Baca instruksi root dan aturan tambahan yang berlaku pada path tersebut; periksa branch dan perubahan lokal.
2. Gunakan codebase-memory untuk discovery struktur bila tersedia. Periksa coverage untuk file yang dirujuk dan verifikasi klaim penting pada source, SQL, atau kontrak.
3. Bedakan keputusan PRD, prototype sebagai intent, implementasi UI, dan behavior API/runtime yang benar-benar diverifikasi.
4. Pada handoff fase, catat task/slice, repo dan path, sumber aturan, pemeriksaan yang berlaku, hasil, bukti, serta blocker. Untuk pemeriksaan yang belum dijalankan, tulis alasan dan statusnya.
5. Ikuti aturan dan generator dari repo pemilik untuk perubahan API, migration, client, atau deployment. Jalankan langkah eksternal hanya bila scope dan otorisasinya jelas.

## Task tracking (opsional)

Jika workspace menghubungkan task tracker, cocokkan task berdasarkan ID, parent, scope, dan prasyarat sebelum mengubah status. Ikuti aturan tracker untuk status dan timer. Catat progres, bukti, dan alasan status akhir pada tracker atau handoff fitur.

Laporkan hanya waktu dan penggunaan model yang benar-benar diekspos runtime. Jangan menebak token atau mengisi nilai nol untuk data yang tidak tersedia. Jangan mengubah task yang sudah selesai hanya untuk menambahkan laporan.

### Telemetri token per sesi JK

Jika workspace memakai JK Work MCP, parent menggunakan [collector `jk_usage.py`](tools/jk_usage.py) dengan Python 3.10 atau lebih baru. Collector membaca metadata counter token dari log JSONL Codex yang terverifikasi dan menghasilkan payload lokal. Parent mengirim payload lewat MCP.

1. Setelah `start_session`, simpan ID workspace, task, dan sesi serta waktu mulai dari JK. Ambil checkpoint untuk thread parent dan setiap thread executor lama sebelum pekerjaan aktif. Catat ID thread aktual executor baru saat tersedia. Kaitkan setiap thread dengan task yang tepat dan hindari menghitung rentang yang sama untuk dua task.
2. Sebelum `stop_session`, jalankan collector. Teruskan `stop_session_ai_usage` sebagai field `ai_usage` pada sesi yang sama. Jika hasilnya `null`, hilangkan field `ai_usage`. Nilai `[]` menghapus data sebelumnya. Jika cakupan hanya sebagian, kirim angka yang bisa dibuktikan dan tandai ringkasan sebagai **parsial**. Cache read dilaporkan terpisah dan sudah termasuk dalam input.
3. Setelah timer berhenti, angka dapat dicocokkan ulang memakai `ended_at` dari JK. Jika ada tambahan yang terverifikasi dalam sesi yang sama, gunakan `edit_session` pada sesi milik sendiri dengan seluruh array usage yang benar. Simpan satu rekaman per sesi di record fitur lokal agar total task dapat dihitung tanpa penghitungan ganda.

Contoh dari root workspace dengan PowerShell 7. Isi `$featurePath` dengan folder record fitur dan variabel ID dengan nilai dari JK dan Codex.

```powershell
$checkpoint = Join-Path $featurePath "jk-usage-checkpoint-$sessionId.local.json"
$usageFile = Join-Path $featurePath "jk-usage-$sessionId.local.json"
$parent = "parent=thread:$env:CODEX_THREAD_ID"
$baseline = python development-kit/tools/jk_usage.py checkpoint --workspace-id $workspaceId --task-id $taskId --session-id $sessionId --participant $parent
if ($LASTEXITCODE -eq 0) { $baseline | Set-Content -LiteralPath $checkpoint -Encoding utf8 }

$through = [DateTimeOffset]::UtcNow.ToString('o')
$usage = python development-kit/tools/jk_usage.py collect --checkpoint $checkpoint --through $through --participant $parent --participant "executor=thread:$executorThreadId" --from-start executor
if ($LASTEXITCODE -eq 0) { $usage | Set-Content -LiteralPath $usageFile -Encoding utf8 }
```

Ulangi `--participant` untuk setiap thread yang terlibat. `--from-start` berlaku untuk transcript baru yang khusus dibuat bagi sesi JK tersebut. Jika tidak ada executor, cukup sertakan parent. Jika ID thread tidak bisa ditemukan, gunakan `ROLE=file:<path transcript yang terverifikasi>`. Collector menghitung selisih counter per model dan mengabaikan event dengan total yang sama. Request yang melintasi batas checkpoint atau timer tidak bisa dibagi. Catat batas cakupan bila hal itu memengaruhi angka. Simpan checkpoint, hasil usage, dan log runtime secara lokal.

### Ringkasan per iterasi di JK

Buat satu komentar per task setelah status akhir dibaca ulang. Gabungkan hasil dari beberapa layer yang mengerjakan task yang sama. Simpan identitas task, ID sesi, dan waktu di catatan tracking lokal. Selipkan pekerjaan yang tersisa, blocker, dan syarat lanjut di **Alasan status**.

```text
Status: <status awal → status akhir terkonfirmasi, atau tetap>
Hasil: <perubahan atau pekerjaan yang selesai>
Bukti/verifikasi: <hasil pemeriksaan dan tautan bukti>
Alasan status: <alasan status, sisa pekerjaan, blocker, dan syarat lanjut bila ada>
Log model: <role, model dan effort aktual, fallback bila ada>
Token sesi: <input/output per model, sumber, dan cakupan>
Token task kumulatif: <input/output dan cakupan, saat menutup task Completed>
```

Hitung akumulasi hanya dari angka per `session_id` unik. Jika angka tidak tersedia, tulis `tidak diekspos oleh runtime — tidak diestimasi`. Jika baru sebagian sesi atau peserta tercakup, tulis **parsial**. Jika komentar JK ditiadakan untuk suatu run, simpan ringkasan di handoff lokal.

## Tingkat bukti UI dan kelanjutan fase

Gunakan kelas bukti berikut secara konsisten:

- PRD/WSDEV menunjukkan requirement dan keputusan produk.
- Prototype PO menunjukkan intent visual atau flow, bukan perilaku yang sudah diimplementasikan.
- Source/preview FE menunjukkan implementasi UI yang dapat diperiksa.
- Source API, kontrak, dan verifikasi environment menunjukkan behavior backend yang benar-benar diperiksa.

Slicing-only dapat selesai ketika slice, acceptance criteria, state, keputusan komponen, bukti yang tersedia, dan handoff sudah dicatat. Status itu tidak menyatakan bahwa source FE atau API sudah dibuat. Implementasi FE dapat selesai untuk scope UI-nya sementara persistence/API menunggu task berikutnya. Nyatakan integrasi UI terverifikasi setelah aksi yang disepakati diuji dengan API nyata di environment tujuan.

## Menjalankan fase dengan Codex

Gunakan skill fase dan role terkait dari tabel di atas. Contoh:

- Persiapan WSDEV: gunakan groapp-wsdev dan wsdev-lead. Baca satu versi PRD, petakan scope FE/BE/data, estimasi, bukti, dan pertanyaan PO.
- Slicing UI: gunakan groapp-ui-slicing dan ui-slicing-lead. Cocokkan requirement dengan route, state, shared component, source/preview, dan kebutuhan API.
- Desain database: gunakan groapp-database-design dan database-design-lead. Verifikasi schema dan ownership pada repo pemilik; lanjutkan keputusan stabil dan tandai hanya detail yang masih provisional.
- API payload contract: gunakan groapp-api-contract dan api-contract-lead. Verifikasi behavior backend dan consumer FE; rekonsiliasikan detail yang bergantung pada schema.
- Spesifikasi dan plan: gunakan groapp-technical-plan dan technical-plan-lead. Pecah task per layer, owner, prasyarat, dependency, estimasi, dan verifikasi.
- Implementasi API: gunakan groapp-api-implementation dan api-implementation-lead. Implementasikan task dari kontrak yang disepakati dan catat bukti per endpoint.
- Integrasi UI: gunakan groapp-ui-integration dan ui-integration-lead. Pakai client/generator repo pemilik dan uji aksi dengan API asli setelah endpoint terverifikasi.

Jika repo, role, atau source yang dibutuhkan tidak tersedia, catat keterbatasan dan lanjutkan pekerjaan independen yang tetap siap.
