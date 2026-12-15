# Angka Pilot dan Catatan untuk Tim IT #1

- **Potret sementara:** 9 Desember 2026, pukul 09.55 WIB
- **Periode report:** 26 November sampai 9 Desember 2026 (Asia/Jakarta); data dipotong pada pukul 09.55 WIB
- **Sumber:** `backend/nms.db`, dibaca read-only oleh `tools/pilot_report.py`
- **Laporan lengkap:** `laporan/pilot-report-20261209-0955.md`
- **Lampiran CSV:** `cakupan-perangkat.csv`, `insiden.csv`, `prediksi.csv`, `alarm.csv`

Pilot mencatat 10.657 pemeriksaan dari 3 perangkat dan membuat 248 problem pada potret 09.55 WIB. Saat potret, alarm produksi belum pernah dikirim karena rule dan template belum ada. Setelah potret, pada 11.10 WIB, alarm produksi pertama terkirim ke Telegram `kopegtell` (rincian di bagian 10). Kriteria `minimal 1 alarm berguna` masih menunggu penilaian Tim IT #1.

Poller tetap menulis setelah pukul 09.55, jadi dashboard live akan menunjukkan angka yang lebih besar. Semua angka di dokumen ini mengacu pada potret 09.55 WIB.

## 1. Angka utama

| Bagian | Angka | Catatan |
| --- | --- | --- |
| Perangkat terdaftar dan terpantau | 3 | Mikrotik Utama, ONT Utama, Kopegtel Web |
| Pemeriksaan | 10.657 | maintenance 0 |
| Status pemeriksaan | online 8.887; degraded 42; offline 1.728 | online 83,4% |
| Hari dengan data | 11 | 8 hari kerja memiliki data di jam kerja; 2 hari kerja tidak |
| Cakupan jam kerja | 40,12 jam dari 82,9 jam | 48,4% |
| Insiden | 248 | 208 high, 40 average; 0 terbuka; 248 selesai |
| MTTD median | 0,0 detik | 227 sampel; maksimum 62 detik |
| Latensi alarm median | n/a | potret 09.55; 0 sampel karena belum ada alarm produksi saat itu |
| MTTR median | 1,0 menit | rata-rata 58,4 menit |
| Alarm produksi | 0 | potret 09.55; alarm pertama 11.10 WIB di luar potret, lihat bagian 10 |
| Uji kanal | 0 | di luar periode: 21 uji kirim, terakhir 18 November |
| Prediksi fiber | 0 | belum ada link fiber terdaftar |

## 2. Yang sudah terbukti

- NMS mencatat 10.657 pemeriksaan dan membuat 248 problem. Semua problem tertutup; tidak ada problem terbuka.
- Dashboard dan riwayat masalah dipakai. Tiga problem pada 7 Desember di-ack (diakui) oleh `admin` pada pukul 11.04 WIB.
- Laporan dapat direproduksi. `tests/test_pilot_report.py` lulus 29 tes. Angka utama cocok saat dicek ulang langsung ke database pada potret yang sama.
- Tidak ada data sintetis. Semua baris berasal dari `backend/nms.db`.

## 3. Yang belum terbukti

- Alarm produksi belum ada pada potret 09.55. Setelah potret, alarm pertama terkirim 9 Desember pukul 11.10.07 WIB (bagian 10). Penilaian `berguna` dari Tim IT belum ada.
- Audit 9 November, sebelum periode pilot, menunjukkan rule dan template sementara dibuat lalu dihapus dalam waktu kurang dari 30 detik. Sejak itu tidak ada rule atau template.
- Kanal Telegram `kopegtell` aktif. Uji kirim terakhir berhasil pada 18 November pukul 14.06 WIB, di luar periode pilot.
- Prediksi fiber belum dapat dinilai. `fiber_links` dan `fiber_prediction_log` kosong.
- Cakupan jam kerja 48,4%. Dua hari kerja tanpa data jam kerja: 27 November (data hanya 20.15-23.26) dan 3 Desember (tidak ada data).

## 4. Catatan membaca angka

- MTTD = jarak dari cek gagal pertama sampai problem tercatat. MTTR = jarak dari problem mulai sampai problem selesai. `n/a` berarti bukti belum tersedia, bukan nol.
- MTTD 0,0 detik mengukur jarak antara cek gagal pertama dan pencatatan problem. Poller menulis keduanya pada siklus yang sama, jadi angka ini bukan waktu deteksi jaringan.
- MTTR 1,0 menit median berarti sebagian besar problem tertutup dalam satu siklus. Rata-rata 58,4 menit tertarik oleh problem panjang yang bertepatan dengan masa NMS mati.
- Online 83,4% adalah persentase pemeriksaan, bukan SLA uptime perangkat.
- Cakupan 48,4% adalah menit unik yang memiliki minimal satu cek di jam kerja, bukan persentase waktu jaringan hidup.
- 207 dari 248 problem berdurasi di bawah 2 menit. Analisis tambahan atas 90 episode (problem yang mulai dalam 5 menit dianggap satu episode) menunjukkan 45 episode melibatkan ketiga perangkat sekaligus. Pola ini lebih konsisten dengan koneksi laptop NMS putus daripada tiga perangkat mati bersamaan.

## 5. Kandidat kejadian untuk dinilai

Tidak ada alarm yang dikirim, jadi tabel ini berisi kejadian yang terdeteksi di dashboard, bukan alarm. Kolom `Berguna?` diisi Tim IT; kosong berarti belum divalidasi.

| Waktu (WIB) | Durasi | Perangkat | Problem | Ack | Berguna? | Catatan |
| --- | --- | --- | --- | --- | --- | --- |
| 26 Nov 13.21-13.32 | 11 menit | 3 | 6 | tidak | | Bertepatan dengan perpindahan jaringan NMS; kemungkinan artefak |
| 30 Nov 09.13-10.05 | 52 menit | 3 | 9 | tidak | | Ketiga perangkat turun bersamaan |
| 1 Des 14.18-14.35 | 17 menit | 3 | 9 | tidak | | Ketiga perangkat turun bersamaan |
| 2 Des 09.20-09.45 | 25 menit | 3 | 6 | tidak | | Ketiga perangkat turun bersamaan |
| 7 Des 10.32-11.06 | 34 menit | 3 | 3 | admin 11.04 | | Satu-satunya episode dengan ack manusia |

Problem panjang berikut bukan bukti durasi gangguan layanan. Nilainya mencakup masa NMS tidak menulis cek.

| Periode | Problem | MTTD | Catatan |
| --- | --- | --- | --- |
| 25 Nov 23.15 - 26 Nov 10.09 | 2 | n/a | NMS baru teramati 26 Nov 10.09 |
| 2 Des 11.10 - 4 Des 14.23 | 3 | 0-1 detik | Tidak ada cek 2 Des 15.59 - 4 Des 14.23; MTTR 51 jam termasuk masa NMS mati |
| 6 Des 02.57 - 7 Des 02.20 | 2 | n/a | Tidak ada cek 6 Des 04.36 - 7 Des 00.54; MTTR 23 jam termasuk masa NMS mati |

Pola yang sama terjadi pada 4 Des 16.32 - 5 Des 02.05: satu problem ONT, sekitar 9,5 jam, dengan NMS mati di antara kedua waktu tersebut.

## 6. Status kriteria pilot

| Kriteria | Target | Hasil | Status |
| --- | --- | --- | --- |
| Perangkat | minimal 10 | 3 | Belum |
| Hari kerja | minimal 10 | 10 hari kerja berjalan; 8 dengan data jam kerja | Belum sepenuhnya |
| Insiden nyata | minimal 1 | 248 problem; 1 episode di-ack admin | Kandidat, perlu konfirmasi |
| Alarm berguna | minimal 1 | 1 alarm produksi terkirim 9 Des 11.10 WIB; penilaian berguna belum ada | Menunggu penilaian Tim IT |
| Prediksi fiber | minimal 1 link dengan ETA | 0 link, 0 prediksi | Belum |

Status `Belum` berarti bukti untuk kriteria itu belum ada. Fitur lain, seperti pencatatan cek dan pembuatan problem, tetap berjalan.

## 7. Yang perlu diputuskan Tim IT #1

1. Perangkat: apakah 3 perangkat sudah mewakili pilot, atau perlu ditambah agar mencapai minimal 10?
2. Insiden: apakah episode 7 Des 10.32-11.06 dianggap insiden nyata dan deteksinya berguna? Ack admin menunjukkan ada respons manusia, tetapi belum tentu dipicu alarm.
3. Alarm: aturan sudah diaktifkan dan satu alarm produksi terkirim 9 Desember pukul 11.10 WIB. Apakah alarm itu berguna? Uji kirim tidak dihitung sebagai alarm produksi.
4. Fiber: apakah link fiber akan ditambahkan? Tanpa link, prediksi tidak dapat dinilai.

## 8. Umpan balik Tim IT #1

Bagian A menilai deteksi di dashboard, bukan alarm. Kejadian 26 November tidak dimasukkan ke tabel ini karena bertepatan dengan perpindahan jaringan NMS.

| No | Kejadian | Alarm terkirim? | Berguna? (Ya/Tidak) | Tindakan Tim IT | Catatan |
| --- | --- | --- | --- | --- | --- |
| 1 | 30 Nov 09.13-10.05 | Tidak | | | |
| 2 | 1 Des 14.18-14.35 | Tidak | | | |
| 3 | 2 Des 09.20-09.45 | Tidak | | | |
| 4 | 7 Des 10.32-11.06 | Tidak | | | |

Bagian B menilai alarm produksi. Satu alarm pertama sudah terkirim setelah potret 09.55; kolom `Berguna?` diisi Tim IT #1. Hanya bagian ini yang dapat memenuhi kriteria penerimaan.

| No | Alarm | Waktu kirim | Kanal | Berguna? (Ya/Tidak) | Tindakan Tim IT | Catatan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Mikrotik Utama tidak merespons ping (problem #399, severity high) | 9 Des 2026 11.10.07 WIB | Telegram `kopegtell` | | | Terkirim 3 detik setelah problem tercatat; problem selesai 11.10.59 WIB |

Kriteria penerimaan baru terpenuhi setelah ada minimal satu baris di Bagian B yang diisi `Ya` oleh Tim IT #1. Mohon isi kolom `Berguna?` dengan `Ya` atau `Tidak`; jika `Tidak`, tulis alasan singkat di kolom `Catatan`.

Diisi Tim IT #1:

- Nama:
- Tanggal:
- Alarm atau kejadian yang dinyatakan berguna:
- Catatan:

## 9. Verifikasi

Perintah report:

```powershell
.\.venv\Scripts\python.exe tools\pilot_report.py --since 2026-11-26 --until 2026-12-09 --out laporan
```

Hasil tes:

```text
29 passed, 1 warning in 56.24s
```

Warning tersebut adalah peringatan izin cache pytest, bukan kegagalan tes.

Cocokkan angka report dengan database pada cutoff 09.55 WIB:

| Angka | Report | Database | Hasil |
| --- | --- | --- | --- |
| Pemeriksaan | 10.657 | 10.657 | cocok |
| Online | 8.887 | 8.887 | cocok |
| Degraded | 42 | 42 | cocok |
| Offline | 1.728 | 1.728 | cocok |
| Insiden | 248 | 248 | cocok |
| High | 208 | 208 | cocok |
| Average | 40 | 40 | cocok |
| MTTR median | 1,0 menit | 1,0 menit | cocok |
| MTTR rata-rata | 58,4 menit | 58,4 menit | cocok |
| Cakupan | 40,12 jam | 2.407 menit unik (40,12 jam) | cocok |
| Alarm produksi | 0 | 0 | cocok |

MTTD median 0,0 detik berasal dari 227 sampel di `insiden.csv`; nilai maksimum 62 detik.

## 10. Pembaruan setelah potret: alarm produksi pertama

Terpisah dari potret 09.55, satu alarm produksi terkirim setelah aturan diaktifkan.

| Item | Nilai |
| --- | --- |
| Waktu kirim | 9 Desember 2026, 11.10.07 WIB |
| Problem | #399, Mikrotik Utama (192.168.30.1), `device_down`, severity high |
| Pesan problem | Mikrotik Utama: tidak merespons ping |
| Problem tercatat | 11.10.04 WIB |
| Problem selesai | 11.10.59 WIB |
| Rule | Pilot - alert high, keparahan minimum Peringatan (`warning`) |
| Template | Pilot - alert high |
| Kanal | Telegram `kopegtell` |
| Status log | `sent`, "Terkirim ke Telegram. (percobaan 1x)" |
| Baris `action_log` | id 23, `problem_id` 399 terisi, `rule_id` 2 |

Pesan yang dikirim:

```text
[NMS Kopegtel] HIGH
Perangkat: Mikrotik Utama (192.168.30.1)
Masalah: Mikrotik Utama: tidak merespons ping
Waktu kirim: 09-12-2026 11:10:07 WIB
```

Bukti ini menunjukkan pengiriman produksi bekerja. Ini belum menunjukkan alarm berguna; kolom `Berguna?` di Bagian B masih harus diisi Tim IT #1.

Catatan konfigurasi: `min_severity` aturan ini `warning`, lebih rendah dari contoh `high`. Artinya problem `average` seperti `high_latency` juga akan memicu pesan. Jika Tim IT ingin membatasi ke `high`, ubah keparahan minimum aturan ke `Tinggi`.

Periksa ulang dengan mencari baris `action_log` yang `problem_id`-nya terisi dan `status`-nya `sent`; baris uji kirim tidak memenuhi syarat karena `problem_id` kosong.
