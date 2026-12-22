# GroApp Development Kit

Gunakan satu salinan folder `feature/` per fitur. Mulai dari PRD yang dibagikan PO dan akhiri dengan bukti bahwa UI memakai API yang sudah diimplementasikan. Simpan keputusan sekali di dokumen yang tepat, lalu tautkan dari dokumen berikutnya.

## Jalankan dari percakapan

Buka folder yang berisi `AGENTS.md` sebagai workspace di Codex. [Instruksi workspace](../AGENTS.md#run-the-development-kit) menghubungkan ketujuh fase dengan skill, agent, dan handoff yang sesuai. Cukup beri PRD atau sebutkan apa yang ingin dilanjutkan.

| Contoh masukan | Pekerjaan yang dimulai |
|---|---|
| “Ini PRD Catatan Internal Produk.” | Buat atau lanjutkan catatan fitur dan siapkan pre-read WSDEV. |
| “PRD ini sudah disepakati PO dan DEV. Mulai development.” | Gunakan bukti kesepakatan dan mulai pekerjaan per slice yang sudah siap. |
| “Lanjut fase 2.” | Jalankan slicing, implementasi FE yang sudah siap, dan penelusuran BE yang bisa berjalan sendiri. |
| “Kerjakan TASK-02” atau “Lanjut task JK [tautan].” | Tentukan task dan prasyaratnya, lalu jalankan siklus JK Work jika identitas dan scope task terverifikasi. |
| “Lanjut fase berikutnya.” | Baca record fitur aktif dan lanjutkan dari handoff atau task yang siap. |

Codex membagi pekerjaan independen ke agent FE dan agent BE/DDL sesuai fase. Fase 3 desain database dan fase 4 API payload contract juga dapat ditangani paralel oleh lead masing-masing, dengan keputusan data-dependent direkonsiliasi sebelum plan fase 5 difinalkan. Sesi utama menjaga versi PRD dan kontrak, kepemilikan perubahan, dan handoff per slice. Jika hanya satu layer yang punya task, Codex fokus ke layer itu.

## Model agent per fase

Sesi utama mengikuti model yang kamu pilih. Untuk subagent, pilih model dan `reasoning_effort` saat memberi task. **Luna** adalah `gpt-6-luna` dan **Sol** adalah `gpt-6.2-sol`.

| Jenis task | Model dan effort |
|---|---|
| Perubahan yang mengikuti pola existing, seperti menambah field PXS, mengubah validasi, atau menyesuaikan mapper dan handler | **Luna XHigh** (`xhigh`) |
| Implementasi yang menyentuh beberapa modul atau review diff yang berpotensi melebar | **Luna Max** (`max`) |
| Perubahan transaksi, migrasi data lama, atau bug lintas service yang sulit ditelusuri | **Luna Max** untuk penelusuran awal dan implementasi. Eskalasi ke **Sol XHigh** bila perlu planning, analisis, atau troubleshooting yang sangat mendalam. Lanjutkan implementasi dengan **Luna Max** berdasarkan hasil analisis. |

Aturan jenis task di atas berlaku di semua fase dan menjadi acuan ketika task cocok dengan lebih dari satu peran. Untuk task yang memenuhi beberapa kategori, gunakan level Luna yang lebih tinggi. Sol menghasilkan temuan, rencana, dan langkah verifikasi. Penulisan source, test, dan migration SQL, penerapan patch, serta regenerasi client dikerjakan Luna.

| Fase | Agent utama fase | Jalur FE | Jalur BE / DDL |
|---|---|---|---|
| 1. WSDEV | `wsdev-lead` · Sol `medium` untuk pre-read dan estimasi | `fe-access-requirement-analyst` atau `prd-reviewer` · Sol `medium` | `be-access-api-contract-analyst` atau spesialis repo · Sol `medium` untuk pemetaan dampak |
| 2. Slicing UI | `ui-slicing-lead` · Luna `xhigh` | `ui-slicing-lead` · Luna `xhigh` untuk UI. `fe-access-impact-analyst` · Sol `medium` untuk analisis dampak. | Spesialis CBM · Luna `high` untuk inventaris terarah |
| 3. Desain database | `be-ddl-physical-erd-analyst` · Luna `max` | `ui-slicing-lead` · Luna `xhigh` untuk bukti UI dan perubahan yang mengikuti pola existing | `be-ddl-physical-erd-analyst` · Luna `max`. Eskalasi analisis ke Sol jika diperlukan; berjalan paralel dengan fase 4 API payload contract. |
| 4. API payload contract | `api-contract-lead` · Sol `high` | `compatibility-analyst` · Sol `medium` | `be-access-api-contract-analyst` atau spesialis repo · Sol `high`; berjalan paralel dengan desain database fase 3. |
| 5. Spesifikasi teknis dan plan | `technical-plan-lead` · Sol `high` | `implementation-planner` atau spesialis FE · Sol `medium` | Spesialis service · Sol `medium` untuk kontribusi repo; plan memakai hasil fase 3 dan 4 serta menandai dependency yang belum tuntas. |
| 6. Implementasi API | `api-implementation-lead` · Luna `xhigh` atau `max` sesuai jenis task | `ui-integration-lead` · Luna `xhigh` atau `max` untuk client dan mapping | `api-implementation-lead` · Luna `xhigh` atau `max` untuk implementasi dan verifikasi |
| 7. Integrasi UI | `ui-integration-lead` · Luna `xhigh` atau `max` sesuai jenis task | `ui-integration-lead` · Luna `xhigh` atau `max` untuk wiring dan pengujian | `api-implementation-lead` atau spesialis service · Luna `xhigh` untuk verifikasi terarah, `max` untuk debugging lintas service |

Kolom agent utama berlaku jika peran itu didelegasikan. Satu agent bisa merangkap agent utama dan pemilik jalur yang sama. Pada WSDEV, spesialis DDL yang hanya memetakan dampak memakai Sol `medium` selama task tersebut sebatas analisis.

- **Handoff setelah eskalasi.** Berikan Sol task analisis terpisah. Catat pemicu eskalasi, bukti, perubahan yang direncanakan, dan cara memverifikasinya. Teruskan hasilnya ke Luna Max untuk melanjutkan implementasi.
- **Ketersediaan model.** Jika sesi tidak bisa menjalankan Luna dengan effort yang dipilih, laporkan kendala pada task implementasi dan lanjutkan pekerjaan lain yang siap. Gunakan Sol untuk planning, analisis, atau troubleshooting yang relevan.

## Struktur workspace

~~~text
groapp/
├── groapp-be/         repo backend dan DDL
├── groapp-fe/         repo frontend dan GroApp Lib
├── development-kit/   template dan catatan fitur
├── .agents/           skill GroApp
├── .codex/            konfigurasi dan agent Codex
└── AGENTS.md          instruksi workspace
~~~

## Mulai fitur

Untuk membuat record secara manual, jalankan PowerShell ini dari root workspace dengan nama fitur yang dipilih.

~~~powershell
$feature = 'nama-fitur'
$target = Join-Path 'development-kit/features' $feature
if (Test-Path -LiteralPath $target) { throw "Folder fitur sudah ada: $target" }
[IO.Directory]::CreateDirectory((Join-Path (Get-Location).Path $target)) | Out-Null
Copy-Item -Path 'development-kit/feature/*' -Destination $target
~~~

Isi tautan issue dan versi PRD di dokumen WSDEV. Untuk bagian yang tidak relevan, tulis `N/A` dan alasannya. Jika tim sudah memiliki dokumen pada tahap tersebut, isi tautannya di kit dan lanjutkan dari sana.

Di VPS Linux, jalankan dari root workspace:

~~~bash
feature='nama-fitur'
mkdir -p -- development-kit/features
mkdir -- "development-kit/features/$feature" &&
  cp -- development-kit/feature/*.md "development-kit/features/$feature/"
~~~

## Sinkronisasi kit

Edit kit langsung di workspace laptop. Ikuti [alur bundle](sync-bundle.md) untuk commit dan menerapkan pembaruan di VPS.

## Kerjakan FE dan BE secara paralel

Gunakan [plan implementasi](feature/05-spesifikasi-plan.md#plan-implementasi) sebagai daftar task bersama. Kaitkan task FE, BE, dan DDL dengan `UI-xx`, `API-xx`, atau `DB-xx` yang relevan. Jalankan task saat prasyaratnya sendiri siap. Jika satu endpoint tertahan, lanjutkan task yang independen.

Untuk task FE di fase mana pun yang mencari, memilih, menyusun, mengubah, atau memverifikasi komponen `@pxs/lib`, gunakan tools MCP `pxs` untuk memeriksa dokumentasi, API, props/variant, dan contoh penggunaan. Cocokkan hasilnya dengan versi package, export, dan source pada repo FE pemilik; catat rujukan MCP dan bukti repo secara terpisah. Jika MCP tidak tersedia atau tidak memuat jawaban, catat keterbatasannya lalu gunakan CBM dan source repo tanpa menebak API komponen.

**Workspace fase 2:** Worktree bukan prasyarat slicing UI maupun implementasi FE fase 2. Kerjakan slicing di workspace aktif dan implementasi UI pada checkout biasa repo FE pemilik, memakai branch yang telah ditetapkan. Jangan membuat worktree hanya karena memasuki fase 2. Periksa dan pertahankan perubahan lokal yang ada; jika benturan scope membuat checkout tidak aman, minta arahan sebelum memindahkan atau membuang perubahan.

| Kondisi | Jalur FE | Jalur BE / DDL |
|---|---|---|
| PRD disepakati, kontrak sedang disiapkan | Implementasikan bagian UI dari `@pxs/lib` yang sudah jelas, seperti layout, navigasi, dan validasi input. Tautkan prototype PO dan source FE secara terpisah per slice. | Telusuri service dan schema existing. Gunakan PRD, bukti source UI jika tersedia, atau prototype PO sebagai konteks desain sementara. Fase 2 tidak menahan analisis DB independen. |
| Kontrak slice disepakati | Kerjakan state dan mapping sesuai kontrak. Jika sumber OpenAPI yang disepakati sudah tersedia, siapkan generated client dengan `npm run api:sync` sesuai alur repo. | Implementasikan API sesuai versi kontrak yang sama dan penuhi prasyarat schema pada task yang membutuhkannya. |
| Endpoint yang dibutuhkan suatu aksi sudah terverifikasi di environment tujuan | Verifikasi aksi tersebut lewat UI dan catat buktinya. | Serahkan method/path, versi kontrak, environment, dan bukti request/response. Lanjutkan endpoint lain yang masih dikerjakan. |

## Aturan repo dan bukti verifikasi

1. **Sebelum mulai atau delegasi**, tentukan repo pemilik dan path yang akan ditinjau atau diubah. Untuk setiap repo, baca instruksi root dan instruksi tambahan di path terkait. Buka juga constitution, aturan per path, profil proyek, README, atau SOP repo yang relevan. Repo yang menyimpan aturan di `CLAUDE.md`, `.claude/rules/`, atau `.github/` tetap perlu dibaca sesuai scope. Untuk discovery yang belum menemukan semua path, mulai dari aturan root dan perbarui daftar saat scope diketahui.
2. **Bawa aturan ke task.** Sesi utama meneruskan sumber aturan, dampaknya pada pekerjaan, dan pemeriksaan wajib per repo ke agent. Agent mengonfirmasi aturan yang dipakai sebelum mengubah file. Terapkan langkah yang sama saat sesi utama mengerjakan task langsung. Jika aturan yang relevan bertentangan dan prioritasnya belum jelas, catat keputusan yang dibutuhkan dan lanjutkan task independen yang siap.
3. **Catat bukti di handoff fase yang aktif.** Gunakan tabel temuan, verifikasi, atau handoff yang sudah ada. Catat `task / slice`, repo dan path, tautan aturan, pemeriksaan yang berlaku, serta hasil dan bukti atau blocker. Di fase analisis atau desain, catat bagaimana aturan memengaruhi keputusan dan pemeriksaan yang perlu diteruskan. Jalankan pemeriksaan kode, kontrak, atau runtime ketika menjadi bagian deliverable fase itu.
4. **Periksa hasil sebelum menutup task.** Untuk pemeriksaan yang berlaku, catat `Lulus`, `Gagal`, atau `Belum dijalankan` beserta bukti atau alasannya. Pakai `N/A` dengan alasan jika pemeriksaan memang tidak berlaku. Catat command atau hasil review serta tautan output bila tersedia. Jika pemeriksaan gagal pada file yang diubah task, pertahankan task terbuka dan catat perbaikannya. Jika kegagalan hanya terjadi pada file tidak berubah di luar scope, catat sebagai baseline dan jalankan pemeriksaan terarah; kegagalan tersebut tidak menahan task kecuali task/release gate secara eksplisit mensyaratkannya. Pemeriksaan wajib yang belum dijalankan tetap menahan penutupan.

## Jalankan task dengan JK Work

Prompt yang meminta Codex mengerjakan atau melanjutkan task yang terhubung memicu timer dan sinkronisasi status JK Work. Untuk pemeriksaan status, penjelasan, atau permintaan tanpa tracking, gunakan MCP secara baca saja bila diperlukan. Pada iterasi yang menghasilkan pekerjaan atau keputusan status, parent juga menerbitkan catatan progres di task JK sesuai format di bawah.

JK Work mendukung usage AI per sesi waktu. Riwayat sesi menampilkan model serta token input/output; MCP menerima `ai_usage` pada `stop_session`, `edit_session`, dan `create_manual_session`. Setiap item usage menyimpan `model`, `input_tokens`, dan `output_tokens`, dengan token cache opsional.

Isi `ai_usage` pada sesi yang bersangkutan agar JK menampilkan rincian di tiap sesi dan menghitung ringkasan task dari sesi-sesi itu. Untuk beberapa model dalam satu sesi, kirim satu item per model. Jangan menaruh token/model hanya di `note` atau komentar progres; `note` adalah teks bebas dan tidak menjadi usage terstruktur.

1. **Cocokkan task dan cek prasyarat.** Ambil `workspace_id`, `list_id`, dan `task_id` (graph ID) dari plan fase 5, handoff fitur, atau tautan task JK. Verifikasi dengan `get_task` dan cocokkan scope, layer, serta parent bila judul berulang. Jika belum ada ID, gunakan `search_tasks` di list fitur dan cek subtask dari parent yang sesuai. Simpan ID terverifikasi di record fitur. ID fitur dari PRD JK Docs tidak bisa dipakai sebagai ID task JK Work. Jika tidak ada kandidat unik atau MCP gagal, lanjutkan pekerjaan lokal yang sudah jelas dan laporkan tracking atau status JK yang tertunda.
2. **Mulai saat pekerjaan siap.** Sesi utama menangani MCP, termasuk untuk task delegasi. Ambil nilai status lewat `list_statuses` untuk list itu. Sebelum kerja aktif atau delegasi, panggil `start_session`, simpan `session_id` dan waktu mulai yang dikembalikan JK, lalu gunakan `update_task` untuk status setara *On-Progress*. Catat peserta sesuai [alur telemetri token](#telemetri-token-per-sesi-jk). Satu task JK yang dikerjakan bersama FE dan BE memakai satu timer. Task JK yang berbeda boleh memakai timer masing-masing selama aktif. Jika JK sudah menandai task selesai, lakukan review secara baca saja dan jangan buka ulang statusnya. Untuk prasyarat yang terbukti belum siap, sinkronkan status setara *Blocker* tanpa memulai timer. Catat alasan dan syarat pembukaannya.
3. **Hentikan pada akhir kerja aktif.** Kumpulkan angka dari parent dan executor sesuai [alur telemetri token](#telemetri-token-per-sesi-jk), lalu panggil `stop_session` dengan `workspace_id`, `session_id`, dan `ai_usage` bila tersedia. `create_manual_session` menerima `ai_usage` yang sama untuk sesi yang dicatat manual; `edit_session` dapat memperbarui usage sesi milik sendiri. Hentikan timer saat task selesai, dijeda, dibatalkan, dialihkan, atau mulai menunggu blocker maupun keputusan. Hentikan sebelum mengakhiri turn, termasuk saat telemetri terkendala atau update status awal gagal. Saat melanjutkan kerja, buat sesi baru setelah sesi sebelumnya terkonfirmasi berhenti. Catat hasil kerja dan bukti verifikasi di handoff fitur bersama ID task JK.
4. **Sinkronkan hasil berdasarkan scope fase/task.** Gunakan `get_task` untuk memeriksa status terbaru dan hormati perubahan pengguna. Gunakan *Completed* ketika acceptance criteria untuk scope task yang tercatat selesai dan pemeriksaan repo yang berlaku lulus.
   - **Slicing fase 2:** task yang hanya mencakup slicing selesai saat `02-slicing-ui.md` memuat aksi/screen, kriteria, keputusan PXS, bukti PRD/prototype yang tersedia, state, dan handoff data/API. Source FE atau API yang belum ada dicatat pending secara terpisah; status Completed tidak mengklaim implementasi source.
   - **Implementasi UI fase 2:** task FE selesai ketika route/screen, interaksi, state/draft, validasi client yang disepakati, dan pemeriksaan FE scope task selesai. API read/write, persistence, konflik server, dan E2E API nyata dikerjakan pada task API/integrasi; hal itu tidak menahan task FE kecuali tercantum jelas dalam acceptance criteria task tersebut.
   - **Task gabungan:** jika satu task memang meliputi beberapa layer/fase, semua criteria gabungannya tetap berlaku. Untuk task terpisah, sinkronkan status masing-masing berdasarkan deliverable task itu; jangan menambahkan kriteria fase berikutnya secara implisit.
   Pertahankan *On-Progress* jika deliverable dalam scope masih tersisa. Gunakan *Blocker* bila prasyarat scope task belum tersedia. Baca ulang setelah `update_task`; jika status tidak tersedia atau update gagal, catat di handoff. Setelah status akhir dibaca ulang, kirim satu komentar progres per task JK yang disentuh pada iterasi itu, baik status berubah maupun tetap *Completed*, *On-Progress*, atau *Blocker*. Jangan mengubah status *Completed* hanya untuk mengirim komentar.

### Telemetri token per sesi JK

1. **Ikat peserta ke timer.** Catat `workspace_id`, `task_id`, `session_id`, dan waktu mulai dari JK. Catat ID thread Codex parent dan setiap executor yang ikut mengerjakan task itu. Minta executor mengembalikan ID thread aktual bersama model, effort, dan sumber telemetri yang dipakai. Gunakan identitas thread yang terverifikasi. Jika satu thread menangani beberapa task dalam rentang yang sama dan atribusinya belum terbukti, tandai usage thread tersebut parsial atau tidak tersedia untuk task terkait.
2. **Kumpulkan usage sebelum stop.** Ambil input dan output per model dari event runtime pada thread yang terikat ke timer, sesuai rentang kerja. Abaikan salinan dari executor jika event yang sama sudah dihitung dari transcript. Kirim hanya angka yang dapat ditelusuri ke sumber tepat dan gunakan field cache terpisah bila tersedia. Jika hanya sebagian peserta atau event terbaca, laporkan `subtotal/parsial` dan sebutkan bagian yang kurang.
3. **Simpan hasil per sesi.** Pada `stop_session` atau `create_manual_session`, kirim `ai_usage` berisi total lengkap yang diketahui untuk sesi tersebut per model: `model`, `input_tokens`, dan `output_tokens`; sertakan token cache terpisah bila tersedia. Jika satu sesi memakai beberapa model, kirim beberapa item di array itu. Jangan menaruh total lintas sesi di setiap sesi: ringkasan task harus berasal dari catatan sesi JK. Jika tidak ada angka yang tersedia, hilangkan field tersebut. Nilai `[]` menghapus usage lama. Jika waktu akhir sudah terkonfirmasi dan pembacaan ulang menemukan tambahan usage dalam sesi yang sama, perbarui sesi milik sendiri lewat `edit_session` dengan seluruh array yang benar, termasuk angka dari model yang sudah tercatat. Selama sinkronisasi belum terkonfirmasi, simpan hasil, bukti sumber, dan status sinkronisasi berdasarkan `workspace_id / task_id / session_id` di file usage lokal fitur. Setelah usage atau keterangan telemetry tidak tersedia terkonfirmasi tercatat di JK Work melalui readback atau komentar yang menyebut `session_id`, hapus file `jk-usage-<session_id>.local.json` dan checkpoint pasangannya jika ada. Pertahankan ID sesi, status sinkronisasi, cakupan, dan sumber bukti di `jk-work-sessions.local.md`. File lokal yang masih pending tidak boleh di-commit.

Contoh field untuk satu sesi (gunakan angka aktual yang terukur):

```json
{
  "ai_usage": [
    { "model": "litellm/coding", "input_tokens": 88643, "output_tokens": 75 }
  ]
}
```

Kirim nilai ini sebagai properti `ai_usage` ke tool JK Work; jangan menyalinnya ke `note`. JK menampilkan rincian per sesi dan menghitung ringkasan usage dari sesi-sesi task.

Gunakan [collector `jk_usage.py`](tools/jk_usage.py) dari root workspace dengan Python 3.10 atau lebih baru. Collector membaca metadata dari log JSONL Codex dan menghasilkan JSON lokal. Parent yang meneruskan `stop_session_ai_usage` ke field `ai_usage` pada MCP.

Contoh PowerShell untuk satu parent dan satu executor baru. Isi variabel ID dari JK dan Codex. `$featurePath` adalah folder record fitur.

```powershell
$checkpoint = Join-Path $featurePath "jk-usage-checkpoint-$sessionId.local.json"
$usageFile = Join-Path $featurePath "jk-usage-$sessionId.local.json"
$parentSource = "parent=thread:$env:CODEX_THREAD_ID"

# Ambil checkpoint segera setelah start_session, sebelum kerja dan delegasi.
$baseline = python development-kit/tools/jk_usage.py checkpoint --workspace-id $workspaceId --task-id $taskId --session-id $sessionId --participant $parentSource
if ($LASTEXITCODE -eq 0) { $baseline | Set-Content -LiteralPath $checkpoint -Encoding utf8 }

# Jalankan setelah executor selesai dan sebelum stop_session.
$through = [DateTimeOffset]::UtcNow.ToString('o')
$usage = python development-kit/tools/jk_usage.py collect --checkpoint $checkpoint --through $through --participant $parentSource --participant "executor=thread:$executorThreadId" --from-start executor
if ($LASTEXITCODE -eq 0) { $usage | Set-Content -LiteralPath $usageFile -Encoding utf8 }
```

Ulangi `--participant` untuk setiap thread yang dipakai. Pakai `--from-start <role>` hanya jika transcript executor dimulai untuk sesi JK itu. Untuk thread yang dipakai ulang, ambil checkpoint sebelum kerja dimulai dan sertakan lagi sumbernya saat collect. Gunakan `ROLE=file:<path transcript terverifikasi>` jika log perlu ditentukan lewat path. Jika sumber peserta tidak bisa dibaca, simpan bukti yang tersedia dan tandai sesi parsial. Saat membaca ulang setelah stop terkonfirmasi, gunakan `ended_at` dari JK sebagai nilai `--through` dan perbarui file usage per sesi yang sama.

Counter menunjukkan token sampai event terakhir yang terbaca dalam batas waktu pengambilan. Request model yang melintasi batas timer tidak bisa dibagi berdasarkan timestamp. Catat keterbatasan itu jika memengaruhi cakupan sesi.

### Catatan progres per iterasi di JK Work

Komentar dibuat saat timer dihentikan, pekerjaan dijeda, diblokir, dialihkan, atau scope task selesai. Buat satu komentar melalui `mcp__jk_work__create_task_comment` untuk setiap task JK yang dikerjakan. Bila beberapa layer mengerjakan satu task bersama, kirim satu ringkasan gabungan. Bila satu iterasi mencakup task berbeda, kirim komentar yang sesuai pada masing-masing task. Simpan ID task, ID sesi, dan rentang waktu di catatan tracking. Untuk iterasi tanpa timer, catat rentang waktu UTC di handoff lokal.

Komentar wajib memuat hasil singkat, bukti, status JK terakhir yang terkonfirmasi, alasan status berubah atau tetap, serta log model dan token input/output. Di bagian **Alasan status**, sertakan pekerjaan yang tersisa atau blocker dan syarat lanjut jika ada. Isi log model dari sesi utama dan setiap agent, termasuk role, model, reasoning effort, dan penanda inherited/fallback bila berlaku. Di setiap assignment, minta executor mengembalikan model dan effort aktual, angka input/output yang diekspos runtime, serta sumber telemetri. Jika telemetri tidak tersedia, catat `not exposed to executor`.

Saat komentar menutup task berstatus *Completed*, sertakan **akumulasi task** dari seluruh sesi timer yang tercatat untuk pengerjaan task itu, termasuk sesi jeda dan lanjutan. Pakai catatan usage per sesi. Komentar lama yang masih mencantumkan `session_id` dan angka per sesi bisa dipakai sebagai bukti tambahan. Hitung setiap ID tepat sekali dan abaikan total kumulatif dari komentar terdahulu. Tampilkan token sesi terakhir dan akumulasi task secara terpisah. Jika ada sesi tanpa telemetri, tandai total task `subtotal/parsial` dan cantumkan jumlah sesi yang cakupannya belum lengkap. Simpan ID sesi tersebut di catatan usage per sesi. Jika semua angka tidak tersedia, catat demikian. Untuk task yang belum selesai, komentar tetap melaporkan total sesi iterasi tersebut.

Token input/output hanya dicatat sebagai angka bila runtime benar-benar mengekspos usage. Jika sebagian usage tidak tersedia, beri label `subtotal/parsial`; jika tidak tersedia sama sekali, tulis `tidak diekspos oleh runtime — tidak diestimasi`. Jangan menyimpulkan token dari panjang percakapan. Jumlahkan input dan output secara terpisah. Total gabungan input+output hanya boleh disebut lengkap jika semua komponennya tersedia; field cache dilaporkan terpisah kecuali runtime menyatakan cara memasukkannya ke hitungan input/output. `ai_usage` pada timer hanya bisa diisi dengan angka tepat yang tersedia; komentar saja tidak dapat membuat telemetry yang tidak diekspos menjadi tersedia.

Gunakan format berikut dan isi berdasarkan bukti iterasi:

```text
Status: <status sebelum> → <status akhir terkonfirmasi; atau tetap <status>>
Hasil: <summary progress singkat>
Bukti/verifikasi: <hasil pemeriksaan dan lokasi bukti>
Alasan status: <mengapa status berubah atau tetap, termasuk sisa pekerjaan, blocker, dan syarat lanjut bila ada>
Log model: <role/agent — model — reasoning effort — inherited/fallback jika berlaku>
Token sesi: per model <model: input/output; ...>; input <angka/subtotal/unavailable>; output <angka/subtotal/unavailable>; total gabungan <angka bila lengkap>; kelengkapan <lengkap/parsial/tidak tersedia>; sumber <runtime/field atau tidak tersedia>
Token task kumulatif (wajib saat menutup Completed): input <angka/subtotal/unavailable>; output <angka/subtotal/unavailable>; total gabungan <angka bila lengkap>; cakupan <jumlah sesi dengan angka dari total sesi>
```

Jika pengguna meminta tanpa komentar JK untuk run tertentu, jangan panggil tool komentar; simpan ringkasan yang sama di handoff lokal dan laporkan bahwa publikasi JK ditiadakan.

Verifikasi hasil `create_task_comment` dari respons MCP. Jika komentar gagal dibuat atau hasilnya tidak pasti, periksa komentar task bila perlu, catat publikasi sebagai tertunda di handoff fitur, dan laporkan; jangan mengklaim komentar terkirim.

Simpan catatan timer yang belum terkonfirmasi berhenti di `jk-work-sessions.local.md` dalam folder fitur. Keluarkan file itu dari commit. Sebelum memanggil `start_session`, periksa catatan yang tertinggal dan catat `workspace_id`, `task_id`, serta waktu upaya mulai. Tambahkan `session_id` segera setelah MCP mengembalikannya. Hapus entri setelah stop terkonfirmasi atau setelah JK menunjukkan tidak ada sesi dari upaya tersebut. Jika hasil start tidak pasti atau ID sesi hilang, periksa timer yang terkait di JK sebelum mencoba start lagi. Jika stop gagal sementara, ulangi dengan ID yang sama. Laporkan ID sesi dan statusnya bila stop belum terkonfirmasi. Biarkan timer dari pekerjaan lain dikelola pemiliknya.

## Tingkat bukti UI dan kelanjutan fase

Pisahkan tiga jenis bukti saat mengisi handoff:

- **PRD/WSDEV:** aturan bisnis dan keputusan produk yang disepakati.
- **Prototype PO:** maksud tampilan dan alur; catat URL, route/halaman, tanggal pemeriksaan, dan elemen yang terlihat. Prototype bukan bukti API, persistence, permission enforcement, atau data runtime.
- **Source/preview implementasi FE:** perilaku yang benar-benar dibuat; gunakan untuk mengonfirmasi field, validasi, state, dan mapping aktual.

Ketiadaan `02-slicing-ui.md` atau source FE tidak memblokir analisis DB, technical plan, atau kontrak untuk bagian yang sudah jelas. Gunakan PRD, prototype bila tersedia, dan bukti backend; tandai hanya keputusan/tugas yang bergantung pada interaksi UI belum terverifikasi sebagai provisional. Perbarui handoff saat slicing/source tersedia. Integrasi dan verifikasi akhir tetap memerlukan source FE serta API nyata.

## Jalankan WSDEV dengan Codex

Buka root workspace sebagai folder utama sesi Codex. Status **trusted** memungkinkan Codex memuat role bernama dari [konfigurasi workspace](../.codex/config.toml). Jika role bernama belum termuat, Codex memakai definisi role tersebut sebagai instruksi untuk agent yang tersedia. Jika sesi tidak mendukung delegasi, Codex menjalankan skill fase dan CBM secara langsung.

Pakai file `development-kit/features/<nama-fitur>/01-wsdev.md` yang sama sepanjang workshop.

| Mode | Berikan ke Codex | Hasil yang dicatat |
|---|---|---|
| **Persiapan** | PRD atau kutipan, versi bila diketahui, nama fitur, dan repo FE/BE bila sudah jelas | Dampak per requirement, bukti CBM atau source, estimasi per layer, dan agenda pertanyaan untuk PO |
| **Sesi** | File WSDEV fitur dan catatan diskusi 3–4 jam | Keputusan per requirement, PIC dan tenggat feedback, serta revisi estimasi |
| **Penutupan** | File WSDEV fitur, versi PRD final, dan konfirmasi PO serta DEV | Scope rilis, estimasi hasil review, isu tersisa, dan handoff ke slicing UI |

Saat persiapan, `wsdev-lead` memakai role dari repo pemiliknya sesuai kebutuhan fitur. DEV memvalidasi estimasi dan PO mengelola feedback serta keputusan produk. Penutupan tetap berstatus menunggu kesepakatan bila konfirmasi PO dan DEV belum tersedia.

## Jalankan Slicing UI dengan Codex

Gunakan [skill `groapp-ui-slicing`](../.agents/skills/groapp-ui-slicing/SKILL.md) dan [agent `ui-slicing-lead`](../.codex/agents/ui-slicing-lead.toml) setelah tersedia PRD yang disepakati serta handoff WSDEV. Berikan path `01-wsdev.md`, root aplikasi FE, dan desain bila ada. Isi `02-slicing-ui.md` untuk fitur yang sama.

Saat menemukan dan memilih komponen, gunakan tools MCP `pxs` untuk dokumentasi/API, props, variant, dan contoh. Verifikasi pilihan terhadap versi `@pxs/lib`, export, dan source yang benar-benar dipakai repo FE, lalu catat bukti MCP serta bukti repo pada `02-slicing-ui.md`. Jika MCP tidak tersedia, gunakan fallback CBM/source dan tandai keterbatasannya.

Keluaran fase ini adalah slice per aksi pengguna dan komponen dari `@pxs/lib` yang dipakai. Untuk Hi-Fi, PRD yang disepakati—termasuk preview/wireframe ASCII per feature—menjadi acuan utama struktur layar, field, kontrol, aksi, state, validasi, dan permission. Prototype PO mendukung interpretasi visual dan flow untuk detail yang belum dijelaskan PRD; prototype tidak mengganti atau menimpa requirement PRD. Jika keduanya berbeda, catat selisihnya, minta PO memperbarui PRD atau menetapkan keputusan, lalu lanjutkan bagian yang independen.

Untuk setiap slice, catat ID/tautan PRD dan bagian ASCII yang berlaku, URL/route serta state prototype PO yang diperiksa dan tanggal pemeriksaan, lalu komponen PXS dan source/preview FE secara terpisah. Sebelum implementasi, petakan requirement PRD/ASCII ke intent prototype, komponen PXS, dan source yang akan dibuat. Setelah implementasi, rekonsiliasi source/preview terhadap peta tersebut per aksi dan state; tandai sesuai, berbeda, atau belum diverifikasi beserta tindak lanjutnya. Prototype tetap bukti intent visual/flow, bukan bukti implementasi, API, permission runtime, atau persistence.

Bila source FE belum ada, slicing dari PRD/ASCII dan prototype dapat dihandoff dengan status implementation pending; jangan menyebutnya UI implemented. Jika API baru belum siap, kerjakan bagian layar yang independen. Integrasi dengan API asli dilakukan di fase 7.

Penutupan task mengikuti scope-nya: task slicing-only dapat berstatus *Completed* setelah `02-slicing-ui.md` memuat slice, kriteria, keputusan PXS, bukti PRD/ASCII dan prototype yang tersedia, state, serta handoff walaupun source FE/API masih pending. Task UI implementation dapat berstatus *Completed* setelah kriteria FE dan pemeriksaan scope lulus, serta requirement PRD/ASCII yang masuk scope task sudah direkonsiliasi terhadap source/preview; persistence tetap dapat menunggu API. Catat gap di luar scope atau sisa API/integrasi sebagai deliverable terpisah dan jangan menyatakan seluruh slice Hi-Fi cocok bila masih ada gap. Status tersebut tidak menyatakan data aktual telah tersimpan atau diverifikasi.

## Jalankan Desain Database dengan Codex

Fase 3 desain database berjalan paralel dengan fase 4 API payload contract. Berikan PRD yang disepakati, `02-slicing-ui.md` jika tersedia, dan source/preview implementasi bila sudah ada. Jika source atau `02` belum tersedia, gunakan prototype PO dari PRD/01-wsdev atau tautan fitur sebagai konteks intent; catat route serta bukti prototype dan bedakan dari implementasi. Agent tetap menelusuri ownership/schema lewat CBM dan SQL, melanjutkan keputusan data yang stabil, serta menandai hanya rincian UI yang masih provisional. Fase 2 memperkaya desain, bukan gate untuk memulai ERD. Teruskan keputusan data ke kontrak fase 4 dan plan fase 5.

## Jalankan API Payload Contract dengan Codex

Gunakan [skill `groapp-api-contract`](../.agents/skills/groapp-api-contract/SKILL.md) dan [agent `api-contract-lead`](../.codex/agents/api-contract-lead.toml). Jalankan fase 4 paralel dengan desain database fase 3. Susun kontrak dari PRD yang disepakati, bukti consumer UI fase 2, source atau kontrak backend, serta keputusan database yang tersedia. Gunakan prototype PO untuk memahami intent dan verifikasi route, DTO, izin, serta perilaku API pada service pemilik.

Wajib ikuti alur kontrak setiap repo BE pemilik sesuai [aturan repo dan bukti verifikasi](#aturan-repo-dan-bukti-verifikasi). Catat sumber aturan, artefak kanonis, dan pemeriksaan wajib per service di [template `04-api-contract.md`](feature/04-api-contract.md). Terapkan [gate kesiapan fase 4](../.agents/skills/groapp-api-contract/SKILL.md#confirm-readiness-per-endpoint-or-slice) per endpoint atau slice. Bagian yang memenuhi gate dapat diteruskan ke plan fase 5 sambil bagian yang terdampak blocker tetap berstatus `Draft`.

Rekonsiliasikan kontrak dengan keputusan fase 3 di plan fase 5 dan teruskan kasus verifikasi runtime ke fase 6. Pembuatan artefak OpenAPI atau sinkronisasi Apidog dikerjakan jika diminta dan tujuannya sudah ditentukan.

## Jalankan Spesifikasi Teknis dan Plan dengan Codex

Gunakan [skill `groapp-technical-plan`](../.agents/skills/groapp-technical-plan/SKILL.md) dan [agent `technical-plan-lead`](../.codex/agents/technical-plan-lead.toml). Susun fase 5 dari PRD, bukti UI fase 2, handoff desain database fase 3, dan kontrak API fase 4. Rekonsiliasikan perilaku, dependency, urutan rollout dan estimasi; tandai hanya keputusan atau task yang masih menunggu sebagai provisional. Task implementasi dimulai berdasarkan prasyaratnya sendiri setelah plan ini mencatat hasil kedua handoff.

## Jalankan Implementasi API dengan Codex

Gunakan [skill `groapp-api-implementation`](../.agents/skills/groapp-api-implementation/SKILL.md) dan [agent `api-implementation-lead`](../.codex/agents/api-implementation-lead.toml). Berikan task dari plan fase 5, versi kontrak fase 4, repo BE pemilik, dan prasyarat schema bila ada. Agent memakai CBM untuk menelusuri route sampai repository, mengimplementasikan bagian yang diminta, dan mencatat hasil verifikasi di `06-implementasi-api.md`.

Serahkan handoff per endpoint segera setelah ada hasil verifikasi. Sertakan versi kontrak, branch/PR, environment, dan contoh respons. Catat `Kode siap` atau `API terverifikasi` agar FE tahu aksi mana yang sudah bisa diuji.

## Jalankan Integrasi UI dengan Codex

Gunakan [skill `groapp-ui-integration`](../.agents/skills/groapp-ui-integration/SKILL.md) dan [agent `ui-integration-lead`](../.codex/agents/ui-integration-lead.toml). Untuk persiapan client dan mapping, berikan referensi UI fase 2, kontrak fase 4, dan root aplikasi FE. Tambahkan handoff fase 6 per endpoint untuk verifikasi dengan API asli. Agent menelusuri alur data lewat CBM dan source, lalu menentukan repo pemilik client.

Jika task integrasi menambah, mengganti, atau menyusun komponen PXS, gunakan MCP `pxs` untuk API dan contoh komponen, lalu verifikasi export serta implementasi terhadap versi package di repo FE pemilik. Pisahkan bukti dokumentasi komponen dari bukti kontrak dan runtime API.

Di repo pemilik, gunakan `npm run api:sync` sesuai workflow repo jika kontrak Apidog atau transformer berubah, atau output perlu dibuat ulang. Periksa snapshot OpenAPI dan generated client Orval sebelum wiring UI. Catat hasil sync, versi client yang dikonsumsi aplikasi, dan bukti uji UI dengan API asli di `07-integrasi-ui.md`.

## Alur dan keluaran

| Tahap | Penanggung jawab | Keluaran dan handoff |
|---|---|---|
| 1. [WSDEV](feature/01-wsdev.md) | PO + DEV, dibantu `wsdev-lead` | Versi PRD disepakati, estimasi tervalidasi, dan keputusan siap dibawa ke slicing UI |
| 2. [Slicing UI](feature/02-slicing-ui.md) | DEV, dibantu `ui-slicing-lead` | Slice, komponen PXS Lib, referensi prototype PO dan status implementasi FE, serta kebutuhan data per slice |
| 3. [Desain database](feature/03-database.md) | DEV, dibantu `be-ddl-physical-erd-analyst` | Desain dari PRD dan bukti tersedia; berjalan paralel dengan kontrak fase 4; keputusan schema/migrasi stabil dapat maju dari prototype, rincian UI-dependent ditandai provisional |
| 4. [API payload contract](feature/04-api-contract.md) | DEV, dibantu `api-contract-lead` | Versi kontrak bersama dan kasus verifikasi; dikerjakan paralel dengan fase 3 dengan detail yang bergantung pada schema tetap provisional |
| 5. [Spesifikasi teknis dan plan](feature/05-spesifikasi-plan.md) | DEV, dibantu `technical-plan-lead` | Plan lintas repo memakai hasil fase 3 dan 4, dengan task dan dependency yang jelas |
| 6. [Implementasi API](feature/06-implementasi-api.md) | DEV, dibantu `api-implementation-lead` | Implementasi BE bersamaan dengan persiapan FE dan handoff per endpoint terverifikasi |
| 7. [Integrasi UI](feature/07-integrasi-ui.md) | DEV, dibantu `ui-integration-lead` | Client FE sesuai kontrak dan bukti uji UI dengan API asli per kriteria penerimaan |

Fase 3 desain database dan fase 4 API payload contract dapat berjalan paralel. Fase 4 menetapkan kontrak endpoint dari bukti yang tersedia dan menandai detail yang bergantung pada keputusan database sebagai draft. Setelah kedua handoff tersedia, gunakan hasilnya untuk menyelesaikan spec dan plan fase 5 sebelum task terdampak masuk implementasi.

## Peta repo

| Area | Repo |
|---|---|
| Login, sesi, role, workspace, company, unit, dan kontak | `be-groapp-access` |
| Produk, jasa, katalog, stok, dan lokasi | `be-groapp-supplychain` |
| Import, export, status job, dan file hasil | `be-groapp-exim-worker` |
| Endpoint dan data HRM | `be-groapp-hrm` |
| Migration dan seed sesuai schema yang dimiliki | `be-groapp-ddl` |
| Layar, API client, dan state UI | Repo terkait di folder [groapp-fe](../groapp-fe). Catat lokasinya saat slicing. |

Pakai [template spec Access](../groapp-be/be-groapp-access/references/spec-template.md), [alur PRD ke API contract](../groapp-be/be-groapp-access/docs/workflow-api-analyst-prd-to-api-contract.md), [contoh kontrak akses kontak](../groapp-be/be-groapp-access/docs/manajemen-kontak/api-contract_manajemen-kontak.md), dan [panduan migrasi DDL](../groapp-be/be-groapp-ddl/README.md) sebagai rujukan. CLI migrator di checkout ini memakai `dev`, `test`, atau `prod`. [Kode migrator](../groapp-be/be-groapp-ddl/migrator/main.go#L369)

## Contoh penyambung antar tahap

Contoh hipotetis untuk fitur **catatan internal produk**:

| PRD | UI | Database | API | Bukti integrasi |
|---|---|---|---|---|
| `REQ-01` Editor dapat menyimpan dan melihat catatan internal produk. | `UI-01` Field opsional pada form edit dengan state menyimpan dan gagal. | `DB-01` Rancangan kolom nullable. Data lama tetap dapat dibaca. | `API-01` edit dan `API-02` detail. Tetapkan beda antara field hilang, `null`, dan string kosong. | Setelah save dan reload, catatan tampil. Pengguna tanpa izin mendapat state akses ditolak. |

FE dapat memasang field dan validasinya sambil BE/DDL meninjau schema. Setelah kontrak disepakati, FE menyiapkan client dan mapping saat BE mengerjakan endpoint. Skenario **simpan lalu reload** dapat diuji ketika endpoint edit dan detail yang dipakai skenario itu sudah terverifikasi.

## Instruksi opsional untuk mempersempit pekerjaan

Contoh rinci ini dipakai kalau kamu ingin menentukan mode, task, atau scope tertentu. Untuk penggunaan sehari-hari, pakai contoh singkat di [Jalankan dari percakapan](#jalankan-dari-percakapan).

- **Persiapan WSDEV:** “Gunakan `$groapp-wsdev` dengan agent `wsdev-lead` untuk persiapan. Baca PRD [tautan/path dan versi] untuk [fitur]. Pakai CBM dan libatkan agent FE, BE, atau DDL yang relevan. Isi `development-kit/features/<nama-fitur>/01-wsdev.md` dengan bukti, estimasi, dan pertanyaan untuk PO.”
- **Sesi WSDEV:** “Gunakan `$groapp-wsdev` dalam mode sesi. Baca catatan diskusi [tautan/path atau teks] dan perbarui `01-wsdev.md` fitur ini dengan keputusan, PIC, tenggat, dan perubahan estimasi.”
- **Penutupan WSDEV:** “Gunakan `$groapp-wsdev` dalam mode penutupan. Cocokkan keputusan WSDEV dengan PRD versi [versi] dan konfirmasi PO serta DEV [bukti]. Isi handoff ke slicing UI di `01-wsdev.md`.”
- **Slicing UI:** “Gunakan `$groapp-ui-slicing` dengan agent `ui-slicing-lead`. Baca PRD yang disepakati dan `01-wsdev.md`; periksa preview ASCII yang tersedia. Jadikan PRD/ASCII acuan Hi-Fi dan prototype PO pendukung visual/flow. Petakan requirement PRD/ASCII → route/state prototype → komponen PXS/source FE, lalu rekonsiliasi hasil source/preview dan catat gap atau konflik per slice di `02-slicing-ui.md`. Cari pemakaian `@pxs/lib` lewat CBM dan source; catat aksi yang menunggu API.”
- **Desain database:** “Gunakan `$groapp-database-design` dengan agent `be-ddl-physical-erd-analyst`. Baca PRD dan `02-slicing-ui.md` bila tersedia; bila source belum ada, buka prototype PO yang ditautkan di WSDEV/fitur. Pisahkan intent prototype dari implementasi, verifikasi ownership/schema lewat CBM serta SQL, dan teruskan keputusan stabil sambil menandai detail UI-dependent provisional di `03-database.md`.”
- **API payload contract:** “Gunakan `$groapp-api-contract` dengan agent `api-contract-lead`. Jalankan paralel dengan desain database fase 3. Baca PRD, bukti UI `02-slicing-ui.md`, keputusan `03-database.md` yang tersedia, dan source route/DTO BE. Ikuti alur kontrak repo BE pemilik dan catat hasil gate per endpoint atau slice di `04-api-contract.md`.”
- **Spesifikasi teknis dan plan:** “Gunakan `$groapp-technical-plan` dengan agent `technical-plan-lead`. Baca PRD, `03-database.md`, `04-api-contract.md`, dan bukti UI `02-slicing-ui.md`, prototype PO, atau source FE. Rekonsiliasikan hasil database dan kontrak API ke task, dependency, serta estimasi, lalu catat plan di `05-spesifikasi-plan.md`.”
- **Implementasi API:** “Gunakan `$groapp-api-implementation` dengan agent `api-implementation-lead`. Implementasikan `TASK-02 / API-01` sesuai plan dan versi kontrak yang disepakati. Gunakan CBM, jalankan verifikasi yang tercantum, dan isi handoff endpoint di `06-implementasi-api.md`.”
- **Integrasi UI:** “Gunakan `$groapp-ui-integration` dengan agent `ui-integration-lead` untuk `UI-01 / API-01` di [repo FE]. Baca `02-slicing-ui.md` dan `04-api-contract.md`. Pakai CBM, siapkan client melalui `npm run api:sync` di repo pemilik bila perlu, dan kerjakan mapping dari kontrak. Verifikasi dengan API asli setelah handoff endpoint tersedia di `06-implementasi-api.md`. Catat status atau blocker per aksi di `07-integrasi-ui.md`.”
