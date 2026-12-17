# Serah Terima Laporan Pilot NMS Kopegtel

## Tujuan sesi berikutnya

Melanjutkan penutupan bukti pilot yang masih terbuka: penilaian Tim IT per alarm, konfirmasi episode insiden, dan pengamatan live jendela re-notifikasi. Laporan dampak final ada di [`docs/LAPORAN-DAMPAK.md`](../docs/LAPORAN-DAMPAK.md) dan memakai snapshot 15 Desember 2026 pukul 11.26 WIB sebagai sumber angka.

## Status per 17 Desember 2026 pukul 09.59 WIB

- Laporan dampak berstatus final untuk cutoff snapshot. Bukti setelah cutoff dicatat terpisah, terutama di bagian 4.3, 4.4, 4.5, 6.3, dan 7.1.
- Verifikasi terakhir database live read-only: `action_log` terakhir #180 (16 Desember 2026 pukul 15.38.37 WIB), 0 baris `skipped`, 0 problem setelah #555, 13 alarm terkirim dan 3 kegagalan pada 15-16 Desember 2026.
- Template `Pilot - alert high` (ID 2) tetap sama sampai verifikasi 17 Desember 2026; tidak ada format pendek terpisah untuk #544.
- Snapshot dan arsip tidak berubah: 6 berkas teks di `laporan/snapshot-pilot-20261215/` cocok dengan `SHA256SUMS`, zip `F:\Laporan\serah-terima-20261215\snapshot-pilot-20261215.zip` SHA-256 `8572a80dcc19265cdbc0b594e380f6758f49d3b10b4a9bc86b7b51858aea3e11`, dan `alarm.csv` tetap 142 baris dengan kolom `berguna` kosong.
- Paket konfirmasi `laporan/konfirmasi-tim-it-20261216.md` masih kosong dan berstatus menunggu reviewer. Human gate berstatus `awaiting-review`, 0 dari 5 ronde terkumpul, dan sidecar jawaban belum ada. Halaman review: `C:\Users\sandi\AppData\Local\Temp\opencode\konfirmasi-tim-it-20261216.html`.
- Otomasi `aut_27e131b500016R40pF8rHxt9Df` aktif, berjalan setiap 30 menit sampai 23 Desember 2026 pukul 17.00 WIB; run terakhir 17 Desember 2026 pukul 09.58.30 WIB, berikutnya 10.28.30 WIB. Log: `C:\Users\sandi\AppData\Local\Temp\opencode\renotify-observation.jsonl`.
- Lima berkas `laporan/` dengan perubahan line ending/stat lama tidak di-stage dan tidak termasuk commit laporan: `angka-pilot-dan-catatan.md`, `contoh-template-dan-rule.md`, `pratinjau/buat-pratinjau.py`, `pratinjau/laporan-kp.html`, `shipgate-20261215.md`.

## Keputusan terbuka

1. Reviewer Tim IT perlu mengisi identitas (nama, jabatan, instansi/unit, tanggal, tanda tangan), kolom `Berguna?` dan `Tindakan/catatan` untuk 12 alarm, serta jawaban episode 7 Desember dan 74 episode tiga perangkat di paket konfirmasi.
2. Penilaian Tim IT saat ini baru berupa pernyataan umum bahwa alarm berguna; rincian per problem dan konfirmasi episode belum tersedia.
3. Efektivitas live jendela re-notifikasi rc.2 belum teramati karena belum ada pasangan alarm dalam 15 menit setelah aktivasi. Replay 37 dari 150 kiriman (24,7%) merupakan penghitungan ulang data historis, bukan pengamatan live.
4. Foto kegiatan dan data administratif lampiran belum tersedia.

## Langkah berikutnya

1. Minta Tim IT mengisi `laporan/konfirmasi-tim-it-20261216.md`, lalu jalankan `human_gate.py status`, `collect`, dan `close` pada berkas tersebut memakai skill human-gate. Gate tidak boleh ditutup tanpa reviewer bernama dan minimal satu ronde terkumpul.
2. Jika jawaban sudah masuk, perbarui bagian 4.4, Tabel 6, 6.3, 7.2, dan 7.3 di `docs/LAPORAN-DAMPAK.md` hanya untuk jawaban yang benar-benar diberikan. Kolom `berguna` pada `alarm.csv` arsip tetap kosong agar checksum snapshot tidak berubah.
3. Periksa log `renotify-observation.jsonl` dan database live secara read-only. Jika baris `skipped` pertama muncul, catat waktu, problem, perangkat, jenis, dan pasangan kiriman sebelumnya di bagian 4.5, lalu perbarui status pengamatan.
4. Sebelum klaim apa pun, jalankan verifikasi segar: baca database read-only, cocokkan checksum snapshot dan hash zip, serta hitung ulang jumlah baris CSV. Jangan menjalankan test suite, load test, poller, migrasi, atau menulis database untuk keperluan laporan.
5. Commit hanya berkas laporan yang relevan dengan `secret_gate.py` dan `message_linter.py --staged`; jangan stage lima berkas noise dan jangan push tanpa instruksi.

## Skill yang dipakai sesi berikutnya

- `verification-before-completion` sebagai gate utama sebelum klaim selesai atau commit.
- `academic-writing` dan `humanizer-indonesia` untuk prosa laporan berbahasa Indonesia.
- `human-gate` untuk paket konfirmasi Tim IT.
- `commit-craft` untuk staging dan pesan commit.

## Artefak

| Artefak | Fungsi |
|---|---|
| `docs/LAPORAN-DAMPAK.md` | Laporan dampak final, termasuk metode, hasil, batasan, kesimpulan, dan lampiran |
| `laporan/STATUS-PENGERJAAN.md` | Catatan kesinambungan antar sesi |
| `laporan/konfirmasi-tim-it-20261216.md` | Paket konfirmasi per alarm dan episode untuk Tim IT |
| `laporan/lampiran/episode-5menit-20261215.csv` | 143 episode dari 390 problem `device_down` dan `high_latency` (41 satu perangkat, 28 dua perangkat, 74 tiga perangkat) |
| `laporan/lampiran/replay-renotifikasi-20261216.csv` | 150 kiriman produksi aturan #2 dengan penanda `would_suppress`; 37 `ya`, 113 `tidak` |
| `laporan/snapshot-pilot-20261215/` | Enam berkas teks snapshot dan `SHA256SUMS`; database sumber hanya ada di dalam zip arsip |
| `F:\Laporan\serah-terima-20261215\snapshot-pilot-20261215.zip` | Arsip snapshot dan database; SHA-256 `8572a80dcc19265cdbc0b594e380f6758f49d3b10b4a9bc86b7b51858aea3e11` |
| `C:\Users\sandi\AppData\Local\Temp\opencode\observe_renotify.py` | Skrip pemantauan read-only; log di `renotify-observation.jsonl` |
| `C:\Users\sandi\AppData\Local\Temp\opencode\konfirmasi-tim-it-20261216.html` | Halaman review human gate untuk paket konfirmasi |

Rujukan utama tetap `docs/LAPORAN-DAMPAK.md` dan `laporan/STATUS-PENGERJAAN.md`; README ini hanya merangkum status dan urutan kerja.
