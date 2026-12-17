# Paket Konfirmasi Tim IT: Alarm dan Episode Pilot NMS Kopegtel

**Tujuan:** meminta penilaian per alarm dan konfirmasi episode insiden yang belum dapat disimpulkan dari database.

**Sumber data:**
- Snapshot pilot 15 Desember 2026 pukul 11.26 WIB: `laporan/snapshot-pilot-20261215/`.
- Database live read-only sampai 17 Desember 2026 pukul 09.21 WIB: `backend/nms.db`.
- Analisis episode: `laporan/lampiran/episode-5menit-20261215.csv`.
- Replay jendela re-notifikasi: `laporan/lampiran/replay-renotifikasi-20261216.csv`.

**Status:** menunggu reviewer. Laporan hanya akan mencatat jawaban yang benar-benar diberikan. Bagian yang tidak diketahui dapat dikosongkan atau diisi "tidak tahu".

## Petunjuk pengisian

1. Isi kolom **Berguna?** dengan `Ya` atau `Tidak` untuk alarm yang benar-benar diterima.
2. Isi kolom **Tindakan/catatan** dengan tindakan yang dilakukan setelah alarm diterima.
3. Untuk alarm yang gagal terkirim, jawab apakah problem tersebut diketahui dari jalur lain.
4. Pada Bagian B dan C, pilih satu opsi yang paling sesuai dan tuliskan penjelasan singkat.
5. Isi identitas reviewer pada Bagian D. Nama orang diperlukan; nama tim saja tidak cukup.

## A. Penilaian alarm contoh

Alarm berikut dipilih karena mewakili alarm terkirim, alarm gagal, dan alarm berulang pada 15 sampai 16 Desember 2026. Semua waktu dalam WIB.

| No | Waktu kirim | Problem | Perangkat | Jenis | Severity | Status | Berguna? (Ya/Tidak) | Tindakan/catatan |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-15 14.26.30 | #544 | Kopegtel Web | high_latency | average | sent |  |  |
| 2 | 2026-12-15 14.26.30 | #545 | ONT Utama | high_latency | average | sent |  |  |
| 3 | 2026-12-15 14.26.37 | #546 | Mikrotik Utama | high_latency | average | sent |  |  |
| 4 | 2026-12-15 14.32.30 | #547 | ONT Utama | high_latency | average | sent |  |  |
| 5 | 2026-12-15 14.32.30 | #548 | Kopegtel Web | device_down | high | sent |  |  |
| 6 | 2026-12-15 14.32.35 | #549 | Mikrotik Utama | high_latency | average | sent |  |  |
| 7 | 2026-12-16 09.54.49 | #550 | Kopegtel Web | device_down | high | failed | tidak terkirim |  |
| 8 | 2026-12-16 09.54.49 | #551 | ONT Utama | device_down | high | failed | tidak terkirim |  |
| 9 | 2026-12-16 09.54.57 | #552 | Mikrotik Utama | device_down | high | failed | tidak terkirim |  |
| 10 | 2026-12-16 13.09.42 | #553 | Kopegtel Web | device_down | high | sent |  |  |
| 11 | 2026-12-16 13.58.53 | #554 | Kopegtel Web | device_down | high | sent |  |  |
| 12 | 2026-12-16 15.38.37 | #555 | Kopegtel Web | device_down | high | sent |  |  |

Catatan untuk nomor 1: baris "Masalah: Kopegtel Web: latensi 489 ms" yang terlihat pada 14.26.27 adalah baris ketiga template `Pilot - alert high` (ID 2). Template itu berbunyi `[NMS Kopegtel] {severity}`, `Perangkat: {perangkat} ({ip})`, `Masalah: {pesan}`, dan `Waktu kirim: {waktu}`. Problem #544 memiliki pesan yang sama dan alarmnya terkirim pukul 14.26.30. Tidak ada format pendek terpisah.

## B. Konfirmasi episode 7 Desember 2026

Tiga problem berikut tercatat berurutan dan selesai hampir bersamaan.

| Problem | Perangkat | Mulai | Selesai | Durasi | Diakui oleh | Waktu ack |
|---|---|---|---|---|---|---|
| #338 | Kopegtel Web | 10.32.31 | 11.06.29 | 34,0 menit | admin | 11.04.17 |
| #339 | ONT Utama | 10.32.31 | 11.06.29 | 34,0 menit | admin | 11.04.14 |
| #340 | Mikrotik Utama | 10.32.58 | 11.06.38 | 33,7 menit | admin | 11.04.13 |

Bukti pendukung dari `device_checks` dan `events`:
- Ketiga perangkat tercatat online pada pukul 10.31.29 sampai 10.31.32, lalu offline pada pukul 10.32.30 sampai 10.32.58. Selisih ketiganya 28 detik.
- Ketiga perangkat tetap offline selama 34 pemeriksaan berturut-turut.
- Ketiganya kembali online pada pukul 11.06.29 sampai 11.06.38. Selisih pemulihan 9 detik.
- Admin mengakui ketiga problem pada pukul 11.04.13 sampai 11.04.17, sebelum perangkat kembali online.

Pertanyaan:
1. Apakah episode ini merupakan insiden nyata?
   - [ ] Ya
   - [ ] Bukan insiden, misalnya NMS kehilangan koneksi ke jaringan
   - [ ] Tidak tahu
2. Jika insiden nyata, apa penyebab yang diketahui? `[PERLU DIISI]`
3. Tindakan apa yang dilakukan? `[PERLU DIISI]`

## C. Konfirmasi 74 episode tiga perangkat

Analisis mengelompokkan 390 problem `device_down` dan `high_latency` menjadi 143 episode. Aturannya: problem diurutkan menurut waktu mulai, lalu problem yang berjarak 5 menit atau kurang dari problem sebelumnya digabung. Hasilnya 41 episode satu perangkat, 28 episode dua perangkat, dan 74 episode tiga perangkat. Daftar lengkap ada di `laporan/lampiran/episode-5menit-20261215.csv`; episode 7 Desember adalah episode nomor 67.

Pertanyaan:
1. Pola 74 episode tiga perangkat lebih menunjukkan apa?
   - [ ] Ketiga perangkat benar-benar mati bersamaan
   - [ ] Laptop NMS kehilangan koneksi ke jaringan
   - [ ] Campuran; jelaskan pada kolom catatan
   - [ ] Tidak tahu
2. Episode mana yang benar-benar insiden nyata? Tulis nomor episode atau rentang waktu. `[PERLU DIISI]`
3. Apakah ada episode di luar daftar yang dianggap insiden nyata? `[PERLU DIISI]`

Catatan: analisis ini hanya alat bantu. Jumlah problem yang dilaporkan tetap 393, dan pola tiga perangkat belum menjadi kesimpulan final.

## D. Identitas reviewer

| Item | Isi |
|---|---|
| Nama | `[PERLU DIISI]` |
| Jabatan | `[PERLU DIISI]` |
| Instansi/unit | `[PERLU DIISI]` |
| Tanggal pengisian | `[PERLU DIISI]` |
| Tanda tangan atau persetujuan | `[PERLU DIISI]` |

Pernyataan reviewer: "Saya mengisi penilaian ini berdasarkan pengetahuan dan catatan yang saya miliki. Bagian yang tidak saya ketahui saya biarkan kosong atau saya tandai tidak tahu."

## E. Batas paket ini

- Paket ini tidak mengubah snapshot, `alarm.csv`, atau database.
- Kolom `berguna` pada `alarm.csv` arsip tetap kosong agar checksum snapshot tidak berubah.
- Pernyataan umum Tim IT pada 16 Desember 2026 bahwa alarm berguna sudah dicatat di `docs/LAPORAN-DAMPAK.md` bagian 4.4. Paket ini meminta rincian per problem dan konfirmasi episode.
- Jawaban yang belum diterima akan ditulis sebagai **Belum terverifikasi** atau **Data belum tersedia**, bukan diisi dengan asumsi.
