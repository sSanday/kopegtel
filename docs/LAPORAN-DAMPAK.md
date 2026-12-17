# Laporan Dampak Pilot NMS Kopegtel

**Status:** final untuk cutoff snapshot 15 Desember 2026 pukul 11.26 WIB. Penilaian Tim IT dan bukti setelah cutoff dicatat terpisah dari angka snapshot.
**Verifikasi terakhir:** 17 Desember 2026 pukul 09.59 WIB (database live dibaca read-only; snapshot dan checksum tidak berubah).
**Periode:** 26 November sampai 15 Desember 2026 (Asia/Jakarta).
**Cutoff:** 15 Desember 2026 pukul 11.26 WIB (waktu potong data).
**Zona waktu:** Waktu Indonesia Barat (WIB).
**Sumber:** `backend/nms.db`, dibaca dalam mode baca saja oleh `tools/pilot_report.py`.
**Snapshot:** salinan database pada 15 Desember 2026 pukul 11.27.13 WIB, dibuat dari berkas cadangan `nms-20261215-042627.db` (SQLite backup API, `integrity_check: ok`); berkas pendukung tersimpan dalam arsip `F:\Laporan\serah-terima-20261215\snapshot-pilot-20261215.zip`.

> Seluruh angka snapshot berasal dari database pilot; data uji beban perangkat tiruan di `docs/SKALA.md` tidak dipakai. Nilai `n/a` berarti bukti belum tersedia, bukan nol.

## Ringkasan

| Butir | Angka | Catatan |
|---|---|---|
| Perangkat terdaftar dan terpantau | 3 | Mikrotik Utama, ONT Utama, Kopegtel Web |
| Pemeriksaan | 17.550 | maintenance 0 |
| Status pemeriksaan | online 15.380; degraded 66; offline 2.104 | online 87,6% dari pemeriksaan |
| Hari dengan data | 16 | 12 hari kerja berdata di jam kerja; 2 hari kerja tanpa data |
| Cakupan jam kerja | 64,10 jam dari 120,5 jam | 53,2% |
| Problem | 393 | 5 terbuka, 388 selesai pada cutoff |
| MTTD median | 0,0 detik | 365 sampel; maksimum 62 detik |
| Latensi alarm median | 2,0 detik | 137 pengiriman `sent` |
| MTTR median | 1,0 menit | rata-rata 41,3 menit |
| Alarm produksi | 141 | 137 terkirim, 4 gagal; 1 uji kanal terpisah |
| Penilaian Tim IT | Alarm produksi dinilai berguna | pernyataan umum 16 Desember 2026; belum dirinci per problem |
| Prediksi fiber | 0 | belum terverifikasi |

## 1. Konteks

NMS Kopegtel (Network Management System) adalah aplikasi pemantauan jaringan yang dikembangkan untuk Kopegtel Malang. Pilot ini menguji apakah NMS dapat mendeteksi masalah jaringan nyata dan membantu Tim IT merespons lebih cepat. Lingkungan pilot terdiri atas tiga perangkat yang disetujui Tim IT, yaitu Mikrotik Utama (192.168.30.1), ONT Utama (192.168.1.1), dan Kopegtel Web (101.50.1.86). ONT adalah singkatan dari Optical Network Terminal. Ketiga perangkat dipantau melalui pemeriksaan ping, SNMP (Simple Network Management Protocol), dan API (Application Programming Interface) MikroTik sesuai modul yang aktif.

Pilot berlangsung dari 26 November sampai 15 Desember 2026. Laptop NMS tidak hidup 24 jam. Data hanya tercatat pada jam operasi kantor dan pada beberapa periode di luar jam kerja, sehingga laporan ini memisahkan waktu kalender dari waktu teramati. Jendela observasi aktual disajikan pada Tabel 1, bukan diasumsikan sebagai pemantauan 24/7.

Pembeda yang diuji berupa prediksi degradasi fiber, yaitu estimasi waktu menuju ambang Rx waspada atau kritis dari tren data DDM (Digital Diagnostic Monitoring) pada port SFP (Small Form-factor Pluggable). Pada periode ini belum ada link fiber atau prediksi yang terdaftar, sehingga bagian prediksi dilaporkan sebagai belum terverifikasi.

## 2. Metode

Angka pada laporan ini diambil dari `backend/nms.db` melalui `tools/pilot_report.py`. Alat tersebut membaca database dalam mode baca saja dan menghasilkan laporan Markdown beserta empat berkas CSV (Comma Separated Values) pendukung. Snapshot yang dipakai berupa salinan database pada 15 Desember 2026 pukul 11.27 WIB, dengan data berhenti pada pukul 11.26 WIB.

Jendela observasi dihitung dari stempel waktu pemeriksaan yang benar-benar tersimpan. Waktu teramati memakai menit unik yang memiliki minimal satu pemeriksaan di dalam jam kerja, sehingga jeda panjang seperti laptop dalam mode tidur tidak dihitung sebagai waktu terpantau. Cakupan dihitung terhadap jam kerja Senin sampai Jumat, pukul 08.00-17.00. Sabtu dan Minggu tidak dihitung, hari libur tidak dikecualikan, dan hari terakhir dihitung sampai waktu pembuatan laporan otomatis, yaitu 15 Desember pukul 11.27 WIB. Hari kerja tanpa data tetap masuk penyebut.

MTTD (Mean Time to Detect) dihitung dari cek gagal pertama pada gangguan yang sama sampai problem tercatat untuk jenis `device_down` dan `high_latency`. Nilai hanya dipakai jika cek `online` terakhir berada dalam 3 kali interval polling (minimal 3 menit) sebelum cek gagal pertama. Jika NMS sempat mati atau pindah jaringan, hasilnya `n/a`, bukan nol. Problem fiber tidak memiliki gejala cek perangkat, sehingga MTTD-nya juga `n/a`.

Latensi alarm dihitung dari `action_log` produksi pertama berstatus `sent` untuk sebuah problem dikurangi `started_at`. Uji kanal, percobaan `failed`, dan percobaan `skipped` tidak dihitung. Jika problem tidak memiliki pengiriman sukses, nilainya `n/a`. MTTR (Mean Time to Repair) dihitung dari `resolved_at - started_at` untuk problem yang sudah selesai.

Prediksi fiber dibandingkan dengan jam pertama ketika rata-rata Rx benar-benar melewati ambang. Prediksi yang belum terlewati dilaporkan sebagai belum terverifikasi. Uji kanal dengan awalan `Uji kirim:` dilaporkan terpisah dan tidak dihitung sebagai alarm produksi.

Untuk melihat pola, problem jenis `device_down` dan `high_latency` diurutkan menurut `started_at`. Problem yang berjarak 5 menit atau kurang dari problem sebelumnya digabung ke dalam episode yang sama; jarak lebih dari 5 menit memulai episode baru. Tiga temuan konfigurasi MikroTik tidak dikelompokkan karena bukan gangguan ketersediaan atau latensi. Pengelompokan ini hanya alat analisis; jumlah problem yang dilaporkan tetap 393.

## 3. Hasil

### 3.1 Cakupan dan jendela observasi

Selama periode, NMS mencatat 17.550 pemeriksaan dari tiga perangkat, tanpa pemeriksaan berstatus pemeliharaan (maintenance). Status pemeriksaan terdiri atas 15.380 online, 66 degraded, dan 2.104 offline, sehingga proporsi pemeriksaan online 87,6%. Angka ini dihitung dari pemeriksaan, sehingga tidak sama dengan SLA (Service Level Agreement) ketersediaan perangkat.

Data tercatat pada 16 hari. Dari 14 hari kerja yang diharapkan, 12 hari memiliki data di jam kerja dan 2 hari tidak. Waktu teramati di dalam jam kerja mencapai 64,10 jam dari 120,5 jam, atau 53,2%. Cakupan ini mengukur menit unik yang memiliki minimal satu pemeriksaan, bukan lama jaringan hidup.

Dua hari kerja tanpa data di jam kerja terjadi pada 27 November, yang hanya memiliki data pukul 20.15-23.26, dan 3 Desember, yang tidak memiliki data. Data pada 6 dan 13 Desember berada di luar jam kerja karena kedua tanggal tersebut jatuh pada hari Minggu. Data 15 Desember berhenti pada pukul 11.26 karena cutoff.

**Tabel 1. Jendela observasi per hari**

| Tanggal | Mulai | Selesai | Jam |
|---|---|---|---|
| 2026-11-26 | 10.09 | 16.20 | 6,18 |
| 2026-11-27 | 20.15 | 23.26 | 3,19 |
| 2026-11-30 | 09.04 | 16.06 | 7,03 |
| 2026-12-01 | 04.10 | 15.59 | 11,82 |
| 2026-12-02 | 05.32 | 15.59 | 10,45 |
| 2026-12-04 | 14.23 | 16.32 | 2,15 |
| 2026-12-05 | 02.05 | 13.19 | 11,23 |
| 2026-12-06 | 02.57 | 04.36 | 1,66 |
| 2026-12-07 | 00.54 | 16.02 | 15,15 |
| 2026-12-08 | 08.59 | 16.06 | 7,12 |
| 2026-12-09 | 09.16 | 23.59 | 14,72 |
| 2026-12-10 | 00.00 | 23.34 | 23,57 |
| 2026-12-11 | 02.47 | 15.34 | 12,79 |
| 2026-12-13 | 10.53 | 16.34 | 5,68 |
| 2026-12-14 | 09.01 | 15.55 | 6,89 |
| 2026-12-15 | 10.17 | 11.26 | 1,15 |

### 3.2 Perangkat dan pemeriksaan

**Tabel 2. Cakupan per perangkat**

| Perangkat | IP | Pemeriksaan | Online | Degraded | Offline | Online (%) |
|---|---|---|---|---|---|---|
| Mikrotik Utama | 192.168.30.1 | 5.807 | 5.036 | 20 | 751 | 86,7 |
| ONT Utama | 192.168.1.1 | 5.872 | 5.073 | 20 | 779 | 86,4 |
| Kopegtel Web | 101.50.1.86 | 5.871 | 5.271 | 26 | 574 | 89,8 |

Persentase online dihitung dari pemeriksaan non-pemeliharaan pada masing-masing perangkat. Mikrotik Utama memiliki jumlah pemeriksaan offline tertinggi, yaitu 751 dari 5.807 pemeriksaan. Kopegtel Web memiliki proporsi online tertinggi, yaitu 89,8%. Proporsi online ketiga perangkat berada pada rentang 86,4% sampai 89,8%.

### 3.3 Problem dan episode insiden

Problem adalah catatan masalah yang dibuat NMS dari hasil pemeriksaan perangkat. NMS membuat 393 problem dengan tingkat keparahan 328 high, 64 average, dan 1 warning. Dua problem di antaranya mulai 25 November pukul 23.15 dan selesai 26 November sehingga beririsan dengan periode. Sebanyak 388 problem selesai dan 5 masih terbuka pada cutoff. Berdasarkan jenis, 326 problem berjenis `device_down`, 64 `high_latency`, dan 3 temuan konfigurasi MikroTik yang terdiri atas `mt_login_bruteforce`, `mt_firmware_pending`, dan `mt_service_insecure`.

**Tabel 3. Problem terbuka pada cutoff 15 Desember 2026 pukul 11.26 WIB**

| Mulai | Jenis | Severity | Perangkat | Keterangan |
|---|---|---|---|---|
| 2026-12-15 10.28.33 | device_down | high | Mikrotik Utama | terbuka saat cutoff |
| 2026-12-15 10.28.11 | device_down | high | Kopegtel Web | terbuka saat cutoff |
| 2026-12-15 10.28.09 | device_down | high | ONT Utama | terbuka saat cutoff |
| 2026-12-09 15.16.46 | mt_service_insecure | high | Mikrotik Utama | temuan konfigurasi router |
| 2026-12-09 15.14.52 | mt_firmware_pending | warning | Mikrotik Utama | temuan konfigurasi router |

Tiga problem `device_down` terbuka karena ketiga perangkat tercatat tidak merespons ping pada 15 Desember pukul 10.28, sesaat sebelum cutoff. Dua problem lainnya berupa temuan konfigurasi router pada 9 Desember pukul 15.14-15.16. Temuan konfigurasi tersebut menjadi bahan perbaikan bagi Tim IT dan tidak menunjukkan kegagalan fungsi NMS.

Lima problem diakui (`ack`) oleh `admin`. Tiga problem `device_down` pada 7 Desember pukul 10.32 diakui pukul 11.04, dan dua temuan konfigurasi router pada 9 Desember diakui pukul 15.39. Tanda akui itu menunjukkan adanya respons manusia, tetapi belum membuktikan bahwa respons tersebut dipicu oleh alarm.

Pengelompokan atas 390 problem `device_down` dan `high_latency` (tanpa tiga temuan konfigurasi) menghasilkan 143 episode. Sebanyak 74 episode melibatkan ketiga perangkat, 28 episode melibatkan dua perangkat, dan 41 episode hanya melibatkan satu perangkat. Daftar lengkap ada di `laporan/lampiran/episode-5menit-20261215.csv`. Pola 74 episode tiga perangkat lebih konsisten dengan koneksi laptop NMS yang terputus daripada tiga perangkat mati bersamaan. Episode 7 Desember pukul 10.32-11.06 (problem #338 sampai #340) menunjukkan ketiga perangkat offline dalam 28 detik dan pulih dalam 9 detik; pola ini konsisten dengan gangguan jalur bersama, tetapi penyebabnya belum dikonfirmasi. Pola ini perlu dikonfirmasi Tim IT dan belum menjadi kesimpulan final.

### 3.4 Deteksi dan waktu respons

MTTD median 0,0 detik dari 365 sampel, dengan nilai maksimum 62 detik. Nilai ini mengukur jarak antara cek gagal pertama dan pencatatan problem. Proses pengumpulan berkala (`poller`) menulis cek gagal dan problem pada siklus yang sama, sehingga 0,0 detik menunjukkan latensi pencatatan, bukan deteksi jaringan seketika. Sampel yang tidak memenuhi syarat transisi rapat ditulis `n/a`, bukan nol.

Latensi alarm median 2,0 detik dari 137 pengiriman `sent`. Empat problem yang alarmnya gagal tidak memberikan sampel latensi karena tidak ada pengiriman sukses. Sebanyak 137 dari 141 alarm produksi terkirim, sehingga 97,2% alarm produksi sampai ke kanal Telegram.

MTTR median 1,0 menit dan rata-rata 41,3 menit. Sebanyak 331 dari 388 problem selesai dalam waktu kurang dari 2 menit. Tiga problem terpanjang berdurasi 3.073,4 sampai 3.074,4 menit (sekitar 51,2 jam) dan berimpit dengan jeda pencatatan 2 Desember pukul 15.59 sampai 4 Desember pukul 14.23. Durasi tersebut mencakup masa NMS tidak menulis cek, bukan lama gangguan layanan.

## 4. Alarm yang berguna

### 4.1 Rekap alarm produksi

Pada periode snapshot, `action_log` mencatat 141 alarm produksi untuk 141 problem: 137 berstatus `sent`, 4 `failed`, dan 0 `skipped`. Semua alarm produksi dikirim ke kanal Telegram `kopegtell`. Satu uji kanal berstatus `sent` dilaporkan terpisah dan tidak dihitung sebagai alarm produksi.

**Tabel 4. Rekap alarm produksi**

| Status | Jumlah | Keterangan |
|---|---|---|
| sent | 137 | terkirim ke Telegram |
| failed | 4 | gagal setelah 3 percobaan |
| skipped | 0 | tidak ada yang ditahan pada periode snapshot |
| Total | 141 | 141 problem |
| Uji kanal | 1 | tidak dihitung sebagai alarm produksi |

**Tabel 5. Alarm produksi per hari**

| Tanggal | Jumlah |
|---|---|
| 2026-12-09 | 15 |
| 2026-12-10 | 32 |
| 2026-12-11 | 25 |
| 2026-12-13 | 49 |
| 2026-12-14 | 17 |
| 2026-12-15 | 3 |
| Total | 141 |

Volume tertinggi terjadi 13 Desember, yaitu 49 alarm pada jendela data pukul 10.53-16.34. Jumlah alarm tidak sama dengan jumlah gangguan nyata, sehingga volume tersebut perlu dibaca bersama penilaian Tim IT. Tidak ada alarm pada 12 Desember karena tidak ada data pada tanggal tersebut.

Alarm produksi pertama terkirim 9 Desember 2026 pukul 11.10.07 WIB untuk problem #399 (`device_down`, high, Mikrotik Utama). Problem tercatat pukul 11.10.04 dan selesai pukul 11.10.59, sehingga latensi alarm 3 detik dan durasi problem 0,9 menit. Kejadian ini membuktikan jalur dari problem baru ke Telegram bekerja.

### 4.2 Kegagalan pengiriman

Empat alarm gagal setelah tiga percobaan dengan pesan "Gagal menghubungi Telegram. Periksa jaringan dan bot_token." Satu kegagalan terjadi 14 Desember pukul 13.26 untuk problem #531. Tiga kegagalan terjadi 15 Desember pukul 10.28 untuk problem #537, #538, dan #539. Kegagalan ini menunjukkan gangguan koneksi ke Telegram pada saat pengiriman, bukan kesalahan logika pemilihan problem. Karena tidak ada pengiriman sukses, keempat problem tidak masuk sampel latensi alarm.

### 4.3 Alarm setelah cutoff

Setelah cutoff, database live mencatat 10 alarm produksi tambahan yang semuanya berstatus `sent` pada 15 Desember 2026 pukul 14.09-14.32 WIB, yaitu problem #540 sampai #549. Lima di antaranya cocok dengan tangkapan layar Telegram: #545 AVERAGE ONT Utama (problem tercatat 14.26.27, alarm terkirim 14.26.30), #546 AVERAGE Mikrotik Utama (tercatat 14.26.36, terkirim 14.26.37), #547 AVERAGE ONT Utama (tercatat 14.32.27, terkirim 14.32.30), #548 HIGH Kopegtel Web (tercatat 14.32.28, terkirim 14.32.30), dan #549 AVERAGE Mikrotik Utama (tercatat 14.32.33, terkirim 14.32.35). Baris "Masalah: Kopegtel Web: latensi 489 ms" pada 14.26.27 adalah baris ketiga template `Pilot - alert high` (ID 2), yang berbunyi `[NMS Kopegtel] {severity}`, `Perangkat: {perangkat} ({ip})`, `Masalah: {pesan}`, dan `Waktu kirim: {waktu}`. Template itu dibuat 9 Desember 2026 pukul 11.00.17 WIB dan tidak berubah sampai verifikasi 17 Desember 2026. Problem #544 (`high_latency`, average) memiliki pesan yang sama dan alarmnya tercatat terkirim pukul 14.26.30 WIB. Dengan demikian tidak ada format pendek terpisah; baris tersebut adalah bagian dari template panjang. Empat alarm pertama (#540 sampai #543) terkirim pukul 14.09-14.13 WIB; selain itu ada satu uji kanal terpisah pukul 13.22.46 WIB. Seluruh alarm produksi tersebut berada di luar 141 alarm snapshot dan tidak mengubah angka laporan.

### 4.4 Penilaian Tim IT

Tim IT menyatakan alarm produksi berguna. Pernyataan tersebut disampaikan melalui pengguna pada 16 Desember 2026 dan bersifat umum, belum dirinci per problem. Atas dasar itu, kriteria minimal satu alarm berguna dinilai terpenuhi. Tabel 6 memuat contoh alarm. Untuk tiga alarm terkirim, kolom "Berguna?" diisi `umum: berguna`, bukan penilaian per problem; untuk dua alarm gagal, kolom diisi `tidak terkirim` karena tidak sampai ke Telegram. Kolom `berguna` pada `alarm.csv` arsip tetap dikosongkan agar checksum snapshot tidak berubah; penilaian dicatat pada laporan ini. Paket konfirmasi per problem dan episode disiapkan di `laporan/konfirmasi-tim-it-20261216.md`; sampai paket diisi, penilaian tetap bersifat umum.

**Tabel 6. Contoh alarm produksi dan status penilaian Tim IT**

| Waktu | Problem | Jenis | Severity | Status | Berguna? | Catatan |
|---|---|---|---|---|---|---|
| 2026-12-09 11.10.07 | #399 | device_down | high | sent | umum: berguna | alarm produksi pertama; 3 detik setelah problem tercatat; penilaian umum Tim IT |
| 2026-12-09 15.14.54 | #407 | mt_firmware_pending | warning | sent | umum: berguna | temuan konfigurasi router; diakui admin, masih terbuka saat cutoff; penilaian umum Tim IT |
| 2026-12-09 15.16.48 | #408 | mt_service_insecure | high | sent | umum: berguna | temuan konfigurasi router; diakui admin, masih terbuka saat cutoff; penilaian umum Tim IT |
| 2026-12-14 13.26.16 | #531 | device_down | high | failed | tidak terkirim | gagal setelah 3 percobaan; tidak dapat dinilai sebagai alarm yang diterima |
| 2026-12-15 10.28.35 | #539 | device_down | high | failed | tidak terkirim | gagal setelah 3 percobaan; problem masih terbuka saat cutoff |

### 4.5 Pengamatan jendela re-notifikasi rc.2

Jendela re-notifikasi rc.2 aktif setelah server dinyalakan ulang 15 Desember 2026 pukul 15.37 WIB dan sehat pukul 15.38 WIB. Pengamatan database live sampai 17 Desember 2026 pukul 09.59 WIB belum menemukan baris `action_log` berstatus `skipped` akibat jendela ini. Pada 16 Desember pukul 09.54, tiga alarm `device_down` gagal dikirim karena gangguan koneksi Telegram (problem #550 sampai #552). Karena jendela hanya menghitung kiriman `sent`, kegagalan tersebut tidak menekan pengiriman berikutnya. Alarm `device_down` Kopegtel Web terkirim pukul 13.09.42 (#553), 13.58.53 (#554), dan 15.38.37 (#555). Jarak #553 ke #554 adalah 49,2 menit dan #554 ke #555 99,7 menit, sehingga tidak ada pasangan perangkat dan jenis yang sama dalam 15 menit setelah aktivasi.

Efektivitas jendela diukur melalui replay data nyata. Dari 150 kiriman produksi berstatus `sent` pada aturan #2, 37 kiriman (24,7%) akan tertahan jika jendela 15 menit berlaku sepanjang periode; 113 tetap terkirim. Contoh paling jelas terjadi 15 Desember sebelum rc.2 aktif: #545 dan #547 (ONT Utama, `high_latency`) berjarak 6,0 menit, sedangkan #546 dan #549 (Mikrotik Utama, `high_latency`) berjarak 6,0 menit. Kedua alarm yang lebih baru (#547 dan #549) akan tertahan oleh jendela. Replay memakai aturan yang sama dengan kode: pasangan perangkat dan jenis, hanya status `sent`, dan patokan kiriman sukses terakhir. Rincian ada di `laporan/lampiran/replay-renotifikasi-20261216.csv`.

Replay adalah penghitungan ulang data historis, bukan pengamatan live. Setelah aktivasi rc.2, belum ada pasangan dalam 15 menit sehingga baris `skipped` belum muncul. Pemantauan otomatis read-only dijadwalkan setiap 30 menit sampai 23 Desember 2026 pukul 17.00 WIB untuk menangkap bukti live tersebut. Seluruh kejadian ini di luar angka snapshot.

## 5. Prediksi fiber: hasil versus kenyataan

Pada periode ini tidak ada prediksi fiber yang tercatat. Total prediksi 0, terkonfirmasi 0, belum terverifikasi 0, dan median lead time `n/a`. Tabel `fiber_prediction_log` dan `prediksi.csv` kosong. Belum ada link fiber dengan port SFP/DDM yang terdaftar, sehingga model regresi linear tidak dapat dijalankan.

Status bagian ini belum terverifikasi. Angka 0 berarti tidak ada bukti yang dapat dinilai, bukan klaim bahwa kondisi fiber aman. Prediksi baru dapat dinilai setelah link fiber dan data DDM tersedia, lalu dibandingkan dengan waktu ambang benar-benar terlewati.

## 6. Batasan

### 6.1 Batasan data

- Data hanya tercatat saat laptop NMS hidup. Malam dan akhir pekan tidak diklaim sebagai waktu terpantau.
- Cakupan dihitung terhadap jam kerja Senin sampai Jumat. Hari libur tidak dikecualikan dan hari terakhir dihitung sampai waktu laporan dibuat.
- Waktu teramati memakai menit unik yang memiliki minimal satu pemeriksaan. Jeda panjang tidak dihitung sebagai waktu teramati.
- MTTD `n/a` berarti transisi online ke gagal tidak teramati rapat, misalnya karena NMS mati atau pindah jaringan. Nilai itu bukan nol detik.
- Latensi alarm hanya dihitung dari pengiriman `sent`. Uji kanal, percobaan `failed`, dan `skipped` tidak dihitung. Tanpa pengiriman sukses, nilainya `n/a`.
- MTTR problem panjang dapat mencakup masa NMS tidak menulis cek. Durasi problem mencakup masa tanpa pencatatan, sehingga tidak sama dengan durasi gangguan layanan.
- Perangkat yang tidak terjangkau dari jaringan NMS, misalnya karena laptop berada di WiFi lain, tercatat offline. `tools/pilot_connectivity.py` dipakai untuk membedakan gangguan jaringan NMS dari perangkat mati.
- Prediksi fiber memakai regresi linear sederhana. Prediksi bukan jaminan dan tidak menggantikan pemeriksaan fisik fiber.
- Uji kanal dilaporkan terpisah dan tidak dihitung sebagai alarm produksi.
- Angka `n/a` dan sel kosong pada CSV berarti bukti belum tersedia, bukan nol.
- Pada snapshot, kolom "Berguna?" di CSV masih kosong karena penilaian Tim IT baru diterima 16 Desember 2026. Penilaian umum dicatat di bagian 4.4; rincian per problem belum tersedia.
- Jendela re-notifikasi alarm (rc.2) baru aktif setelah server dinyalakan ulang pada 15 Desember 2026 pukul 15.37 WIB (sehat pukul 15.38 WIB), setelah cutoff. Sampai 17 Desember 2026 pukul 09.59 WIB belum ada alarm berulang pada perangkat dan jenis yang sama dalam 15 menit sehingga baris `skipped` belum muncul. Replay 150 kiriman produksi memperkirakan 37 kiriman (24,7%) akan tertahan, tetapi angka itu bukan pengamatan live. Efektivitas live belum teruji dan tidak termasuk angka laporan ini.

### 6.2 Catatan selisih angka

Tiga selisih sumber dicatat agar tidak menimbulkan ambiguitas.

1. Laporan otomatis pukul 11.27 mencetak latensi alarm median 2,0 detik dari 141 sampel. Filter `status='sent'` baru ditambahkan ke `tools/pilot_report.py` pada commit `2aef46a` pukul 14.46 hari yang sama. Dengan definisi yang berlaku sekarang, sampel menjadi 137 dan median tetap 2,0 detik.
2. Catatan status 15 Desember (sebelum dikoreksi 16 Desember) menyebut empat kegagalan alarm terjadi 15 Desember pukul 10.28. `alarm.csv` menunjukkan satu kegagalan pada 14 Desember pukul 13.26 dan tiga kegagalan pada 15 Desember pukul 10.28. Laporan ini memakai `alarm.csv` sebagai data primer.
3. Laporan otomatis menulis periode sampai 15 Desember pukul 23.59, tetapi data berhenti pada cutoff pukul 11.26. Laporan ini memakai cutoff tersebut.

Angka snapshot 9 Desember 2026 pukul 09.55 (10.657 pemeriksaan, 248 problem, cakupan 48,4%, MTTD 0,0 detik, MTTR median 1,0 menit dengan rata-rata 58,4 menit) berlaku sebagai catatan historis. Angka itu tidak dipakai untuk menyimpulkan kondisi periode ini.

### 6.3 Batasan bukti dan konfirmasi

Beberapa klaim belum dapat ditutup dengan bukti yang tersedia sampai verifikasi 17 Desember 2026 pukul 09.59 WIB.

- **Penilaian Tim IT masih umum.** Pernyataan 16 Desember 2026 belum dirinci per problem dan belum menyebut identitas reviewer. Paket `laporan/konfirmasi-tim-it-20261216.md` berstatus menunggu reviewer; human gate untuk paket tersebut berstatus `awaiting-review` dengan 0 dari 5 ronde terkumpul, sehingga Tabel 6 memakai label `umum: berguna` untuk alarm terkirim dan kriteria "Insiden nyata" tetap berstatus kandidat.
- **Konfirmasi episode belum tersedia.** Episode 7 Desember 2026 (episode 67) dan 74 episode tiga perangkat masih berupa interpretasi dari pola waktu. Tanda akui `admin` pada lima problem menunjukkan respons manusia, tetapi belum membuktikan bahwa respons dipicu oleh alarm atau bahwa ketiga perangkat mati bersamaan.
- **Efektivitas jendela re-notifikasi live belum teramati.** Sejak aktivasi rc.2 pada 15 Desember 2026 pukul 15.37 WIB sampai 17 Desember 2026 pukul 09.59 WIB belum ada baris `action_log` berstatus `skipped`. Replay 37 dari 150 kiriman (24,7%) merupakan penghitungan ulang data historis, dan pemantauan otomatis read-only berjalan setiap 30 menit sampai 23 Desember 2026 pukul 17.00 WIB.
- **Pengamatan live berhenti pada cutoff verifikasi.** Database live diperiksa sampai 17 Desember 2026 pukul 09.59 WIB. Alarm, problem, atau baris `skipped` setelah waktu tersebut belum tercakup. Sebanyak 13 alarm terkirim dan 3 kegagalan pada 15-16 Desember 2026 merupakan data tambahan di luar angka snapshot.
- **Cakupan dan generalisasi terbatas.** Pilot hanya mencakup tiga perangkat, 12 hari kerja berdata di jam kerja, dan cakupan 53,2% dari jam kerja, sehingga hasil belum dapat digeneralisasi ke luar periode dan perangkat yang teramati. Laporan dampak ini memuat berkas snapshot dan analisis di bagian 8; foto kegiatan dan data administratif belum tersedia sebagai berkas pendukung laporan ini.

## 7. Kesimpulan

### 7.1 Yang terbukti

NMS mencatat 17.550 pemeriksaan dari tiga perangkat pada 16 hari berdata dan membuat 393 problem. Sebanyak 388 problem selesai dan 5 terbuka pada cutoff. Jalur alarm produksi bekerja: 137 alarm terkirim ke Telegram `kopegtell` dengan latensi median 2,0 detik, dan alarm pertama terkirim 3 detik setelah problem #399 tercatat pada 9 Desember 2026 pukul 11.10.07 WIB. Data dapat dilacak ke salinan baca saja dan CSV pendukung. Tim IT juga menyatakan bahwa alarm produksi berguna (pernyataan umum, 16 Desember 2026). Verifikasi database setelah cutoff mencatat 10 alarm produksi terkirim tambahan pada 15 Desember pukul 14.09-14.32 WIB, termasuk lima alarm yang sebelumnya hanya berupa tangkapan layar. Replay 150 kiriman produksi sampai 16 Desember 2026 menunjukkan 37 kiriman (24,7%) akan tertahan oleh jendela 15 menit; contohnya #547 dan #549 yang berjarak 6,0 menit dari kiriman sejenis. Angka ini berasal dari penghitungan ulang data historis, bukan pengamatan live.

### 7.2 Yang belum terbukti

Kegunaan alarm sudah dikonfirmasi secara umum oleh Tim IT, tetapi belum dirinci per problem dan belum menjadi konfirmasi spesifik episode insiden. Efektivitas jendela re-notifikasi pada lalu lintas live juga belum teramati karena belum ada pasangan dalam 15 menit setelah aktivasi; angka replay 24,7% bukan bukti live. Prediksi fiber belum dapat dinilai karena tidak ada link, prediksi, atau data DDM pada periode ini. Sifat 74 episode tiga perangkat tetap merupakan interpretasi yang belum dikonfirmasi secara spesifik: pola tersebut lebih konsisten dengan koneksi laptop NMS terputus daripada tiga perangkat mati bersamaan. Cakupan jam kerja 53,2% membatasi generalisasi hasil ke luar waktu teramati, dan target 10 perangkat belum tercapai karena pilot hanya mencakup tiga perangkat.

### 7.3 Status kriteria pilot

**Tabel 7. Status kriteria pilot**

| Kriteria | Target | Hasil pada cutoff | Status |
|---|---|---|---|
| Perangkat | minimal 10 | 3 | Belum |
| Hari kerja | minimal 10 | 12 hari kerja berdata di jam kerja | Terpenuhi |
| Insiden nyata | minimal 1 | 393 problem; 5 diakui admin; episode belum dikonfirmasi spesifik | Kandidat, perlu konfirmasi |
| Alarm berguna | minimal 1 | 137 alarm terkirim; Tim IT menyatakan alarm berguna secara umum | Terpenuhi |
| Prediksi fiber | minimal 1 link dengan ETA | 0 link, 0 prediksi | Belum |

Pernyataan Tim IT disampaikan melalui pengguna pada 16 Desember 2026 dan bersifat umum; penilaian tidak dirinci per problem dan tidak secara eksplisit mengonfirmasi episode insiden. Status "Belum" berarti bukti untuk kriteria tersebut belum ada; "Kandidat" berarti ada indikasi tetapi belum dikonfirmasi. Fitur pencatatan pemeriksaan dan pembuatan problem tetap berjalan.

### 7.4 Rekomendasi

1. Tim IT mengisi paket konfirmasi `laporan/konfirmasi-tim-it-20261216.md` untuk merinci alarm yang dinilai berguna dan mengonfirmasi episode 7 Desember pukul 10.32-11.06 (episode 67) serta 74 episode tiga perangkat.
2. Penambahan perangkat dipertimbangkan jika pilot ingin mencapai target 10 perangkat. Penambahan link fiber dengan port SFP/DDM diperlukan jika prediksi ingin dinilai.
3. Koneksi dan waktu aktif laptop NMS dijaga agar cakupan jam kerja meningkat. Jeda panjang tidak hanya menurunkan cakupan, tetapi juga mendistorsi MTTD dan MTTR.
4. Pengamatan jendela re-notifikasi 15 menit dilanjutkan sampai alarm berulang pada perangkat dan jenis yang sama muncul dalam 15 menit. Replay 150 kiriman menunjukkan 37 kiriman (24,7%) akan tertahan; pemantauan otomatis berjalan setiap 30 menit sampai 23 Desember 2026. Jika pesan masih terlalu sering, nilai dapat diubah melalui pengaturan; nilai 0 menonaktifkan jendela.
5. Kegagalan kanal Telegram dipisahkan dari kegagalan logika alarm. Log `failed` dan percobaan ulang dipertahankan agar gangguan koneksi tidak disalahartikan sebagai problem yang tidak terdeteksi.

## 8. Lampiran

### 8.1 Berkas pendukung

Berkas berikut berada di dalam arsip `F:\Laporan\serah-terima-20261215\snapshot-pilot-20261215.zip`:

- `snapshot-pilot-20261215/nms-20261215-042627.db`: salinan database sumber.
- `snapshot-pilot-20261215/manifest.json`: cutoff, periode, dan ringkasan snapshot.
- `snapshot-pilot-20261215/pilot-report-20261215-1127.md`: laporan otomatis lengkap.
- `snapshot-pilot-20261215/cakupan-perangkat.csv`: cakupan per perangkat.
- `snapshot-pilot-20261215/insiden.csv`: 393 problem dengan MTTD, latensi alarm, dan MTTR.
- `snapshot-pilot-20261215/alarm.csv`: 141 alarm produksi dan 1 uji kanal.
- `snapshot-pilot-20261215/prediksi.csv`: kosong, tidak ada prediksi.
- SHA-256 arsip: `8572a80dcc19265cdbc0b594e380f6758f49d3b10b4a9bc86b7b51858aea3e11`.

### 8.2 Cara mereproduksi

Jalankan dari akar repo:

```powershell
.\.venv\Scripts\python.exe tools\pilot_report.py --since 2026-11-26 --until 2026-12-15 --out laporan
```

Angka pada laporan ini diambil dari snapshot 15 Desember pukul 11.27. Menjalankan ulang alat pada database live setelah cutoff akan menghasilkan angka yang lebih besar.

Untuk menghitung ulang waktu kirim sukses pertama per problem dengan definisi `sent`, gunakan query berikut pada snapshot, lalu hitung selisihnya terhadap `started_at`:

```sql
SELECT problem_id, MIN(ts) AS ts
FROM action_log
WHERE problem_id IS NOT NULL
  AND status = 'sent'
  AND COALESCE(detail, '') NOT LIKE 'Uji kirim:%'
GROUP BY problem_id;
```

### 8.3 Berkas analisis tambahan

Berkas berikut berada di luar arsip snapshot dan tidak mengubah checksum arsip:

- `laporan/lampiran/episode-5menit-20261215.csv`: 143 episode dari 390 problem `device_down` dan `high_latency`. Problem diurutkan menurut `started_at`; problem yang berjarak 5 menit atau kurang dari problem sebelumnya digabung.
- `laporan/lampiran/replay-renotifikasi-20261216.csv`: 150 kiriman produksi pada aturan #2 dengan penanda `would_suppress`. Replay menghitung pasangan perangkat dan jenis yang sama, hanya status `sent`, dan memakai kiriman sukses terakhir sebagai patokan.
- `laporan/konfirmasi-tim-it-20261216.md`: paket konfirmasi per alarm dan episode untuk Tim IT. Kolom penilaian sengaja kosong sampai diisi reviewer.

Replay dan daftar episode adalah alat analisis, bukan data operasional baru. Angka snapshot tetap 141 alarm produksi, 137 di antaranya `sent`.
