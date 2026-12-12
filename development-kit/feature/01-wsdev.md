# WSDEV

| Item | Isi |
|---|---|
| Fitur, issue, dan PIC DEV | … |
| PO dan peserta | … |
| PRD awal dan waktu dibagikan | … |
| Mode dan status PRD | Persiapan / Sesi / Penutupan · Menunggu kesepakatan / Disepakati |
| Versi PRD final dan bukti kesepakatan PO + DEV | … |
| Target rilis atau milestone | … |
| Root repo FE, BE, dan DDL yang relevan | … |

## Pembagian analisis dengan agent Codex

Gunakan skill groapp-wsdev dan role wsdev-lead dari root workspace. Sertakan PRD dan mode: persiapan, sesi, atau penutupan.

Gunakan role yang tersedia pada workspace dan repo pemilik. Berikan versi PRD, requirement yang ditinjau, root repo FE/BE relevan, serta bukti file/baris untuk temuan yang memengaruhi estimasi.

| Repo / layer | Role atau review | Keluaran untuk satu jam persiapan |
|---|---|---|
| FE | Analis kebutuhan atau reviewer UI yang tersedia | Scope FE, acceptance criteria, dan pertanyaan untuk keputusan |
| FE | Analis dampak implementasi | Layar, komponen, client, dan dependensi yang terdampak |
| BE | Analis API atau spesialis repo | Reuse endpoint, perubahan backend, izin, dan risiko |
| DDL | Analis database bila ada dampak data | Schema pemilik, gap data, dan potensi migrasi/backfill |

wsdev-lead menggabungkan temuan FE, BE, dan DDL ke tabel estimasi di bawah.
## DEV membaca PRD dan membuat estimasi selama 1 jam

- **10 menit.** Catat tujuan, aktor, scope, dan kriteria penerimaan.
- **20 menit.** Petakan aksi user, data, repo, izin, integrasi, dan pola kode yang bisa dipakai.
- **20 menit.** Buat estimasi awal per slice. Pisahkan durasi kerja dari waktu tunggu, dependensi eksternal, dan keputusan tertunda.
- **10 menit.** Urutkan pertanyaan untuk PO berdasarkan dampaknya terhadap scope atau estimasi.

| Slice / REQ | Repo / dependensi | FE | BE | DDL | Integrasi | Waktu tunggu | Asumsi dan keyakinan | Estimasi setelah WSDEV |
|---|---|---|---|---|---|---|---|---|
| … | … | … | … | … | … | … | … | … |

Untuk estimasi kalender, tandai pekerjaan FE, BE, dan DDL yang bisa tumpang tindih sesuai kapasitas DEV. Perkirakan durasi dari rangkaian dependensi yang menentukan kapan integrasi bisa selesai. Simpan effort aktif per layer dan waktu tunggu sebagai angka terpisah.

## Sesi satu meja selama 3–4 jam

| Durasi usulan | Fokus |
|---|---|
| 20 menit | Samakan tujuan, aktor, scope, dan prioritas rilis. |
| 60 menit | Bahas alur utama, state UI, aturan bisnis, dan kondisi gagal. |
| 45 menit | Bahas permission, data, dan dependensi antarservice. |
| 45 menit | Tinjau estimasi DEV, urutan slice, dan risiko. |
| 10 menit | Bacakan keputusan, PIC, batas waktu feedback, dan langkah kesepakatan PRD. |
| Hingga 60 menit tambahan | Dalami isu yang memengaruhi scope, timeline, atau dependensi. |

## Keputusan dan feedback

| ID / requirement | Pertanyaan atau feedback | Bukti dan dampak | Keputusan atau tindak lanjut | PIC | Tenggat / status |
|---|---|---|---|---|---|
| BQ-01 / REQ-01 | … | … | … | PO/DEV | … |

PO mengelola feedback setelah sesi. Catat perubahan di PRD beserta alasan dan dampaknya terhadap estimasi. Tandai isu yang menghalangi slice tertentu dan sebutkan slice yang sudah bisa dilanjutkan.

## Handoff ke slicing UI

| Requirement | Referensi PRD | Perilaku yang disepakati | Kriteria penerimaan |
|---|---|---|---|
| REQ-01 | … | … | Jika … ketika … maka … |

- [ ] PO dan DEV mencatat tautan atau versi PRD yang disepakati.
- [ ] DEV memvalidasi estimasi akhir. Scope rilis, dependensi, dan pemilik isu terbuka tercatat.
- [ ] Requirement yang siap dislice dan blocker yang masih menahan slice tertentu sudah dicatat untuk `02-slicing-ui.md`.
