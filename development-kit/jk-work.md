# Integrasi JK Work MCP

Developer memberi PRD, tautan task [JK](https://jk.smartlink.id/), atau nama fitur ke agent. Setelah koneksi disiapkan, sesi utama mencari atau membuat task untuk scope yang ditugaskan, menjalankan timer, menyinkronkan status, dan mencatat progres melalui MCP. Gunakan workspace dan list JK yang sudah disepakati untuk fitur itu.

## Hubungkan JK Work

Minta akses workspace dan MCP key pribadi dari pengelola JK. JK Work memakai MCP Streamable HTTP di `https://apijk.smartlink.id/rest/api/v1/workspace/mcp` dengan header `X-MCP-Key`. Gunakan referensi environment `JK_WORK_MCP_KEY` pada proses yang membuka koneksi MCP. Ikuti [setup runner dan pemeriksaan akses](runners.md). Simpan key di pengelola rahasia yang disetujui.

JK Work menangani task dan timer. Jika PRD disediakan lewat JK Docs, baca dengan koneksi JK Docs yang disediakan organisasi atau gunakan salinan PRD yang dibagikan PO. Gunakan ID graph dari JK Work untuk semua operasi task.

## Adopsi fitur yang sudah berjalan

1. Sesi utama mengambil semua halaman `search_tasks` untuk list tujuan. Simpan setiap halaman dengan penanda `truncated`, lalu gunakan `get_task` atau `get_tasks` untuk mengambil detail task yang akan dipetakan. Simpan observasi ini ke `jk-work-snapshot.local.json` di workspace fitur. Catat waktu dan sumber snapshot. Jika koneksi gagal, snapshot lama masih bisa dipakai untuk merencanakan rekonsiliasi dengan label waktu yang jelas.
2. Cocokkan scope task aktif terhadap plan dan komentar terbaru. Jika ID lama sudah terverifikasi, masukkan ke `jk-work.local.json`. Untuk task tanpa mapping, gunakan marker `[slug/TASK-xx]` untuk mencari kandidat dan periksa detailnya. Judul mirip saja belum cukup untuk menggunakan suatu ID.
3. Jalankan [rekonsiliasi lokal](workflow.md#adopsi-record-fitur-yang-sudah-berjalan). Tinjau mapping yang belum pasti, status berbeda, dan handoff yang hilang. Verifikasi kembali JK melalui MCP saat akan mengerjakan task. Simpan status pekerjaan di manifest dan status tracking sebagai observasi JK. Buat task baru hanya dalam eksekusi yang diotorisasi setelah target dan hasil pencarian lengkap dikonfirmasi.

Snapshot lokal memakai `schema_version: 1`, `workspace_id`, `list_id`, `provenance` (`observed_at`, `source`, `freshness`), `pages` (`truncated` dan `tasks` dari tiap halaman), serta `details` dari task yang hendak dipetakan. Salin identitas dan status yang dibutuhkan untuk rekonsiliasi. `pages[].tasks` memakai hasil `search_tasks.results`. Untuk task lama tanpa marker, isi `pre_reviewed_mappings` dengan pasangan `TASK-xx → graph ID` setelah scope dan detailnya dikonfirmasi. Snapshot dan mapping lokal tetap terpisah dari definisi workflow.

## Jalankan pekerjaan dari agent

- **Siapkan backlog.** “Siapkan task JK untuk scope yang disepakati dari plan fitur ini di list [tautan].” Agent memvalidasi plan, mencari task yang sudah ada, dan membuat yang masih kurang melalui MCP. Timer dimulai saat pekerjaan benar-benar dikerjakan.
- **Mulai atau lanjut.** “Kerjakan TASK-02 fitur ini di list [tautan] dan sinkronkan progres ke JK.” Jika task belum ada dan targetnya sudah terverifikasi, agent membuatnya lalu melanjutkan siklus kerja.
- **Periksa status.** “Cek progres task [tautan].” Agent membaca task, komentar, dan bukti handoff. Permintaan ini memakai operasi baca.

Format `jk-work.local.json` memakai nilai yang sudah dikonfirmasi lewat MCP. Contoh berikut memakai placeholder.

```json
{
  "workspace_id": "<workspace-graph-id>",
  "list_id": "<list-graph-id>",
  "tasks": {
    "TASK-02": "<task-graph-id>"
  }
}
```

## Siklus yang dijalankan sesi utama

1. **Pilih scope.** Gunakan `workflow.json` untuk menentukan task, prasyarat, dan repo pemilik. Resolusi `workspace_id` dan `list_id` lewat `list_workspaces` / `list_lists` atau tautan yang dapat diverifikasi. Simpan keduanya dan peta `TASK-xx → task_id` di `jk-work.local.json` dalam folder fitur. Satu task gabungan memakai satu ID JK dan satu timer. Untuk list atau parent yang ambigu, minta target yang tepat sebelum menulis ke JK.
2. **Cocokkan atau buat task.** Verifikasi mapping dengan `get_task`. Jika belum ada mapping, cari dengan `search_tasks` pada list tujuan, lalu cocokkan marker `[<slug>/TASK-xx]`, scope, dan parent dari hasil detail. Jika ada task lama dengan scope yang sama, gunakan ID-nya setelah terverifikasi. Jika pencarian berhasil dan memang belum ada, gunakan `create_task` dengan `parent_id` list atau parent task yang terverifikasi serta judul yang menyertakan marker tersebut. Pakai `list_statuses` untuk memilih status awal. Gunakan owner, estimasi, dan tanggal bila sudah disepakati serta `list_users` untuk resolusi assignee. Simpan ID hasilnya setelah `get_task` mengonfirmasi target. Jika respons create tidak pasti, ulangi pembacaan berdasarkan marker dan parent sebelum mempertimbangkan retry. Parent mengerjakan provisioning secara serial untuk satu fitur.
3. **Mulai dan delegasikan.** Jika task siap dan belum selesai, parent periksa catatan sesi sebelumnya di `jk-work-sessions.local.md`. Setelah memastikan tidak ada sesi milik run ini yang tertinggal, catat ID task dan waktu upaya mulai, panggil `start_session`, simpan `session_id`, lalu gunakan `update_task` untuk status aktif dari list. Delegasikan pekerjaan siap sesuai output CLI, aturan repo, kepemilikan file, serta slot agent. Setiap executor menyerahkan bukti dan baris usage berisi role, model, reasoning effort, input, output, dan sumber telemetry. Tandai model atau effort yang diwariskan bila runtime hanya mengonfirmasi itu.
4. **Hentikan sesi.** Gunakan `stop_session` saat selesai, dijeda, dibatalkan, atau menunggu blocker, termasuk bila sinkronisasi status awal gagal. Jumlahkan usage yang bisa diatribusikan ke sesi task itu per model dan kirim lewat `ai_usage` dengan `model`, `input_tokens`, dan `output_tokens`. Sertakan field cache bila tersedia. Jika hanya sebagian punya angka, kirim entri dengan pasangan input/output yang valid dan tandai subtotal di komentar. Hilangkan `ai_usage` bila tidak ada angka valid. `[]` menghapus usage dan setiap array yang dikirim mengganti usage sesi. Jika stop tidak terkonfirmasi, pertahankan catatan lokal dan selesaikan pemulihan sesi itu sebelum memulai timer lain untuk task yang sama. Jika start tidak pasti dan tidak ada ID, periksa riwayat yang dapat diakses atau tampilan timer JK sebelum mencoba start lagi.
5. **Tutup sesuai bukti.** Catat hasil pemeriksaan di manifest, cocokkan acceptance criteria dengan scope, dan jalankan gate CLI. Perbarui state lokal sesuai hasil pekerjaan. Baca status JK terbaru dengan `get_task`. Jika scope selesai dan gate lulus, gunakan `update_task` untuk status selesai yang dikonfigurasi. Jika prasyarat belum tersedia, gunakan status blocker jika ada. Jika implementasi masih berjalan, pertahankan status aktif. Hormati perubahan pengguna dan task yang sudah selesai. Baca balik status setelah update. Jika akses server atau status gagal, simpan status sinkronisasi JK sebagai tertunda dalam record fitur sehingga sesi berikut dapat mencoba ulang tanpa membuat task ganda.
6. **Laporkan progres.** Gunakan `create_task_comment` sekali per iterasi setelah status dibaca balik, kecuali developer memilih tanpa komentar. Gunakan `session_id` atau ID iterasi lokal untuk mencari komentar yang sama dengan `list_task_comments` sebelum mengulang publikasi dengan hasil tidak pasti. Simpan bukti dan status tersinkron di record fitur. Jika MCP tidak bisa digunakan, simpan hasil secara lokal dan laporkan operasi yang tertunda.

### Format komentar progres

```text
Iterasi UTC / session: <mulai, selesai, session_id atau ID iterasi tanpa timer>
Status JK: <sebelum → akhir terkonfirmasi, atau alasan belum terkonfirmasi>
Hasil dan bukti: <perubahan, hasil gate, lokasi bukti>
Sisa atau blocker: <pekerjaan tersisa dan syarat lanjut>
Model dan effort: <role/agent, model, effort, sumber, inherited bila berlaku>
Token sesi: <input/output per model dan total terukur, sumber, cakupan>
Token task saat selesai: <input/output kumulatif, ID sesi yang dihitung dan gap>
```

Jumlahkan input dan output secara terpisah dari telemetry aktual parent dan agent. Hitung pemanggilan atau delta yang sama satu kali dan gunakan angka yang dapat diatribusikan ke task. Saat task selesai, ambil total per sesi sebelumnya dari komentar/record yang memuat `session_id`, tambahkan sesi terakhir, lalu hitung setiap ID sekali. Tandai **parsial** jika ada agent atau sesi yang tidak tercakup, dan **tidak tersedia** jika tidak ada angka. JK menyimpan angka yang dikirim. Ketersediaan angka bergantung pada telemetry runtime. Jangan memperkirakan token dari durasi, panjang output, atau nama model.
