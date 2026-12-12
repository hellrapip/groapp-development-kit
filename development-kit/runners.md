# Setup runner

Semua runner memakai [AGENTS.md](../AGENTS.md), skill Markdown dari `.agents/skills/`, [workflow CLI](workflow.md), dan [siklus JK Work MCP](jk-work.md) yang sama. Untuk workflow lokal, runner perlu membaca file dan menjalankan Python 3.11+. Untuk sinkronisasi JK, runner perlu memanggil tool MCP Streamable HTTP dengan header `X-MCP-Key`. Delegasi paralel mengikuti kemampuan runner. Jika hanya ada satu sesi, kerjakan task siap satu per satu.

Jalankan runner dari root workspace yang memuat kit dan repo pemilik. Jika runner tidak memuat `AGENTS.md` otomatis, minta agent membacanya saat sesi dimulai. Jika skill tidak terdaftar di UI runner, baca `SKILL.md` yang ditunjuk `context_allowlist`. Nama lead di kit menyatakan tanggung jawab fase.

## Hubungkan dan periksa akses JK

Sediakan `JK_WORK_MCP_KEY` dari pengelola rahasia ke proses yang membuat koneksi. Pada runner jarak jauh, proses itu bisa berada di server runner. Gunakan contoh sesuai client dan gabungkan entri server ke konfigurasi yang sudah ada. Contoh hanya menyimpan referensi environment.

Setelah koneksi aktif, minta agent menjalankan `list_workspaces`, `list_lists`, dan `list_statuses` untuk workspace serta list yang diizinkan. Nama tool pada UI bisa berawalan nama koneksi. Cocokkan operasi berdasarkan nama yang dilaporkan server. Langkah ini hanya membaca data. Jika muncul 401 atau 403, periksa ketersediaan key pada proses runner dan izin workspace. Setelah scope serta target jelas, jalankan siklus JK dari sesi utama.

### Codex CLI

Tambahkan ke `~/.codex/config.toml` bila koneksi belum terkelola. Setelah memulai sesi baru, cek `codex mcp list` atau `/mcp`. Config dan role proyek di `.codex/` tersedia sebagai adapter Codex. [Dokumentasi MCP Codex](https://developers.openai.com/codex/mcp)

```toml
[mcp_servers.jk-work]
url = "https://apijk.smartlink.id/rest/api/v1/workspace/mcp"

[mcp_servers.jk-work.env_http_headers]
X-MCP-Key = "JK_WORK_MCP_KEY"
```

### Claude Code

[`CLAUDE.md`](../CLAUDE.md) mengimpor `AGENTS.md`. Jika proyek sudah punya `CLAUDE.md`, tambahkan `@AGENTS.md` di file itu. Gunakan `/memory` untuk memeriksa instruksi yang dimuat. [Dokumentasi instruksi Claude Code](https://code.claude.com/docs/en/memory)

Daftarkan koneksi pada konfigurasi pengguna. Contoh shell ini memakai tanda kutip tunggal agar referensi environment tetap literal saat perintah ditulis ke konfigurasi. Periksa koneksi dengan `claude mcp list` atau `/mcp`. [Dokumentasi MCP Claude Code](https://code.claude.com/docs/en/mcp)

```sh
claude mcp add-json jk-work '{"type":"http","url":"https://apijk.smartlink.id/rest/api/v1/workspace/mcp","headers":{"X-MCP-Key":"${JK_WORK_MCP_KEY}"}}' --scope user
```

### Pi

Pi membaca instruksi workspace dari `AGENTS.md`. Untuk versi yang menyediakan `pi mcp`, tambahkan entri berikut ke `~/.pi/agent/mcp.json` atau `mcp.json` pada direktori konfigurasi Pi yang aktif. Periksa dengan `pi mcp list` dan `/mcp` dalam sesi. Jika memakai versi lama atau adapter yang mengambil alih `/mcp`, gunakan cara konfigurasi adapter tersebut dan periksa tool dari dalam sesi. Adapter harus mendukung Streamable HTTP dan custom header. [Dokumentasi konfigurasi Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md) · [Dokumentasi MCP Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md)

```json
{
  "mcpServers": {
    "jk-work": {
      "url": "https://apijk.smartlink.id/rest/api/v1/workspace/mcp",
      "headers": { "X-MCP-Key": "${JK_WORK_MCP_KEY}" }
    }
  }
}
```

### OpenChamber dan OpenCode

Buka workspace proyek di OpenChamber. Atur koneksi remote melalui Settings → MCP atau pada konfigurasi OpenCode yang dipakai sesi itu. Pastikan environment key tersedia pada proses OpenCode yang membuka koneksi. [Dokumentasi MCP OpenChamber](https://docs.openchamber.dev/mcp/) · [Instruksi OpenCode](https://opencode.ai/docs/instructions/)

Untuk `opencode.json` dengan format OpenCode V2, gabungkan entri berikut. Pada format V1, letakkan objek `jk-work` langsung di bawah `mcp`. Periksa lewat `opencode mcp list` pada runtime yang sama atau tampilan MCP OpenChamber, lalu jalankan probe baca. [Dokumentasi MCP OpenCode](https://opencode.ai/docs/mcp-servers/) · [Perbedaan format V1 dan V2](https://opencode.ai/docs/migrate-v1/#mcp-servers)

```json
{
  "mcp": {
    "servers": {
      "jk-work": {
        "type": "remote",
        "url": "https://apijk.smartlink.id/rest/api/v1/workspace/mcp",
        "oauth": false,
        "headers": { "X-MCP-Key": "{env:JK_WORK_MCP_KEY}" }
      }
    }
  }
}
```

### Runner lain

Muat instruksi dan file skill yang sama, jalankan CLI dari root workspace, dan daftarkan koneksi JK dengan URL serta header dari [kontrak koneksi JK](jk-work.md#hubungkan-jk-work). Untuk runner tanpa MCP, workflow lokal tetap dapat memilih task dan memeriksa gate. Catat tindakan JK yang tertunda agar dapat diteruskan saat koneksi MCP tersedia.
