# Memperbarui dan memakai Development Kit

Repo ini menyimpan template, skills, dan role yang dapat digunakan ulang. Record fitur dan data workspace tetap berada di repo proyek yang aksesnya sesuai.

## Mengirim pembaruan

1. Buat branch dari main.
2. Edit panduan, template, skill, atau role yang diperlukan.
3. Periksa git status dan git diff. Pastikan perubahan tidak mencakup record fitur nyata, kredensial, file lokal, atau data pelanggan.
4. Buka pull request dan jelaskan perubahan, fase terdampak, serta pemeriksaan tautan dan contoh perintah.
5. Setelah review, merge ke branch utama.

## Mengambil pembaruan

Workspace proyek dapat mengambil revisi yang telah ditinjau dengan git pull atau menyalin hanya file kit yang dibutuhkan dari commit yang ditentukan. Periksa perubahan lokal sebelum memperbarui file agar keputusan proyek tidak tertimpa.

Jika mengambil alur JK Work MCP, salin juga [collector token](tools/jk_usage.py) dan pertahankan pengecualian untuk checkpoint serta catatan usage lokal. Gunakan [panduan JK Work](README.md#telemetri-token-per-sesi-jk) untuk menyesuaikan alur di workspace tujuan.

Jika kit dipasang di workspace lain, gabungkan instruksi `AGENTS.md` dengan aturan workspace yang sudah ada. Sesuaikan konfigurasi dari [panduan runner](runners.md) dengan client yang dipakai. Ikuti dokumentasi repo pemilik untuk pemeriksaan source, migration, generator, dan deployment.
