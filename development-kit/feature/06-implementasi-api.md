# Eksekusi implementasi API

**Task dan slice:** …<br>
**Kontrak disepakati:** …<br>
**Handoff kontrak:** [04-api-contract.md](04-api-contract.md#handoff-ke-implementasi-api)<br>
**Plan implementasi:** [05-spesifikasi-plan.md](05-spesifikasi-plan.md)<br>
**Repo service dan branch/PR:** …<br>
**Prasyarat DB/seed dan statusnya:** …

Gunakan `$groapp-api-implementation` dengan `api-implementation-lead`. Tentukan task yang dikerjakan dan versi kontrak yang sudah disepakati. Untuk task yang terhalang, sebutkan blocker dan lanjutkan task independen yang sudah masuk scope.

Selama implementasi BE, FE bisa menyiapkan client dan mapping berdasarkan kontrak yang sama. Gunakan [plan implementasi](05-spesifikasi-plan.md#plan-implementasi) untuk mencatat task yang berjalan paralel.

- [ ] Cocokkan versi kontrak, ID API, dan task yang sudah diselaraskan. Pakai kasus verifikasi serta prasyarat dari handoff.
- [ ] Cek branch dan dependency schema sebelum membuat perubahan.
- [ ] Temukan route, middleware, DTO, service, dan repository terdekat lewat CBM dan baca kodenya.
- [ ] Implementasikan per slice. Pakai pola auth, error, transaksi, dan response yang sudah dipakai service.
- [ ] Cocokkan method/path, nama field, status HTTP, dan error code dengan kontrak.
- [ ] Jalankan verifikasi yang disepakati untuk task ini. Jika environment tersedia, replay request berdasarkan handoff kontrak, termasuk kasus auth/scope, validasi, data lama, atau retry yang relevan.
- [ ] Jika implementasi memerlukan perubahan kontrak, catat dampaknya pada caller. Perbarui plan dan kontrak setelah keputusan disepakati.

| Task / API | Environment | Command atau request | Ekspektasi | Hasil / bukti |
|---|---|---|---|---|
| … | … | … | … | Lulus / gagal / belum dijalankan … |

Untuk debugging, mulai dari request dan status HTTP, lanjut ke log handler, service, DB, atau worker. Rekam `requestId`, `traceId`, atau `jobId` bila tersedia. Hapus token dan kredensial dari bukti.

## Handoff ke integrasi UI

**Sumber kontrak untuk FE:** tautkan proyek/branch Apidog dan revisi yang sesuai dengan kontrak fase 4, jika endpoint memakai alur `npm run api:sync`.

| Task / API / slice | Versi kontrak dan branch/PR | Environment dan method/path FE | Auth/scope dan data uji | Bukti request/response | Status / blocker |
|---|---|---|---|---|---|
| TASK-02 / API-01 / UI-01 | … | … | … | Sukses / error yang relevan … | Kode siap / API terverifikasi / Terhalang … |

`Kode siap` mencatat implementasi dan bukti build atau check yang tersedia. Pakai `API terverifikasi` setelah endpoint berhasil dicek pada environment yang akan dipakai FE. Perbarui handoff per endpoint agar [verifikasi UI](07-integrasi-ui.md#hubungkan-dan-verifikasi-ui) bisa dimulai untuk aksi yang semua endpoint terkaitnya sudah siap. Untuk job asinkron, sertakan ID job, cara cek status, dan state akhir yang sudah diperiksa.
