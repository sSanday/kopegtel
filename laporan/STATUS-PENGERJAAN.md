# Status Pengerjaan Laporan KP Kopegtel

## Tujuan
Menyelesaikan revisi laporan Kerja Praktik NMS Kopegtel Malang berdasarkan dokumen audit, membuat artikel dari template IT-Edu 2026, dan menjaga pratinjau HTML tetap mengikuti DOCX/PDF terbaru.

## Fakta terverifikasi
- Dokumen aktif: `F:\Laporan\Laporan_KP_rev.docx`; salinan kerja di `laporan/Laporan_KP_rev.docx`. PDF: `F:\Laporan\Laporan_KP_rev.pdf` dan `laporan/Laporan_KP_rev.pdf`.
- Backup sebelum revisi: `C:\Users\sandi\AppData\Local\Temp\opencode\Laporan_KP_before_revisi.docx`.
- Laporan 45 halaman, 8.191 kata, tanpa halaman kosong.
- 3.3 Uraian Kegiatan: pengantar, Tabel 1 (13 kelompok, 5 kolom, total 65 hari), dan subbab 3.3.1 sampai 3.3.5 dari logbook 24 Agustus sampai 10 Desember 2026.
- 4.2 Analisis dan Pembahasan, 5.1 Kesimpulan, dan 5.2 Saran selesai; daftar pustaka 13 entri, semuanya dikutip di badan laporan.
- Revisi audit yang sudah diterapkan: heading BAB I, penutup 1.1, Kata Pengantar, butir manfaat 1.3, heading 2.1.4, misi butir 3, paragraf 2.4, paragraf kedua 4.1, penutup 4.2 dan 5.1, serta istilah halaman.
- Klaim "tiga detik setelah masalah tercatat" sudah dihapus dari 4.2 dan 5.1. Fakta yang dipakai: alarm produksi pertama terkirim 9 Desember 2026 pukul 11.10.07 WIB untuk masalah nomor 399 `device_down` pada `Mikrotik Utama`, selesai pukul 11.10.59 WIB.
- Penilaian pilot disesuaikan: target sepuluh perangkat dicatat sebagai rencana yang berhenti pada tiga perangkat, dan jumlah itu dinyatakan cukup untuk membuktikan sistem bekerja pada data perangkat nyata. Prediksi fiber dinyatakan di luar lingkup pilot, tidak dijadikan kriteria keberhasilan, dan tidak lagi dimasukkan ke saran 5.2.
- Nomor halaman daftar isi sudah dicocokkan dengan PDF: DAFTAR ISI vii, DAFTAR TABEL ix, DAFTAR GAMBAR x, DAFTAR LAMPIRAN xi, BAB I 1, 1.1 1, 1.2 2, 1.3 3, BAB II 4, 2.1.4 5, 2.2 5, 2.3 5, 2.4 7, BAB III 8, 3.3.1 11, 3.3.2 12, 3.3.3 13, 3.3.4 14, 3.3.5 14, BAB IV 16, 4.1 16, 4.2 21, BAB V 28, 5.1 28, 5.2 29, DAFTAR PUSTAKA 32, LAMPIRAN 33.
- Daftar tabel: Tabel 1 halaman 10. Daftar gambar: Gambar 1 halaman 6, Gambar 2 halaman 8, Gambar 3 halaman 18, Gambar 4 halaman 19, Gambar 5 halaman 20.
- Daftar lampiran memuat tujuh entri, semuanya halaman 33.
- Gambar 3 sampai 5 disusun bertumpuk, bagian (a) di atas dan (b) di bawah, dengan keterangan gambar dan baris sumber.
- Halaman Lampiran memuat judul Lampiran 1, placeholder foto, dan judul Lampiran 2 sampai 7.
- Halaman pengesahan memakai placeholder `[Nama Dosen Penguji]`; baris NIP/NIDN dibiarkan kosong, bukan dikarang.
- Pratinjau HTML dibuat ulang dari PDF final: 45 halaman, 6,24 MB, tersimpan di `laporan/pratinjau/laporan-kp.html` dan `F:\Laporan\pratinjau\laporan-kp.html`.
- Angka pilot tetap pada cutoff 9 Desember 2026 pukul 09.55 WIB: 10.657 pemeriksaan dari 3 perangkat, 248 masalah (208 high, 40 average), MTTD median 0,0 detik, MTTR median 1,0 menit dengan rata-rata 58,4 menit, cakupan 40,12 dari 82,9 jam (48,4%).
- Pengujian otomatis: 528 kasus pytest lulus dalam 697,54 detik dengan perangkat tiruan; bukan bukti uji lapangan.

## Artikel IT-Edu 2026
- Berkas: `laporan/Artikel_IT_Edu_2026.docx` dan `laporan/Artikel_IT_Edu_2026.pdf`, 8 halaman, 3.691 kata menurut Word. Dibuat dari salinan `C:\Users\sandi\Downloads\Template IT Edu 2026.docx`; template sumber tidak diubah.
- Isi: judul 11 kata, satu penulis dan satu afiliasi (Universitas Merdeka Malang), abstrak Indonesia 163 kata dan Inggris 178 kata, kata kunci dua bahasa, PENDAHULUAN, METODE dengan lima subbab, HASIL DAN PEMBAHASAN dengan Tabel 1, KESIMPULAN, DEKLARASI PENGGUNAAN AI, dan 18 daftar pustaka yang semuanya dikutip.
- Sembilan sumber baru terbit 2022-2026 dan sudah disitasi di badan artikel: Mekrache dkk. (2024, IEEE COMST), Sugeng (2023, AIP Conference Proceedings), Augustyniak dkk. (2024, CCIS Springer), Misbakhudin dan Prapanca (2023, IT-Edu), Dalimunthe dan Saputra (2022, JURTEKSI), Nurjanah dkk. (2024, Jurnal Pilar Nusa Mandiri), Tariq dkk. (2025, ACM Computing Surveys), Parsa dkk. (2022, IEEE Access), dan Babbar dkk. (2022, JOCN). Metadata sudah diverifikasi melalui Crossref dan OpenAlex.
- Komposisi pustaka: 11 dari 18 entri (61,1 persen) terbit 2022-2026, memenuhi ambang 60 persen. Jurnal Scopus lima tahun terakhir terpenuhi oleh IEEE COMST, ACM Computing Surveys, IEEE Access, dan JOCN. Artikel IT-Edu lima tahun terakhir terpenuhi oleh Misbakhudin dan Prapanca (2023).
- Angka artikel sama dengan laporan: 528 kasus uji lulus dalam 697,54 detik, 10.657 pemeriksaan dari tiga perangkat, 248 masalah, MTTD median 0,0 detik, MTTR median 1,0 menit dan rata-rata 58,4 menit, cakupan 48,4 persen, serta alarm 9 Desember 2026 pukul 11.10.07 WIB.
- Tabel Article Info ditempatkan di halaman 1 dengan abstrak 9 pt agar tidak memisahkan halaman judul. Riwayat artikel diisi sesuai gambar yang diberikan pengguna: Received 10 Januari 2026, Revised 20 Januari 2026, Accepted 25 Januari 2026, Published 30 Januari 2026. Surel penulis sudah diisi `sandizakaria77@gmail.com`.
- Tabel 1 mulai di halaman 4 dan berlanjut ke halaman 5 dengan baris kepala berulang. Pemotongan ini konsekuensi mempertahankan panjang 8 halaman; gambar dan keterangan tabel tetap utuh.
- Masthead halaman pertama (volume, nomor, tahun, DOI) adalah bawaan template dan perlu diperbarui editor jika artikel diterima.

## Bagian selesai
- Seluruh temuan audit pada naskah: struktur, paragraf duplikat, placeholder, istilah, nomor halaman, daftar gambar, dan daftar lampiran.
- Penyelarasan penilaian pilot: tiga perangkat diterima sebagai ruang lingkup, prediksi fiber di luar kriteria, dan bukti utama diarahkan pada pemakaian fitur dengan data nyata.
- Tata letak gambar 3 sampai 5, halaman lampiran, dan pemisah bab.
- Pratinjau HTML dan salinan DOCX/PDF di folder `laporan/`.
- Artikel IT-Edu 2026 lengkap dalam DOCX dan PDF, 8 halaman, memakai template resmi, dengan tabel ringkasan pilot dan 18 daftar pustaka yang seluruhnya dikutip.
- Syarat referensi template IT-Edu terpenuhi: 11 dari 18 sumber (61,1 persen) terbit 2022-2026, termasuk empat jurnal Scopus dan satu artikel IT-Edu.

## Belum selesai
- Foto kegiatan dan dokumen Lampiran 1 sampai 7 belum tersedia; halaman lampiran baru memuat judul dan placeholder.
- Nama dan NIP/NIDN dosen penguji serta nama pembimbing lapangan belum diisi.
- Rincian penilaian Tim IT per problem dan konfirmasi spesifik episode insiden belum tersedia.
- Tanggal riwayat artikel berasal dari gambar yang diberikan pengguna dan belum dikonfirmasi editor jurnal.
- Pembacaan akhir seluruh dokumen oleh penulis atau pembimbing.

## Pertanyaan yang masih diperlukan
- Tidak ada pertanyaan baru; data administratif yang belum tersedia tetap ditandai placeholder.

## Langkah berikutnya
Membaca ulang artikel bersama pembimbing, lalu menyerahkan DOCX dan PDF kepada editor. Editor dapat menyesuaikan riwayat artikel bila tanggal resminya berbeda.

## Buffer 14 Desember 2026 (pengembangan)

- **Selesai:** (1) `ModuleSession` MikroTik menghentikan sesi setelah kegagalan fatal pertama, sehingga koneksi yang putus tidak lagi menambah timeout 5 detik per modul; (2) indeks `idx_checks_device_time` diperluas ke `(device_id, checked_at, status, maintenance)` lewat migrasi idempoten; (3) `tools/loadtest.py` menerima `--scale 30`.
- **Bukti utama:** `pytest tests/ -q` → **530 passed, 0 failed**, exit 0, 303,18 detik, log `logs/verify-2026-12-14-buffer-suite.log`; `pip-audit -r requirements.lock` → tidak ada kerentanan; `pip check` bersih; tes baru `test_session_stops_calling_api_after_timeout` dan `test_device_checks_index_covers_availability_query` merah sebelum perbaikan dan hijau sesudahnya; drill migrasi pada salinan `backups/nms-20261214-021856.db` → kolom indeks benar, `availability_map` 4,1 ms, `integrity_check: ok`.
- **Angka performa 30 perangkat (sintetis, tick 1 menit):** p95 `/api/devices` 505–789 ms pada dua run → **82–89 ms**; p95 `/api/summary` 41 ms → 26 ms; estimasi siklus poll 8 worker 10,9 s dari 60 s; 0 error `database is locked`; ukuran DB 93,3 MB/hari. Bukti mentah: `laporan/loadtest-30-20261214-sebelum.json` dan `laporan/loadtest-30-20261214-sesudah.json`; ringkasan di `docs/SKALA.md`; temuan di `docs/TEMUAN.md`.
- **Belum terverifikasi:** server port 5000 belum di-restart, jadi migrasi indeks pada `backend/nms.db` baru berjalan saat start berikutnya (butuh persetujuan); penilaian alarm oleh Tim IT #1 masih menunggu Bagian B; laporan armada 30 perangkat ~331 ms, sedikit di atas target 300 ms.
- **Klasifikasi temuan tersisa:** pengulangan alarm `device_down` saat flapping (39 dari 124 alarm, 22 klaster ≤10 menit) = **P2 dokumentasi** — semua alarm terkirim, tiap alarm milik problem berbeda, gerbang badai ≥5 problem/60 detik tidak menangkap jeda >60 detik; usulan jendela re-notifikasi per perangkat+jenis belum diterapkan karena perlu penilaian Tim IT. Dua problem terbuka (407 `mt_firmware_pending`, 408 `mt_service_insecure`) = temuan konfigurasi router untuk Tim IT, bukan bug NMS. Tidak ada P0/P1 tersisa.
- **Langkah berikutnya:** dengan izin, restart server lalu ukur `/api/devices` pada DB pilot dan pastikan indeks baru terpasang; setelah itu masuk feature freeze 15 Desember.
- **File kesinambungan:** `laporan/STATUS-PENGERJAAN.md` (bagian ini).

## Feature freeze dan snapshot 15 Desember 2026

- **Selesai:** seluruh perubahan dikomit dalam 15 commit pada 15 Desember 2026; `CHANGELOG.md` dibuat; audit ship-gate ditriase; snapshot pilot baru diambil dari salinan database read-only; tag `v1.0.0-rc.1` disiapkan.
- **Snapshot:** `laporan/snapshot-pilot-20261215/` dibuat 15 Desember 2026 pukul 11.27 WIB dari backup `nms-20261215-042627.db` (SQLite backup API, `integrity_check: ok`). Data berlaku sampai 11.26 WIB; tanggal 15 Desember belum penuh.
- **Angka snapshot baru (26 Nov-15 Des):** 17.550 pemeriksaan dari 3 perangkat; online 15.380 (87,6%), degraded 66, offline 2.104; 393 problem (328 high, 64 average, 1 warning), 5 terbuka dan 388 selesai; MTTD median 0,0 detik (365 sampel); latensi alarm median 2,0 detik (137 sampel `sent`; laporan otomatis 11.27 masih mencetak 141 sampel); MTTR median 1,0 menit, rata-rata 41,3 menit; cakupan jam kerja 64,10 dari 120,5 jam (53,2%); 16 hari berdata.
- **Alarm:** 141 alarm produksi (137 terkirim, 4 gagal), 1 uji kanal. Empat kegagalan terdiri atas satu pada 14 Desember pukul 13.26 WIB (#531) dan tiga pada 15 Desember pukul 10.28 WIB (#537-#539) saat Telegram tidak terjangkau; bukan kegagalan logika alarm. Kolom "Berguna?" pada snapshot masih kosong; pembaruan penilaian Tim IT 16 Desember 2026 dicatat di bagian akhir.
- **Fiber:** 0 prediksi pada periode ini; bukan angka nol yang berarti aman.
- **Ship-gate:** 7 pemeriksaan FAIL (2 CRITICAL) semuanya false positive setelah triase; tidak ada CRITICAL nyata. Rincian bukti di `laporan/shipgate-20261215.md`.
- **Verifikasi:** `pytest`, `pip-audit -r requirements.lock`, dan `pip check` dijalankan ulang 15 Desember 2026 sebelum tag.
- **Catatan:** angka pilot 9 Desember di bagian atas tetap historis dan tidak boleh dicampur dengan snapshot 15 Desember. Laporan KP yang sudah ada masih memakai cutoff 9 Desember.
- **Restart:** server port 5000 sudah di-restart 15 Desember 2026 pukul 11.55 WIB (PID 8664/6228); `/healthz` mengembalikan `ok`, poller aktif, ketiga perangkat online, dan indeks `idx_checks_device_time` aktif.
- **Belum terverifikasi:** foto dan data administratif lampiran; rincian penilaian alarm per problem dan sifat episode tiga perangkat (lihat bagian akhir).
- **File kesinambungan:** `laporan/STATUS-PENGERJAAN.md` (bagian ini) dan `laporan/snapshot-pilot-20261215/manifest.json`.

## Jendela re-notifikasi alarm dan verifikasi tag (15 Desember 2026)

- **Selesai:** perbaikan alarm berulang saat flapping (poin 3) diterapkan di `main` melalui `6a6d72c` (setting), `446e7f0` (helper DB), `3bfa402` (gate dispatch), `e369eea` (changelog rc.2), `2aef46a` (perbaikan pasca-review), `8c86295` (dokumentasi rc.2), dan commit penyelarasan definisi latensi. `tests/test_alerts_renotify.py` memuat 13 tes.
- **Perilaku:** alarm kirim langsung untuk pasangan perangkat+jenis yang sama ditekan selama `notification_renotify_minutes` (default 15, rentang 0-1440, `0` = nonaktif); percobaan yang tertahan dicatat `action_log.status='skipped'`. Aturan berbasis kebijakan eskalasi tidak terpengaruh. Hanya pengiriman `sent` yang dihitung; uji kirim (`problem_id` NULL) dan pengiriman gagal tidak menekan alarm. Problem yang sama yang dikirim ulang setelah `cooldown_seconds` aturan ingest tidak tertahan, dan gate berjalan setelah pemeriksaan template/kanal sehingga miskonfigurasi tetap tercatat `failed` atau `Kanal dinonaktifkan`.
- **Bukti merah-hijau:** lima pengaman dilepas satu per satu (gate utama, `exclude_problem_id`, urutan gate sebelum eskalasi, filter `status='sent'` di helper, dan filter `status='sent'` di laporan pilot); tiap tes penjaga merah lalu hijau setelah dipulihkan. Ledger: `.superpowers/sdd/2026-12-15-jendela-renotifikasi-alarm/progress.md`.
- **Verifikasi suite:** `pytest -q` → **543 passed, 2 warnings** dalam 340,64 detik; log `logs/verify-2026-12-15-final-rc2.log`. Naik 13 dari baseline 530.
- **Review:** review independen rc.2 menemukan 0 Critical dan 5 Important; semuanya diperbaiki. Re-review atas delta perbaikan: 0 Critical dan 1 Important (teks definisi latensi di laporan pilot) yang juga diperbaiki. Tidak ada temuan terbuka.
- **Tag rc.1:** annotated `v1.0.0-rc.1` di `4482fcd`; sudah di-push ke `origin` (remote menunjuk `4482fcd`).
- **Tag rc.2:** annotated `v1.0.0-rc.2` di `df6d449` (15 Desember 2026); sudah di-push ke `origin` (remote menunjuk `df6d449`).
- **Arsip snapshot:** `laporan/snapshot-pilot-20261215.zip` SHA-256 `8572a80dcc19265cdbc0b594e380f6758f49d3b10b4a9bc86b7b51858aea3e11`, cocok dengan `ARSIP-SHA256.txt`; tujuh berkas di `SHA256SUMS` semuanya cocok saat diverifikasi ulang dengan pembaca toleran CRLF. Catatan alat: `sha256sum -c` di Git Bash gagal karena `SHA256SUMS` ber-CRLF, bukan karena berkas rusak.
- **Serah terima arsip:** salinan di `F:\Laporan\serah-terima-20261215\snapshot-pilot-20261215.zip` dengan hash SHA-256 sama (`8572a80d...3e11`) dan `SHA256SUMS.txt` di folder yang sama. Zip bersifat gitignored sehingga database pilot tidak ikut ter-push; sengaja disalin ke disk lokal, bukan OneDrive.
- **Bukti alarm produksi (15 Desember 2026):** tangkapan layar Telegram bot `kopegtell` menunjukkan lima alarm terkirim: AVERAGE ONT Utama 14:26:27, AVERAGE Mikrotik Utama 14:26:36, AVERAGE ONT Utama 14:32:27, HIGH Kopegtel Web 14:32:28, dan AVERAGE Mikrotik Utama 14:32:33 WIB. Ini menutup pertanyaan apakah jalur problem baru → alarm produksi terpicu lagi setelah restart 11.55. Baris tambahan pada 14:26:27 ("Masalah: Kopegtel Web: latensi 489 ms") adalah baris ketiga template `Pilot - alert high` (ID 2) yang memuat `Masalah: {pesan}`; problem #544 memiliki pesan yang sama dan alarmnya terkirim 14:26:30. Tidak ada format pendek terpisah.
- **Restart aktivasi rc.2:** server dihentikan 15.36.47 dan dinyalakan ulang oleh supervisor otomatis 15.37.25; sehat 15.38.32 dengan PID 7456 (`venv python backend/serve.py --port 5000`), `GET /healthz` → 200 `{"status":"ok"}`, poller 8 worker aktif. Log: `logs/nms-serve-20261215-153725.err.log` dan `logs/nms-autostart.log`. Kode yang berjalan kini mencakup rc.2 (start 15.37 > commit terakhir 15.12).
- **Belum terverifikasi:** efektivitas live jendela re-notifikasi (replay 37 dari 150 kiriman, lihat bagian akhir); rincian penilaian Tim IT per problem; konfirmasi spesifik episode; foto dan data administratif lampiran. Catatan 16 Desember 2026: baris 14:26:27 adalah baris ketiga template ID 2, bukan format pendek terpisah; penilaian Tim IT sudah diterima secara umum; folder `laporan/` sudah dipulihkan dari HEAD (lihat bagian akhir).
- **Langkah berikutnya:** amati alarm berikutnya; bila perangkat+jenis yang sama alarm lagi dalam 15 menit, pastikan tidak ada pesan baru dan `action_log` mencatat `skipped`.
- **File kesinambungan:** `laporan/STATUS-PENGERJAAN.md` (bagian ini), `docs/superpowers/specs/2026-12-15-jendela-renotifikasi-alarm-design.md`, dan `docs/superpowers/plans/2026-12-15-jendela-renotifikasi-alarm.md`.

## Verifikasi pasca-cutoff dan penilaian Tim IT (16-17 Desember 2026)

- **Selesai:** penilaian Tim IT diterima melalui pengguna; alarm pasca-cutoff diverifikasi ke database live (10 alarm terkirim pada 15 Desember, termasuk lima alarm tangkapan layar, serta 3 kegagalan dan 3 alarm terkirim pada 16 Desember); pengamatan jendela re-notifikasi rc.2 dilakukan; folder `laporan/` dipulihkan dari HEAD; `docs/LAPORAN-DAMPAK.md` diperbarui.
- **Penilaian Tim IT:** disampaikan pengguna 16 Desember 2026 bahwa Tim IT menyatakan alarm berguna. Pernyataan bersifat umum dan belum dirinci per problem. Di `docs/LAPORAN-DAMPAK.md` bagian 4.4, Tabel 6 memakai `umum: berguna` untuk contoh alarm terkirim dan `tidak terkirim` untuk contoh alarm gagal; hanya kriteria "Alarm berguna" yang dicatat terpenuhi melalui pernyataan tersebut. Kriteria "Insiden nyata" tetap berstatus kandidat yang perlu konfirmasi spesifik. Kolom `berguna` pada `alarm.csv` arsip tetap kosong agar checksum snapshot tidak berubah.
- **Alarm setelah cutoff (database live, dibaca 16 Desember 2026):** 10 alarm produksi `sent` pada 15 Desember 2026 pukul 14.09-14.32 WIB (problem #540-#549). Lima alarm tangkapan layar cocok: #545 AVERAGE ONT Utama (problem 14.26.27, terkirim 14.26.30), #546 AVERAGE Mikrotik Utama (14.26.36, terkirim 14.26.37), #547 AVERAGE ONT Utama (14.32.27, terkirim 14.32.30), #548 HIGH Kopegtel Web (14.32.28, terkirim 14.32.30), dan #549 AVERAGE Mikrotik Utama (14.32.33, terkirim 14.32.35). Baris 14.26.27 "Masalah: Kopegtel Web: latensi 489 ms" adalah baris ketiga template `Pilot - alert high` (ID 2) yang memuat `Masalah: {pesan}`; problem #544 (`high_latency`, average) memiliki pesan yang sama dan alarmnya terkirim 14.26.30. Tidak ada format pendek terpisah. Alarm #540-#543 terkirim 14.09-14.13 dan ada satu uji kanal pukul 13.22.46. Semua alarm produksi di luar 141 alarm snapshot.
- **Jendela re-notifikasi rc.2:** aktif sejak restart 15 Desember 15.37.25 WIB. Pengamatan database live sampai 17 Desember 2026 pukul 09.59 WIB: 0 baris `skipped`; 16 Desember 09.54.49-57 tiga alarm `device_down` gagal karena `URLError` (#550-#552; log `logs/nms-serve-20261216-091528.err.log`), status `failed` tidak dihitung sebagai kiriman sukses; 16 Desember 13.09.42 #553, 13.58.53 #554, dan 15.38.37 #555 (Kopegtel Web, `device_down`) terkirim. Jarak #553-#554 49,2 menit dan #554-#555 99,7 menit, sehingga kedua jarak melewati jendela 15 menit. Tidak ada pasangan perangkat+jenis sama yang terkirim dalam 15 menit setelah aktivasi. Replay 150 kiriman produksi (137 snapshot + 10 pada 15 Desember + 3 pada 16 Desember) menunjukkan 37 kiriman (24,7%) akan tertahan; contoh #545/#547 dan #546/#549 berjarak 6,0 menit. Replay adalah penghitungan ulang data historis, bukan pengamatan live. Pemantauan otomatis read-only berjalan setiap 30 menit sampai 23 Desember 2026 17.00 WIB (automation `aut_27e131b500016R40pF8rHxt9Df`).
- **Episode 7 Desember:** problem #338-#340 (episode 67) mulai 10.32.31-10.32.58 dan selesai 11.06.29-11.06.38. Ketiga perangkat masing-masing mencatat 34 cek offline; transisi online ke offline dalam 28 detik, offline ke online dalam 9 detik; admin mengakui ketiganya 11.04.13-11.04.17. Pola konsisten dengan gangguan jalur bersama, tetapi penyebab belum dikonfirmasi Tim IT.
- **Paket konfirmasi dan human gate:** `laporan/konfirmasi-tim-it-20261216.md` memuat 12 alarm contoh, episode 7 Desember, dan rujukan 74 episode tiga perangkat di `laporan/lampiran/episode-5menit-20261215.csv`. Human gate dibuka dengan 28 blok; status `awaiting-review`, 0 dari 5 ronde. Halaman review di `C:\Users\sandi\AppData\Local\Temp\opencode\konfirmasi-tim-it-20261216.html`; sidecar di `C:\Users\sandi\AppData\Local\Temp\opencode\konfirmasi-tim-it-20261216.review.md`.
- **Berkas:** `laporan/` dipulihkan dari HEAD; perubahan pada `docs/LAPORAN-DAMPAK.md`, `laporan/STATUS-PENGERJAAN.md`, `laporan/konfirmasi-tim-it-20261216.md`, `laporan/lampiran/episode-5menit-20261215.csv`, dan `laporan/lampiran/replay-renotifikasi-20261216.csv`; arsip snapshot dan SHA-256 tidak diubah.
- **Belum terverifikasi:** efektivitas live jendela re-notifikasi pada alarm berulang dalam 15 menit (replay 37 dari 150; 0 `skipped` live); rincian penilaian Tim IT per problem; konfirmasi spesifik episode 7 Desember dan 74 episode tiga perangkat; foto dan data administratif lampiran.
- **Langkah berikutnya:** isi `laporan/konfirmasi-tim-it-20261216.md` bersama Tim IT; pemantauan otomatis setiap 30 menit akan mencatat baris `skipped` pertama. Setelah reviewer bernama mengisi, jalankan `human_gate.py collect` lalu `close` pada paket tersebut.
- **File kesinambungan:** `laporan/STATUS-PENGERJAAN.md` dan `docs/LAPORAN-DAMPAK.md`.

## Finalisasi laporan, batasan, dan serah terima (17 Desember 2026)

- **Selesai:** `docs/LAPORAN-DAMPAK.md` ditandai final untuk cutoff snapshot 15 Desember 2026; batasan bukti dan konfirmasi ditambahkan di bagian 6.3; `laporan/README.md` dibuat sebagai pintu masuk serah terima; `README.md` akar repo diberi rujukan ke laporan dan README serah terima; status pengamatan live diperbarui ke 17 Desember 2026 pukul 09.59 WIB.
- **Bukti utama:** database live read-only 17 Desember 2026 pukul 09.59 WIB: `action_log` terakhir #180 (16 Desember 2026 pukul 15.38.37 WIB), 0 baris `skipped`, 0 problem setelah #555, 13 alarm terkirim dan 3 kegagalan pasca-cutoff; human gate `awaiting-review` dengan 0 dari 5 ronde dan tanpa sidecar; otomasi `aut_27e131b500016R40pF8rHxt9Df` aktif (3 run, berikutnya 17 Desember 2026 pukul 10.28.30 WIB, berakhir 23 Desember 2026 pukul 17.00 WIB); checksum 6 berkas snapshot, hash zip `8572a80d...3e11`, dan `alarm.csv` 142 baris dengan kolom `berguna` kosong tidak berubah.
- **Belum terverifikasi:** penilaian Tim IT per problem dan identitas reviewer; konfirmasi episode 7 Desember dan 74 episode tiga perangkat; efektivitas live jendela re-notifikasi (0 `skipped`); foto dan data administratif lampiran.
- **Langkah berikutnya:** isi `laporan/konfirmasi-tim-it-20261216.md`, lalu jalankan human gate `collect` dan `close`; pantau log `renotify-observation.jsonl` untuk baris `skipped` pertama; perbarui laporan hanya berdasarkan bukti baru dan verifikasi ulang sebelum commit.
- **File kesinambungan:** `laporan/README.md` dan `laporan/STATUS-PENGERJAAN.md`.


## Rollout UI Calm Obsidian Telemetry v2 (18 Desember 2026)

- **Selesai:** redesign UI seluruh halaman operasional memakai token v2: shell + dasbor (`dashboard.html`), Pemantauan (`monitoring.html`, `assets/css/topology.css`), batch 1 (`events.html`, `services.html`), batch 2 (`alerts.html`, `inventory.html`), batch 3 (`administration.html`, `data-collection.html`, `users.html`, `profile.html`), batch 4 (`fiber.html`, `mikrotik.html`, `traffic.html`, `reports.html`), dan batch 5 (`index.html`, `ganti-password.html` via `assets/css/login.css`). `DESIGN.md` diperbarui sesuai implementasi v2.
- **Bukti utama:** screenshot desktop 1440x1000 dan mobile 500x1000 terang/gelap untuk seluruh batch di `C:\Users\sandi\AppData\Local\Temp\opencode\ui-verify\` (mock server port 8791, bukan backend produksi); dialog detail port/link fiber melebar penuh setelah `viewBox` 640x190; tabel link 10 kolom muat tanpa terpotong; 0 atribut `style=` di HTML statis; `git diff --check` bersih; `dashboard.css?v=53` di 14 halaman, `login.css?v=15` di 2 halaman, `tokens.css?v=5` di 16 halaman.
- **Belum terverifikasi:** perubahan UI belum di-commit/di-push; berkas noise `=` (salah redirect grep) dan lima berkas `laporan/` bukan bagian rollout tidak di-stage; verifikasi visual memakai data mock, bukan data produksi.
- **Langkah berikutnya:** tinjau perubahan UI lalu commit hanya berkas rollout (tanpa lima berkas noise `laporan/` dan tanpa file `=`) bila diminta; status laporan dampak tetap seperti bagian sebelumnya (commit `7adc58d`, belum di-push).
- **File kesinambungan:** `DESIGN.md`, `assets/css/tokens.css`, `assets/css/dashboard.css`, `assets/css/login.css`, dan `laporan/STATUS-PENGERJAAN.md`.


## Audit Infrastruktur Ringan (18 Desember 2026)

- **Selesai:** audit read-only kondisi infrastruktur NMS tanpa Docker/VM (host Windows, dua venv, proses live, listener, endpoint, autostart Startup folder, log, backup, storage, dependensi, kesiapan CI/CD) dan penulisan laporan baru `laporan/audit-infrastruktur-ringan-20261218.md` dengan 8 bagian yang diminta beserta lampiran sumber bukti. Tidak ada kode, konfigurasi, database, atau deployment yang diubah.
- **Bukti utama:** cutoff 18 Desember 2026 pukul 13.43 WIB; `HEAD` `bcc15ac`; `/healthz` 200 `{"status":"ok"}`, `/` 200, `/api/me` 401; listener hanya `127.0.0.1:5000` PID 5876 pada venv eksternal `kopegtel-venv`; proses inti ~96 MB working set, sampel CPU server ~3,44% satu inti; RAM total 3.919 MB dengan sisa ~398–650 MB; drive C: sisa ~9,5–10,1 GB; log 18 Des 37 WARNING (19 `run_check` skipped, 14 poll >60 detik, 4 Telegram `URLError`) dan 0 ERROR/CRITICAL; backup 14 berkas reguler (~603,9 MB) + 4 DB non-reguler (~17,1 MB) + 58 sidecar (~0,9 MB); smoke test audit 7 pytest lulus (DB sementara) dan 5 tes Node lulus; `.github` tidak ada.
- **Belum terverifikasi:** penyebab poller melewati interval/`run_check` skipped; dampak tiap alarm Telegram yang gagal dan validasi Tim IT; uji restore backup serta salinan off-disk; isi `.env`/konfigurasi HTTPS, admin password, `ALLOWED_NETWORKS`; regression penuh pada `HEAD` `bcc15ac` (bukti terakhir 15 Des 2026: 543 passed, 2 warnings, tidak dijalankan ulang); audit kerentanan dependensi ulang. Dua run pytest audit menambah 6 baris INFO ke `logs/nms.log` karena logging tes belum terisolasi (database live tidak tersentuh).
- **Langkah berikutnya:** menunggu persetujuan pengguna untuk tahap implementasi, dimulai dari isolasi log tes + pin `pytest-xdist` + workflow CI GitHub Actions (GitHub-hosted, tanpa Docker), disusul diagnosis poller/Telegram dan service boot-time.
- **File kesinambungan:** `laporan/audit-infrastruktur-ringan-20261218.md` dan `laporan/STATUS-PENGERJAAN.md`.

## Implementasi R7 — isolasi log tes, pin dependensi uji, dan CI tanpa Docker (18 Desember 2026)

- **Selesai:** (1) `tests/conftest.py` mengarahkan `config.LOGS_DIR` ke direktori sementara sebelum `app` diimpor, sehingga `setup_logging()` tidak menulis ke `logs/nms.log`; (2) `requirements-test.txt` mempin `pytest-xdist==3.8.0` dan `execnet==2.1.2`; (3) `.github/workflows/ci.yml` dibuat dengan job `test` (Ubuntu, seluruh pytest + uji Node), `windows-smoke` (smoke pytest + validasi sintaks PowerShell), dan `audit` (`pip-audit` terjadwal/manual), semuanya memakai GitHub-hosted runner tanpa Docker; (4) tes regresi `tests/test_log_isolation.py` ditambahkan; (5) README dan header laporan audit diberi catatan pasca-audit. Tidak ada perubahan pada proses live, `.env`, database, backup, atau kode produksi.
- **Bukti utama:** `.venv` Windows: `pytest tests/test_healthz.py tests/test_requirements.py tests/test_log_isolation.py -q -p no:cacheprovider` → 8 passed dalam 1,44 detik; `node --test tests/js/fiber_projection.test.js` → 5 pass, 0 fail; `pip check` → bersih; `logs/nms.log` tidak berubah selama tes (length 546.100 byte, mtime UTC 2026-12-18T06:42:48.2517317Z, jumlah file logs tetap 38); parser PowerShell `tools/nms-autostart.ps1` → 0 error; YAML workflow terbaca dengan 3 job; `git diff --check` bersih.
- **Belum terverifikasi:** workflow GitHub Actions belum dijalankan di GitHub karena perubahan belum di-commit/di-push (jangan push tanpa instruksi); eksekusi penuh suite di runner Ubuntu belum teruji dari host ini; diagnosis poller/Telegram, uji restore backup, konversi service boot-time (NSSM/systemd), dan verifikasi keamanan `.env`/HTTPS tetap belum dilakukan.
- **Langkah berikutnya:** tinjau diff implementasi R7, commit/push bila disetujui agar workflow CI berjalan sekali, lalu jadwalkan maintenance window terpisah untuk diagnosis poller/Telegram, uji restore, dan penetapan service boot-time.
- **File kesinambungan:** `tests/conftest.py`, `tests/test_log_isolation.py`, `requirements-test.txt`, `.github/workflows/ci.yml`, `README.md`, `laporan/audit-infrastruktur-ringan-20261218.md`, dan `laporan/STATUS-PENGERJAAN.md`.
