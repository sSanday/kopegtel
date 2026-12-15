# Changelog

Semua perubahan penting pada NMS Kopegtel Malang. Format mengikuti
[Keep a Changelog](https://keepachangelog.com/) dan pesan commit
[Conventional Commits](https://www.conventionalcommits.org/).

## [Unreleased]

## [v1.0.0-rc.2] - 2026-12-15

### Added

- alarm: jendela re-notifikasi per perangkat+jenis (`notification_renotify_minutes`,
  default 15 menit, `0` = nonaktif) agar gangguan flapping tidak mengirim alarm berulang.

### Notes

- Aturan berbasis kebijakan eskalasi tidak terpengaruh; pengulangannya tetap diatur
  `repeat_minutes` kebijakan.
- Problem yang sama yang dikirim ulang setelah `cooldown_seconds` aturan ingest tetap
  dikirim; problem yang sedang diproses tidak dihitung sebagai bukti jendela. Hal ini
  juga berlaku saat problem yang sebelumnya ditahan parent dilepas kembali.
- Keterbatasan: kunci jendela adalah perangkat+jenis, sehingga dua link atau port
  fiber berbeda pada perangkat yang sama berbagi satu jendela.
- Alarm yang tertahan tetap tercatat di `action_log` dengan status `skipped`, dan
  laporan pilot hanya menghitung latensi dari pengiriman berstatus `sent`.

## [v1.0.0-rc.1] - 2026-12-15

Release candidate pertama untuk pilot NMS Kopegtel Malang. Tag ini
membekukan fitur: setelah 15 Desember 2026 hanya perbaikan bug dan
dokumentasi. Belum ada tag rilis sebelumnya; nomor versi mengikuti
`APP_VERSION` di `backend/core/env.py`.

### Added

- loadtest: tambahkan skenario 30 perangkat
- pilot: tambahkan latensi alarm pada laporan
- ui: seragamkan navigasi, state, dan aksesibilitas halaman
- fiber: proyeksi degradasi di detail link
- topology: kanvas operasional dan editor uplink
- topology: endpoint uplink dan nama induk
- tools: autostart NMS tanpa admin lewat folder Startup
- tools: script Tailscale subnet router untuk akses remote SNMP
- pilot: laporan Markdown/CSV + template laporan dampak
- pilot: prediksi fiber dan rekap alarm
- pilot: insiden dengan MTTD dan MTTR
- pilot: cakupan dan jendela observasi jam kerja
- pilot: kerangka pilot_report + koneksi read-only
- fiber: prediksi waktu-ke-ambang Rx + diagnostik konektivitas pilot

### Changed

- db: perluas indeks cek untuk ketersediaan 24 jam

### Fixed

- mikrotik: hentikan sesi setelah kegagalan fatal
- optical: pilih port monitor lewat .id di RouterOS
- ui: rapikan struktur dan ritme menu sidebar
- ui: naikkan floor teks fungsional ke 11px
- fiber: fallback cache lama dan tes API prediksi top-5
- tools: perkuat autostart NMS sebelum merge
- tools: harden Tailscale setup for PowerShell 5.1 and re-login
- tools: make Tailscale setup idempotent and keep auth key off argv
- tools: gunakan --auth-key, tailscale set, dan accept-routes=false
- devices: uji IP duplikat diarahkan ke Edit + hint community
- alerts: snapshot storm entries untuk hindari race antar-worker
- pilot: cakupan menit unik, eksklusi akhir pekan, dan hari tanpa data
- pilot: MTTD, cakupan jam kerja, dan alarm uji yang defensible
- fiber: rollup optik per jam + maintenance startup untuk server jam kerja
