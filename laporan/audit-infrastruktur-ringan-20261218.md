# Laporan Audit Infrastruktur Ringan NMS Kopegtel

| Atribut | Keterangan |
| --- | --- |
| Tanggal audit / cutoff data | 18 Desember 2026, pukul 13.43 WIB (Asia/Jakarta, UTC+7) |
| Lokasi proyek | `F:\Tugas Kuliah\Magang\kopegtel` |
| Branch / HEAD saat audit | `main` / `bcc15ac` (18 Desember 2026 11.17.58 WIB) |
| Sifat audit | Read-only terhadap layanan live; tanpa Docker, Podman, Kubernetes, WSL2, atau VM; tanpa perubahan kode, konfigurasi, atau database produksi |
| Perubahan berkas | Hanya laporan ini dan penambahan bagian pada `laporan/STATUS-PENGERJAAN.md` |
| Dasar kebijakan | `CLAUDE.md` (protokol kebenaran, larangan membaca `.env`/database/backup secara langsung, larangan commit/push tanpa instruksi) |

> **Catatan efek samping pengujian.** Smoke test audit memakai database sementara dan tidak menyentuh basis data produksi. Namun, `tests/conftest.py` belum mengisolasi lokasi log, sementara `backend/config.py` (`setup_logging`) menulis ke `logs/nms.log` tetap. Akibatnya, sekitar 6 baris log bertanda `INFO [nms.app]` pada pukul 13.41.57–13.42.48 WIB berasal dari smoke test audit, bukan kejadian layanan live. Tidak ada baris `ERROR` atau `CRITICAL` yang ditambahkan oleh pengujian tersebut. Temuan ini dicatat pada §3.6.

> **Pembaruan pasca-audit (18 Desember 2026, setelah cutoff 13.43 WIB).** Rekomendasi R7 sudah diimplementasikan: lokasi log pengujian diisolasi ke direktori sementara, `pytest-xdist==3.8.0` dan `execnet==2.1.2` dipin di `requirements-test.txt`, dan workflow CI tanpa Docker dibuat di `.github/workflows/ci.yml` (GitHub-hosted runner). Isi laporan ini tetap merupakan snapshot kondisi sampai cutoff audit; status implementasi terkini dicatat di `laporan/STATUS-PENGERJAAN.md`.

---

## Ringkasan Eksekutif

NMS Kopegtel saat ini berjalan **secara native tanpa Docker** dengan Python 3.13.17, Waitress, Flask, APScheduler, dan SQLite WAL. Proses server hanya menggunakan sekitar **73,8 MB** working set dan mendengarkan hanya di `127.0.0.1:5000`. Pemeriksaan HTTP pada 18 Desember 2026 menunjukkan `/healthz` mengembalikan **200 `{"status":"ok"}`**, halaman `/` mengembalikan 200, dan `/api/me` tanpa sesi mengembalikan 401. Supervisor PowerShell native berjalan di bawah shortcut folder Startup dan mencatat keberhasilan start layanan pukul 01.41, 11.05, dan 13.18 WIB.

Fondasi ringan ini layak dipertahankan. Namun, host audit adalah laptop Windows 10 dengan RAM 3.919 MB, RAM bebas sekitar 400–650 MB, prosesor Celeron N4000 2 core/2 thread, serta ruang bebas drive C sekitar 9,5–10,1 GB. Pada 18 Desember 2026 sampai cutoff, `logs/nms.log` mencatat **37 WARNING, 0 ERROR/CRITICAL**, terdiri atas 19 kali job `run_check` terlewat karena instance sebelumnya masih berjalan, 14 kali polling perangkat melewati interval 60 detik (maksimum teramati 205,807 detik), dan 4 kali kegagalan pengiriman Telegram (`URLError`).

Kesimpulan kesiapan: **cocok untuk pilot terbatas di satu host dengan pengawasan, belum siap untuk produksi penuh**. Prasyarat minimum sebelum produksi adalah penanganan beban polling dan pengiriman alert, verifikasi restore/backup di luar disk yang sama, penetapan satu lingkungan runtime serta mekanisme service yang tidak bergantung login pengguna, penerapan CI di runner GitHub-hosted, dan verifikasi konfigurasi keamanan tanpa membaca atau mencetak rahasia.

---

## 1. Kondisi Infrastruktur

### 1.1 Host dan sumber daya

| Komponen | Kondisi terverifikasi |
| --- | --- |
| Sistem operasi | Windows 10 Home Single Language, versi 10.0.19045 |
| Prosesor | Intel Celeron N4000, 2 core/2 thread, 1,10 GHz |
| RAM | Total 3.919 MB; bebas sekitar 400–650 MB selama audit (650 MB pada 13.43.18 WIB) |
| Drive C: | Total 146,5 GB; bebas sekitar 9,5–10,1 GB (10,1 GB pada 13.43 WIB) |
| Drive D: | Total 25 GB; bebas 5,8 GB |
| Drive F: (lokasi proyek) | Total 293 GB; bebas 215,2 GB |
| Docker/WSL | Tidak ditemukan proses Docker yang berjalan; layanan `wslservice` bawaan Windows ada, sedangkan distro WSL tercatat `Stopped` pada pemeriksaan audit |

Penggunaan RAM host juga dipengaruhi proses lain yang bukan bagian NMS. Pada snapshot audit terlihat antara lain `opencode-cli` (±576 MB gabungan beberapa proses), Brave multi-proses (±480 MB), `MsMpEng` (±228 MB), Cloudflare WARP (±108 MB), `opencode-desktop` (±93 MB), dan `openhop_4` (±70 MB). Angka tersebut berfluktuasi dan hanya menunjukkan bahwa ruang RAM 4 GB memang dipakai bersama.

### 1.2 Proses layanan live

| PID | Proses | Peran | Ukuran / status |
| --- | --- | --- | --- |
| 7080 | `powershell.exe` | Supervisor `tools/nms-autostart.ps1` | ±20,3 MB working set; mulai 13.16.51 WIB; ±0% CPU pada sampel 5 detik |
| 616 | `python.exe` | Proses induk/launcher | ±2,3 MB working set; mulai 13.18.09 WIB; ±0% CPU pada sampel |
| 5876 | `python.exe` | Server Waitress/Flask NMS | ±72,8–73,8 MB working set, ±63,9 MB private, 21–23 thread, 306 handle; mulai 13.18.10 WIB; ±3,44% ekuivalen satu inti pada sampel 5 detik |

Perintah server yang teramati: `F:\Tugas Kuliah\Magang\kopegtel-venv\Scripts\python.exe backend/serve.py --port 5000`.

| Pemeriksaan | Hasil audit |
| --- | --- |
| Port mendengarkan | Hanya TCP `127.0.0.1:5000` oleh PID 5876 |
| UDP ingest (514/5514/162/1162/2055/4739/6343) | Tidak teramati pada pemeriksaan ini; belum dapat disimpulkan apakah fitur ingest memang dinonaktifkan |
| `GET /healthz` | HTTP 200, `{"status":"ok"}`, 16 byte |
| `GET /` | HTTP 200, HTML 9.616 byte |
| `GET /api/me` tanpa sesi | HTTP 401 |
| Latensi loopback `/healthz` | Sampel pertama 378 ms (cold), sampel berikutnya 4–69 ms; bukan uji beban |

`/healthz` di `backend/app.py` hanya mengembalikan 200 jika koneksi baca database berhasil dan heartbeat poller masih segar. Perilaku ini juga diuji oleh `tests/test_healthz.py`.

### 1.3 Autostart dan ketahanan proses

- Shortcut `NMS-Kopegtel.lnk` ada di folder Startup pengguna `sandi`: `C:\Users\sandi\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\NMS-Kopegtel.lnk`.
- Target shortcut: `powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "F:\Tugas Kuliah\Magang\kopegtel\tools\nms-autostart.ps1"`, dengan working directory repositori.
- Supervisor memakai mutex `Local\NMS-Kopegtel-Supervisor`, memeriksa port agar tidak ada instance ganda, memeriksa `/healthz`, melakukan ping ke target `192.168.30.1` sebelum menyalakan NMS, menyalakan ulang proses yang keluar dengan interval pemeriksaan 30 detik, dan memakai venv eksternal yang sama dengan proses live.
- Log supervisor: `logs/nms-autostart.log`, rotasi 1 MB. Output per proses server: `logs/nms-serve-*.out.log` dan `*.err.log`, dengan 20 berkas terbaru disimpan.
- Catatan `logs/nms-autostart.log` menunjukkan NMS dinyalakan pukul 01.41, 11.05, dan 13.18 WIB pada 18 Desember 2026 dan sehat setelah start.
- Keterbatasan mekanisme ini: shortcut Startup berjalan setelah pengguna login. Jika laptop mati, sleep, atau pengguna logout, layanan tidak berjalan sampai sesi pengguna dimulai kembali. README juga memperingatkan supervisor tidak menghentikan NMS yang sudah berjalan saat laptop berpindah jaringan, sehingga perangkat dapat tercatat offline palsu.

### 1.4 Penyimpanan, backup, dan log

| Komponen | Ukuran / jumlah | Catatan |
| --- | --- | --- |
| `backups/` | ±621,9 MB, 76 berkas | 14 backup reguler ±603,9 MB; 4 DB non-reguler ±17,1 MB; 58 sidecar `-shm`/`-wal` ±0,9 MB |
| `.venv` di repo | 321,1 MB, 9.690 berkas | Berisi dependensi pengembangan/pengujian; tidak dipakai proses live |
| Venv eksternal `kopegtel-venv` | 321,1 MB, 9.690 berkas | Dipakai proses live; Python 3.13.17; `pip check` bersih |
| `backend/` | 62,9 MB | Termasuk `backend/nms.db` 55,9 MB dan WAL 4,9 MB (ukuran berkas tidak dibaca isinya) |
| `.git` | 30,6 MB | Branch `main`, HEAD `bcc15ac` |
| `laporan/` | 18,0 MB | Artefak laporan sebelumnya |
| `tests/` | 2,1 MB | Puluhan berkas uji pytest dan uji JS |
| `logs/` | 2,9 MB, 64 berkas | `logs/nms.log` 532,7 KB pada cutoff |
| `assets/` / `docs/` | 0,9 MB / 0,4 MB | Aset UI dan dokumentasi teknis |

Detail backup:

- Backup dibuat melalui SQLite online backup API (`backend/dbbackup.py`, `run_backup`), diverifikasi dengan `PRAGMA integrity_check`, dan berkas dihapus bila pemeriksaan gagal. Izin berkas `0600` dicoba diatur; di Windows, kegagalan `chmod` tidak menggagalkan backup.
- Pola nama backup reguler `^nms-(\d{8})-(\d{6})\.db$`, dengan `DEFAULT_KEEP = 14` dan batas pengaturan 1–365. Retensi hanya berlaku untuk berkas yang cocok dengan pola tersebut (`prune_backups`).
- README menyebut backup online otomatis harian pukul 02.45 waktu aplikasi; job poller juga mencakup retensi 02.30 dan housekeeping 02.35. Backup reguler tertua yang ada adalah `nms-20261214-020106.db`; terbaru `nms-20261218-061901.db` (waktu berkas 13.19 WIB).
- Nama berkas memakai stempel UTC (`datetime.now(timezone.utc)`), sedangkan log layanan memakai waktu lokal WIB. Contoh: `nms-20261218-061901.db` tercatat di log pukul 13.19.12 WIB. Ini membingungkan saat memilih berkas restore.
- Berkas lama non-reguler tidak tersentuh retensi, yaitu `nms-pre-migrasi-20261112-232015.db`, `nms-pre-migrasi-data-20261112-232920.db`, `nms-pre-m11-20261116-140135.db`, dan `network_backup_2026-11-18.db`. Terdapat pula 58 sidecar `-shm`/`-wal`.
- Backup berada di drive F: yang sama dengan aplikasi dan database, sehingga belum ada bukti salinan di luar disk tersebut. `ENCRYPTION_KEY` secara desain tidak disimpan di dalam backup (README bagian Backup & restore).
- Backup baru pada 18 Desember tercatat pukul 01.42, 11.06, dan 13.19 WIB, bertepatan dengan waktu start/restart layanan. Ini mengindikasikan backup yang terlewat mengejar jadwal saat layanan start, tetapi mekanisme persisnya belum ditelusuri.

Log:

- `logs/nms.log` memakai rotasi 5 × 10 MB (`backend/config.py`, `setup_logging`). Isi log diredaksi oleh `RedactingFormatter` untuk pola rahasia.
- Baris bertanggal 18 Desember 2026 sampai cutoff: 56 baris, 37 WARNING, 0 ERROR/CRITICAL. Rincian WARNING: 19 `skipped: maximum number of running instances reached` pada job `run_check` (11.10.21–13.30.52 WIB), 14 `Poll perangkat ... melewati interval 60 detik` (11.10.29–13.31.05 WIB; perangkat ID 6, 8, 9; maksimum 205,807 detik), dan 4 `Gagal menghubungi Telegram (URLError)` (11.10 dua kali, 12.34 dua kali).
- Peringatan Telegram `URLError` juga tercatat pada 16 dan 17 Desember 2026 di `logs/nms.log`.
- Terdapat entri `ERROR`/`CRITICAL` lama dari 15 Desember 2026 di `logs/nms.log` yang terkait sesi pengujian/simulasi/lease sebelumnya; entri tersebut bukan kondisi 18 Desember dan tidak dijadikan dasar temuan audit ini.

---

## 2. Teknologi

### 2.1 Stack runtime dan pendukung

| Lapisan | Teknologi / versi | Bukti |
| --- | --- | --- |
| Bahasa | Python 3.13.17 | Venv live dan uji (`kopegtel-venv`, `.venv`) |
| Web server | Waitress 3.0.2, default `HOST=127.0.0.1`, `PORT` env default 5500, `WAITRESS_THREADS` default 8 | `backend/serve.py`, runtime `--port 5000` |
| Framework | Flask 3.1.3; blueprint route di `backend/routes/` | `requirements.lock`, struktur kode |
| Penjadwal | APScheduler 3.11.3; interval polling default 60 detik, minimum 10 detik; 8 worker default (`POLL_MAX_WORKERS`) | `backend/poller.py`, log start "8 worker" |
| Basis data | SQLite mode WAL; backup online via SQLite backup API | `backend/db/`, `backend/dbbackup.py` |
| Pemantauan | ping, SNMP (pysnmp 7.1.32), MikroTik API (librouteros 4.2.2), event/problem, alert, fiber, Flow (netflow 0.12.2), metrik Prometheus (`prometheus_client` 0.26.0) | `backend/`, `requirements.lock` |
| Keamanan/kriptografi | cryptography 50.0.2, paramiko 5.1.0; validasi konfigurasi fail-fast dan redaksi log | `backend/config.py`, `requirements.lock` |
| Dependensi runtime | 25 paket terpin di `requirements.lock` | `requirements.lock`; `pip check` bersih di venv eksternal |
| Dependensi uji | pytest 9.2.0, pytest-xdist `>=3.0` (belum terpin), psutil 7.2.2, pip-audit 2.10.1 | `requirements-test.txt` |
| Uji JavaScript | Node.js v24.20.0, `node:test` | `tests/js/fiber_projection.test.js` |
| Deployment native | Venv, entrypoint `backend/serve.py`, Startup folder + supervisor PowerShell; opsi NSSM, systemd, reverse proxy Caddy/nginx, firewall | `README.md`, `tools/nms-autostart.ps1` |

### 2.2 Bukti pengujian yang tersedia

| Waktu | Jenis bukti | Hasil | Status untuk audit |
| --- | --- | --- | --- |
| 18 Desember 2026 (audit ini) | `pytest tests/test_healthz.py tests/test_requirements.py -q -p no:cacheprovider` memakai DB sementara | 7 passed dalam 3,92 detik | Hasil baru audit ini |
| 18 Desember 2026 (audit ini) | `node --test tests/js/fiber_projection.test.js` | 5 pass, 0 fail, ±617 ms | Hasil baru audit ini |
| 18 Desember 2026 (audit ini) | HTTP live `/healthz`, `/`, `/api/me` | 200, 200, 401 | Hasil baru audit ini |
| 15 Desember 2026 | `logs/verify-2026-12-15-final-rc2.log` | 543 passed, 2 warnings dalam 340,64 detik (5 menit 40 detik) | Bukti lama; suite penuh tidak dijalankan ulang pada audit ini |
| 14–15 Desember 2026 | Catatan `laporan/STATUS-PENGERJAAN.md` | `pip-audit` tanpa kerentanan | Bukti lama; tidak dijalankan ulang pada audit ini |
| — | Uji beban/`tools/loadtest.py` | Tidak dijalankan | Sengaja dilewati agar tidak mengganggu layanan live |

`tests/conftest.py` memakai database sementara melalui `DATABASE_PATH` dan fixture `fresh_db`, sehingga tidak membuka `backend/nms.db` produksi. Namun, lokasi log tidak diisolasi (lihat §3.6).

---

## 3. Permasalahan

### 3.1 Headroom sumber daya host sangat tipis (Tinggi)

- **Fakta:** total RAM 3.919 MB dengan sisa 400–650 MB selama pengamatan; prosesor 2 core/2 thread; banyak aplikasi lain di host yang memakai ratusan MB. Server NMS sendiri relatif ringan (±74 MB).
- **Dampak:** kompetisi CPU, RAM, dan I/O dapat memperlambat polling, pengujian, atau respons UI, serta meningkatkan risiko swap dan kegagalan proses lain. Hal ini sejalan dengan peringatan polling yang muncul pada jam kerja.
- **Status:** terukur pada audit; hubungan sebab-akibat langsung antara aplikasi lain dan keterlambatan polling **belum terverifikasi**.

### 3.2 Polling melewati interval dan `run_check` terlewat (Tinggi)

- **Fakta:** `logs/nms.log` pada 18 Desember 2026 sampai cutoff mencatat 19 WARNING `Execution of job "run_check" ... skipped: maximum number of running instances reached` dan 14 WARNING polling perangkat melewati interval 60 detik. Contoh: perangkat 6 selama 205,807 detik (12.36.46) dan 130,945 detik (12.46.32); perangkat 9 selama 96,520 detik (12.34.57). Sumber: `backend/poller.py` (`run_check`, log "Poll perangkat ... melewati interval").
- **Dampak:** jadwal evaluasi problem/alert dapat tertunda atau terlewat, sehingga kesegaran data dan waktu deteksi menurun. Tidak ditemukan ERROR/CRITICAL pada hari yang sama sampai cutoff.
- **Status:** gejala terverifikasi; akar masalah (perangkat lambat merespons, timeout jaringan, antrean worker, atau beban host) **belum terverifikasi**.

### 3.3 Kegagalan pengiriman notifikasi Telegram (Tinggi untuk keandalan alert)

- **Fakta:** empat WARNING `Gagal menghubungi Telegram (URLError)` pada 18 Desember 2026 (11.10.06, 11.10.30, 12.34.46 dua kali), dan peringatan serupa pada 16–17 Desember 2026. README bagian Troubleshooting menyebut kemungkinan jaringan memfilter `api.telegram.org`; aplikasi memakai TLS 1.2 dan menyarankan izin jaringan atau SMTP internal.
- **Dampak:** alert dapat tidak terkirim atau tertunda. Jumlah dan jenis alert yang gagal belum tercatat terpisah pada audit ini.
- **Status:** gejala terverifikasi; penyebab jaringan dan daftar alert terdampak **belum terverifikasi**; memerlukan konfirmasi Tim IT.

### 3.4 Autostart bergantung sesi login pengguna (Sedang–Tinggi)

- **Fakta:** proses berjalan di bawah shortcut Startup milik pengguna. Mekanisme ini andal selama pengguna login dan laptop menyala, tetapi tidak berjalan sebelum login, setelah logout, saat sleep, atau saat listrik padam sampai sesi dimulai. README menyediakan opsi NSSM (admin) dan systemd (Linux), tetapi implementasi service tersebut tidak terlihat berjalan di host ini.
- **Dampak:** ketersediaan monitoring bergantung pada disiplin operasional pengguna dan kondisi laptop.
- **Status:** terverifikasi dari shortcut, proses, dan dokumentasi; belum ada service level yang menjamin layanan hidup sebelum login.

### 3.5 Dua lingkungan virtual dan ketidaksesuaian dengan dokumentasi (Sedang)

- **Fakta:** proses live memakai venv eksternal `F:\Tugas Kuliah\Magang\kopegtel-venv` dan argumen `--port 5000`. Di repositori juga ada `.venv` berisi dependensi uji. README mencontohkan `.venv` proyek dan port default 5500. Kesamaan paket antara kedua venv belum diverifikasi; hanya venv eksternal yang dicek `pip check` bersih.
- **Dampak:** risiko pembaruan dependensi dilakukan di venv yang salah, salah port saat troubleshooting, dan dokumentasi tidak menggambarkan runtime aktual.
- **Status:** fakta runtime dan dokumentasi terverifikasi; kesamaan isi kedua venv **belum terverifikasi**.

### 3.6 Belum ada CI, dependensi uji belum terpin, dan isolasi log pengujian bocor (Sedang)

- **Fakta:** tidak ada direktori `.github` di repositori, sehingga semua pengujian berjalan manual di host live. `requirements-test.txt` mencantumkan `pytest-xdist>=3.0` tanpa versi pasti. `backend/config.py` menulis log ke `logs/nms.log` dengan path tetap, sedangkan `tests/conftest.py` hanya mengisolasi `DATABASE_PATH`; sebagai akibatnya smoke test audit menambahkan 6 baris `INFO [nms.app]` ke log live pada 13.41.57–13.42.48 WIB.
- **Dampak:** regresi tidak tertangkap otomatis; menjalankan suite di host live mengganggu resource dan mencemari log operasional; versi dependensi uji dapat berubah antarjalankan.
- **Status:** terverifikasi dari struktur repo, isi `conftest.py`, `config.py`, dan log audit.

### 3.7 Backup sudah berjalan, tetapi belum memenuhi ketahanan produksi (Sedang)

- **Fakta:** backup online 14 salinan reguler (±603,9 MB) ada, retensi 14 bekerja untuk pola reguler, dan integritas diverifikasi oleh kode. Namun seluruh backup berada di drive F: yang sama dengan aplikasi/DB; tidak ada bukti salinan off-disk/offsite. Restore tidak diuji pada audit ini. Terdapat 4 DB lama/pre-migrasi dan 58 sidecar yang tidak dibersihkan retensi. Nama berkas UTC berbeda dari log WIB. Backup bergantung pada layanan yang berjalan; backup 18 Desember terbentuk bertepatan dengan start layanan.
- **Dampak:** kehilangan drive F: berpotensi menghilangkan database dan seluruh salinannya; restore yang tidak teruji berisiko gagal saat dibutuhkan; salah memilih berkas backup dapat terjadi karena perbedaan zona waktu; tanpa layanan hidup, jadwal backup tidak berjalan.
- **Status:** mekanisme backup dan retensi terverifikasi; restore, keandalan jadwal saat layanan mati, dan salinan off-disk **belum terverifikasi**.

### 3.8 Verifikasi keamanan dan paparan jaringan belum lengkap (Sedang, sebagian belum terverifikasi)

- **Fakta:** server hanya mendengarkan di `127.0.0.1:5000` (baik), konfigurasi gagal-cepat dan redaksi log tersedia di `backend/config.py`, serta `.env` ada tanpa dibaca sesuai kebijakan. Namun nilai `COOKIE_SECURE`, `HSTS_ENABLED`, `TRUSTED_PROXIES`, `ALLOWED_NETWORKS`, status penggantian password admin, dan pemisahan `ENCRYPTION_KEY` dari backup belum diverifikasi. Keberadaan reverse proxy HTTPS/firewall aktif juga belum diverifikasi.
- **Dampak:** jika suatu saat UI dibuka ke LAN tanpa proxy TLS dan flag keamanan yang benar, kredensial/sesi berisiko; tanpa pembatasan jaringan, permukaan serangan bertambah. Untuk pemakaian lokal loopback saat ini risikonya lebih terbatas.
- **Status:** bind loopback terverifikasi; sisa konfigurasi keamanan **belum terverifikasi**.

### 3.9 Ruang disk sistem operasi terbatas (Rendah–Sedang)

- **Fakta:** drive C: bebas 9,5–10,1 GB; drive D: bebas 5,8 GB; proyek dan backup berada di F: dengan 215,2 GB bebas.
- **Dampak:** pembaruan Windows, log sistem, atau aplikasi lain di C: dapat kekurangan ruang; tidak langsung memengaruhi data NMS di F:, tetapi memengaruhi kesehatan host.
- **Status:** terukur pada audit.

### Hal yang sudah baik (dipertahankan)

- Arsitektur ringan berjalan nyata tanpa Docker; server hanya ±74 MB working set dan satu listener loopback.
- `/healthz` memeriksa database dan heartbeat poller, bukan sekadar status proses; smoke test terkait lulus.
- Supervisor memiliki mutex, pemeriksaan port, pemeriksaan gateway, restart otomatis, dan rotasi log.
- Backup online memakai SQLite backup API, memverifikasi `integrity_check`, dan menerapkan retensi 14 berkas reguler.
- Konfigurasi memakai validasi fail-fast, redaksi rahasia di log, dan dependensi runtime terpin dalam `requirements.lock`.
- README sudah mendokumentasikan instalasi Windows/Linux, service NSSM/systemd, Startup folder, reverse proxy, firewall, backup/restore, upgrade, troubleshooting, dan checklist keamanan.

---

## 4. Rekomendasi Optimasi

Seluruh rekomendasi berikut adalah **usulan yang belum diimplementasikan** dan memerlukan persetujuan sebelum ada perubahan kode, konfigurasi, atau layanan.

| ID | Prioritas | Rekomendasi | Dasar bukti / alasan | Risiko implementasi |
| --- | --- | --- | --- | --- |
| R1 | P1 | Kurangi kompetisi resource saat jam operasional: tutup/tunda aplikasi berat yang tidak perlu di laptop 4 GB, jadwalkan pekerjaan berat di luar jam monitoring, dan jangan jalankan full pytest/loadtest di host live. | RAM bebas 400–650 MB; 2 core/2 thread; polling melewati interval. | Rendah; murni kebijakan operasional. |
| R2 | P1 | Diagnosis keterlambatan polling sebelum mengubah parameter: catat durasi per perangkat (terutama ID 6, 8, 9), jenis pemeriksaan yang lambat, dan apakah terkait timeout jaringan. Setelah itu evaluasi interval polling atau batas worker (`POLL_MAX_WORKERS`) dalam maintenance window dengan pengujian regresi. | 19 `run_check` terlewat dan 14 polling >60 detik pada 18 Des 2026; akar masalah belum terverifikasi. | Sedang; perubahan interval/worker memengaruhi kesegaran data dan beban. Perlu persetujuan dan uji. |
| R3 | P1 | Selesaikan masalah pengiriman Telegram bersama Tim IT: minta izin `api.telegram.org:443` atau siapkan SMTP internal; lakukan uji kirim nyata dan pantau log pengiriman. | 4 `URLError` pada 18 Des 2026 dan peringatan 16–17 Des 2026; README menyebut kemungkinan filter jaringan. | Rendah–sedang; perubahan jaringan di luar kode. |
| R4 | P2 | Uji restore berkala di lingkungan terisolasi dengan basis data sementara; simpan salinan backup di media/disk lain secara terenkripsi; dokumentasikan konvensi nama UTC dan verifikasi hasil backup; setelah ada backup valid, bersihkan berkas pre-migrasi/sidecar lama dengan persetujuan. | Backup 14 berkas ±603,9 MB berada di drive F: yang sama; restore dan salinan off-disk belum terverifikasi; 4 DB lama + 58 sidecar tidak terprune. | Sedang; restore menyentuh data bila salah target. Lakukan hanya sesuai prosedur dan persetujuan. |
| R5 | P2 | Tetapkan satu venv produksi kanonis dan satu port resmi; selaraskan README serta shortcut/supervisor dengan kondisi aktual, atau migrasikan layanan ke venv repo bila disetujui. | Live memakai `kopegtel-venv` + `--port 5000`; README memakai `.venv` + default 5500; dua venv ada. | Rendah–sedang; perlu maintenance window saat mengganti venv/argumen. |
| R6 | P2 | Untuk ketersediaan lebih baik, pasang layanan native sebelum login: NSSM di Windows (dengan hak admin, sesuai README) atau systemd di Linux. Jika tetap memakai Startup folder, tetapkan kebijakan daya (tidak sleep saat operasional), pastikan pengguna login, dan dokumentasikan batasannya. | Saat ini layanan bergantung sesi login pengguna dan laptop menyala. | Sedang; pemasangan service memerlukan hak admin dan verifikasi rute/port/gateway. Jangan memasang tanpa persetujuan. |
| R7 | P2 | Terapkan CI di GitHub Actions dengan runner GitHub-hosted, pin `pytest-xdist`, dan isolasi lokasi log pengujian (misalnya direktori log sementara). | Belum ada `.github`; dependensi uji belum terpin; smoke test menulis ke `logs/nms.log`. | Rendah–sedang; perlu penyesuaian kecil pada konfigurasi log/uji dan verifikasi workflow di repo. |
| R8 | P2 | Verifikasi checklist keamanan tanpa mencetak nilai rahasia: pastikan `.env` tidak di-commit, password admin awal sudah diganti, `ENCRYPTION_KEY` tersimpan terpisah, bind tetap `127.0.0.1`, dan bila akses LAN diperlukan gunakan reverse proxy HTTPS + firewall + `COOKIE_SECURE=1`, `HSTS_ENABLED=1`, `TRUSTED_PROXIES=1`, serta `ALLOWED_NETWORKS` yang sesuai. | Nilai `.env` dan konfigurasi proxy belum terverifikasi; hanya loopback yang terverifikasi. | Rendah; verifikasi administratif. Jangan pernah menyalin rahasia ke laporan/chat/log. |
| R9 | P3 | Pantau ruang bebas C: dan kesehatan Windows; bersihkan berkas sementara/aplikasi tak terpakai secara manual dengan persetujuan. Jika cakupan pemantauan bertambah besar, pertimbangkan host dengan RAM/CPU lebih memadai. | C: bebas 9,5–10,1 GB; host 4 GB RAM/2 core. | Rendah–sedang; pembersihan disk dan penggantian hardware memerlukan persetujuan. |
| R10 | P3 | Tambahkan pemantauan ringan berbasis sumber daya yang sudah ada: ringkasan berkala WARNING/ERROR dari `logs/nms.log`, pemeriksaan `/healthz` terjadwal, dan pemanfaatan metrik Prometheus bila diperlukan. Hindari stack monitoring berat di host yang sama. | Log menunjukkan sinyal operasional penting (polling/Telegram) tetapi belum ada mekanisme notifikasi untuk operator. | Rendah; pastikan tidak menambah beban berarti. |

Urutan eksekusi yang disarankan bila disetujui: **R1 → R3 → R2 → R4 → R5 → R6 → R7 → R8 → R9/R10**, dengan R1 dan verifikasi jaringan Telegram sebagai tindakan cepat berdampak tinggi.

---

## 5. Strategi Deployment Tanpa Docker

### 5.1 Prinsip

- Tetap memakai **native runtime**: Python venv + Waitress + SQLite, tanpa container, orkestrator, atau VM.
- Satu host, satu instance NMS, satu proses penulis database.
- Jangan menjalankan pengujian penuh atau uji beban pada host yang sedang melayani pemantauan live.
- Rahasia dan data sensitif tidak boleh masuk repositori, laporan, artefak CI, atau log.

### 5.2 Opsi deployment

| Opsi | Cara kerja | Kelebihan | Keterbatasan | Rekomendasi |
| --- | --- | --- | --- | --- |
| A. Startup folder + supervisor (kondisi saat ini) | Shortcut Startup menjalankan `tools/nms-autostart.ps1`; supervisor menyalakan/mengawasi `backend/serve.py`. | Tidak perlu admin; sudah terbukti berjalan dan restart otomatis; mutex/cek port/cek gateway tersedia. | Baru berjalan setelah login pengguna; bergantung laptop menyala; bukan service sistem. | Pertahankan sementara untuk pilot dengan SOP daya/login dan pemantauan manual. |
| B. Windows service via NSSM | Pasang NSSM sesuai README: `nssm install NMS-Kopegtel <venv>\Scripts\python.exe backend\serve.py`, set `AppDirectory`, `Start SERVICE_AUTO_START`. | Berjalan sebelum login dan otomatis setelah reboot; pengelolaan service standar. | Perlu hak admin dan NSSM; harus memastikan port/venv/gateway benar; hentikan supervisor Startup agar tidak dobel. | Opsi utama bila hak admin tersedia dan ketersediaan sebelum login dibutuhkan. |
| C. Linux systemd | Unit `systemd` dengan `ExecStart=<venv>/bin/python backend/serve.py`, `Restart=on-failure`, `WorkingDirectory`. | Native, ringan, standar Linux, bisa dikelola `systemctl`. | Memerlukan host Linux dan penyiapan jaringan/backup terpisah. | Opsi bila layanan dipindah ke server Linux. |
| D. Windows Task Scheduler | Tugas native Windows dijadwalkan saat startup/logon dengan akun tertentu. | Tidak memasang layanan pihak ketiga. | Perlu hak admin untuk opsi sebelum login; belum diuji di repo ini; perilaku restart harus divalidasi. | Alternatif yang perlu diuji bila NSSM tidak diizinkan. |

Untuk opsi B/C/D, pastikan hanya ada **satu mekanisme start** yang aktif. Jika beralih dari Startup folder ke service, nonaktifkan shortcut Startup terlebih dahulu agar tidak terjadi dua instance.

### 5.3 Topologi jaringan dan reverse proxy

1. Waitress tetap bind ke `127.0.0.1` (port resmi ditetapkan, misalnya 5500 sesuai README atau 5000 sesuai runtime saat ini).
2. Jika akses hanya dari laptop, tidak perlu membuka port ke LAN.
3. Jika akses dari komputer lain diperlukan, pasang reverse proxy native (Caddy atau nginx) di host yang sama untuk HTTPS 443, arahkan ke `127.0.0.1:<port>`, dan batasi firewall agar port aplikasi hanya dapat diakses lokal.
4. Aktifkan flag keamanan yang didokumentasikan `.env.example`/README: `COOKIE_SECURE=1`, `HSTS_ENABLED=1`, `TRUSTED_PROXIES=1`; sesuaikan `ALLOWED_NETWORKS`; jangan membuka port aplikasi langsung ke LAN.
5. Untuk administrasi jarak jauh, gunakan HTTPS atau VPN yang disetujui Tim IT. Konfigurasi proxy dan firewall saat ini **belum terverifikasi** dan harus dikonfirmasi sebelum perubahan.

### 5.4 Prosedur deployment/upgrade tanpa Docker

1. Umumkan maintenance window off-peak; siapkan backup manual `backend/manage.py backup-db` (menambah salinan di `backups/`) dan catat versi commit saat ini.
2. Hentikan mekanisme start/restart (supervisor/service) agar proses tidak otomatis hidup di tengah penggantian.
3. Perbarui kode ke commit/tag yang disetujui, lalu pasang dependensi runtime dari `requirements.lock` **pada venv produksi kanonis** yang telah ditetapkan.
4. Jalankan `backend/manage.py check-config`, nyalakan kembali layanan/service, lalu verifikasi `/healthz` = 200, port mendengarkan di loopback, `/` mengembalikan HTML, dan log tidak memuat ERROR baru.
5. Jika verifikasi gagal, hentikan layanan, kembalikan kode/venv ke versi sebelumnya, dan bila perlu pulihkan database dari backup menggunakan `backend/manage.py restore-db` setelah layanan berhenti.
6. Catat hasil upgrade dan hasil restore/verifikasi ke catatan operasional.

Langkah restore dan upgrade di atas mengacu pada README; **belum dijalankan pada audit ini** dan harus diuji dalam lingkungan terpisah sebelum diandalkan untuk produksi.

---

## 6. Rencana CI/CD

### 6.1 Tujuan dan batasan

- Memindahkan beban pengujian dari laptop 4 GB ke **GitHub-hosted runners** agar tidak mengganggu layanan live dan tidak memerlukan Docker.
- Menjalankan pemeriksaan otomatis pada setiap push/PR ke `main`, serta audit dependensi terjadwal.
- **Tidak** melakukan auto-deploy dari internet ke laptop pribadi tanpa jalur aman; deployment ke host pilot tetap manual dengan maintenance window. Self-hosted runner tidak disarankan saat ini karena berjalan di laptop yang sama dan menambah permukaan serangan.

### 6.2 Draf CI (belum dibuat)

Rencana berkas: `.github/workflows/ci.yml`. Draf berikut hanya rancangan dan belum diuji; versi action final ditentukan saat implementasi.

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:
  schedule:
    - cron: "0 2 * * 1"   # Senin 09.00 WIB untuk audit dependensi

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
      - uses: actions/setup-node@v4
        with:
          node-version: "24"
      - run: python -m pip install -r requirements.lock -r requirements-test.txt
      - run: python -m pip check
      - run: python -m pytest tests/ -q
      - run: node --test tests/js/fiber_projection.test.js
      - run: git diff --check

  audit:
    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip
      - run: python -m pip install -r requirements-test.txt
      - run: pip-audit -r requirements.lock
```

Catatan implementasi yang harus diselesaikan sebelum workflow dianggap andal:

- Pastikan suite `tests/` tidak memerlukan `.env` atau layanan jaringan nyata; CI tidak boleh membawa rahasia produksi.
- Isolasi tujuan log pengujian agar tidak menulis ke `logs/nms.log` (R7).
- Pin versi `pytest-xdist` di `requirements-test.txt` agar hasil deterministik.
- Karena target produksi adalah Windows, pertimbangkan job tambahan ringan `runs-on: windows-latest` (misalnya hanya smoke test `tests/test_healthz.py tests/test_requirements.py` dan validasi sintaks PowerShell `tools/nms-autostart.ps1`) untuk menangkap perbedaan path/OS tanpa menggandakan seluruh suite setiap push.
- Aktifkan branch protection setelah workflow pertama lulus: wajibkan job `test` sebelum merge ke `main`.
- Pantau durasi suite di runner hosted; ukur ulang setelah implementasi, jangan mengandalkan angka 5 menit 40 detik dari laptop sebagai perkiraan pasti.

### 6.3 Rencana CD/deployment

- **Tahap awal:** CI saja. Rilis dilakukan manual: buat tag/commit yang disetujui, lalu jalankan prosedur §5.4 di laptop/ server target pada maintenance window.
- **Tanpa Docker:** tidak ada image build, container registry, atau service container. Artefak bila diperlukan adalah arsip source/venv terpisah yang dipastikan tidak memuat `.env`, database, backup, log, atau kunci.
- **Tahap lanjutan (opsional):** bila tersedia server Linux dengan akses SSH, tambahkan workflow `workflow_dispatch` dengan GitHub Environment yang memerlukan approval, lalu deploy kode dan restart systemd di server tersebut. Jangan memakai self-hosted runner di laptop pilot.
- **Rahasia:** bila nanti memerlukan kredensial CI/CD, simpan di GitHub Secrets/Environment Secrets, jangan di kode atau `.env` yang di-commit.
- **Audit dependensi:** jadwalkan `pip-audit` mingguan dan tinjau hasilnya; perbarui `requirements.lock` melalui PR, bukan perubahan langsung di host live.

---

## 7. Dokumentasi Menjalankan Aplikasi

Bagian ini merangkum cara menjalankan berdasarkan `README.md` dan kondisi aktual yang terverifikasi. Perbedaan antara keduanya ditandai agar tidak menimbulkan salah langkah.

### 7.1 Kondisi aktual host audit (18 Desember 2026)

- Venv live: `F:\Tugas Kuliah\Magang\kopegtel-venv\Scripts\python.exe` (Python 3.13.17).
- Perintah server: `F:\Tugas Kuliah\Magang\kopegtel-venv\Scripts\python.exe backend/serve.py --port 5000`.
- Listener: `127.0.0.1:5000`; akses lokal: `http://127.0.0.1:5000/`.
- Start otomatis: shortcut Startup `NMS-Kopegtel.lnk` → supervisor `tools/nms-autostart.ps1` dengan PowerShell tersembunyi.
- Cek kesehatan dari PowerShell:

```powershell
(Invoke-WebRequest http://127.0.0.1:5000/healthz -UseBasicParsing).Content
# harus mengembalikan {"status":"ok"}
```

- Cek listener dan log:

```powershell
Get-NetTCPConnection -LocalPort 5000 -State Listen
Get-Content logs\nms-autostart.log -Tail 20
Get-Content logs\nms.log -Tail 30
```

Jangan menjalankan perintah yang menghentikan PID live tanpa persetujuan. Jangan menyalin isi `.env` ke terminal bersama, tangkapan layar, atau laporan.

### 7.2 Instalasi baru (mengikuti README)

Prasyarat: Python 3.11+ (diuji pada 3.13), Windows atau Linux, serta jaringan ke perangkat terpantau.

Windows (contoh README):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
copy .env.example .env
# isi .env sesuai kebutuhan (jangan dibagikan)
.\.venv\Scripts\python.exe backend\manage.py check-config
.\.venv\Scripts\python.exe backend\serve.py
```

Linux (contoh README):

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.lock
cp .env.example .env
# isi .env sesuai kebutuhan
./.venv/bin/python backend/manage.py check-config
./.venv/bin/python backend/serve.py
```

Default README: `HOST=127.0.0.1`, `PORT=5500`, `WAITRESS_THREADS=8`. Panduan README juga menekankan agar menjalankan lewat Python venv, bukan `python` polos dari Microsoft Store, untuk menghindari pembatasan AppContainer terhadap ICMP/SNMP.

### 7.3 Autostart dan service

- Pasang/repasang shortcut Startup (README):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\install-nms-autostart.ps1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\install-nms-autostart.ps1 -NoStart
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools\install-nms-autostart.ps1 -Remove
```

- Opsi service Windows NSSM dan unit systemd Linux mengikuti README bagian "Menjalankan sebagai service". Sebelum beralih mekanisme, nonaktifkan Startup folder agar tidak dobel. Pemilihan venv dan port harus konsisten dengan kondisi aktual (lihat R5).
- Supervisor hanya menyalakan NMS bila `192.168.30.1` terjangkau. Hentikan NMS sebelum memindahkan laptop ke Wi-Fi/jaringan lain agar data tidak mencatat offline palsu (README).

### 7.4 Kesehatan, log, dan batas pengujian

- `/healthz` 200 hanya jika database dapat dibaca dan heartbeat poller segar; 503 berarti DB bermasalah atau poller mati/tidak segar.
- Log utama: `logs/nms.log` (rotasi 5 × 10 MB), log supervisor `logs/nms-autostart.log` (rotasi 1 MB), dan log per proses `logs/nms-serve-*.out.log`/`*.err.log` (20 berkas terbaru).
- Jangan menjalankan full `pytest`, loadtest, atau migrasi pada host live saat pemantauan berjalan. Uji memakai database sementara, tetapi tetap membebani CPU/I/O dan untuk sementara dapat mencemari log (temuan §3.6).

### 7.5 Backup dan restore

- Backup otomatis harian dijadwalkan pukul 02.45 waktu aplikasi (retensi default 14, dapat diatur lewat `DB_BACKUP_KEEP`/pengaturan). Backup 18 Desember 2026 tercatat pukul 01.42, 11.06, dan 13.19 WIB.
- Backup manual:

```bash
python backend/manage.py backup-db
python backend/manage.py backup-db --keep 30
```

- Restore (layanan harus berhenti; kode membuat salinan pengaman otomatis):

```bash
python backend/manage.py restore-db backups/nms-YYYYMMDD-HHMMSS.db
```

- Simpan `ENCRYPTION_KEY` terpisah dari backup; tanpa kunci tersebut, kredensial terenkripsi dalam backup tidak dapat dibuka. Nama berkas backup memakai UTC, sedangkan log memakai WIB.
- Restore belum diuji pada audit ini; jadwalkan uji restore di lingkungan terpisah.

### 7.6 Upgrade dan rollback

Mengikuti README bagian Upgrade dengan penyesuaian kondisi host:

1. Backup database (`backend/manage.py backup-db`) dan catat commit aktif.
2. Dalam maintenance window, hentikan supervisor/service agar tidak auto-restart.
3. Ambil perubahan kode yang disetujui (`git pull` atau checkout commit/tag) dan pasang `requirements.lock` pada venv produksi yang sudah ditetapkan.
4. Jalankan `backend/manage.py check-config`, nyalakan layanan, lalu verifikasi `/healthz`, `/`, port, dan log.
5. Bila gagal: hentikan layanan, kembali ke kode/venv sebelumnya, pulihkan backup bila diperlukan dengan `restore-db`.

Rotasi kunci (`check-keys`, `rotate-encryption-key --dry-run`, `rotate-encryption-key`, `rotate-secret-key`) mengikuti README; jangan dijalankan tanpa backup dan persetujuan.

### 7.7 Jaringan, reverse proxy, dan firewall

- README menyediakan contoh Caddy/nginx dan aturan firewall: port aplikasi hanya boleh diakses dari reverse proxy lokal; UI admin hanya lewat HTTPS 443 atau VPN; jangan membuka port 5500/5000 ke LAN.
- Pada host ini hanya loopback `127.0.0.1:5000` yang terverifikasi; penerapan proxy/firewall dan nilai flag keamanan `.env` belum terverifikasi.

---

## 8. Checklist Production Readiness

Status penilaian: **Lulus**, **Sebagian**, **Belum lulus**, atau **Belum terverifikasi**.

| No | Item | Status | Bukti / catatan |
| --- | --- | --- | --- |
| 1 | Berjalan native tanpa Docker/VM | Lulus | Proses live dan supervisor native; tidak ada proses Docker; opsi deployment native tersedia |
| 2 | Dependensi runtime terpin | Sebagian | 25 paket di `requirements.lock`; `pip check` bersih di venv eksternal; versi `pytest-xdist` uji belum terpin; dua venv ada |
| 3 | Satu instance, bind loopback | Lulus | Hanya PID 5876 di `127.0.0.1:5000`; supervisor memakai mutex dan cek port |
| 4 | Health check fungsional | Lulus saat audit | `/healthz` 200; memeriksa DB + heartbeat; `tests/test_healthz.py` lulus dalam smoke test |
| 5 | Efisiensi runtime NMS | Lulus (sampel terbatas) | Server ±73,8 MB WS, supervisor ±20,3 MB; ±3,44% ekuivalen satu inti pada sampel 5 detik |
| 6 | Kapasitas host memadai | Belum lulus | RAM 3.919 MB dengan sisa 400–650 MB; 2 core/2 thread; C: bebas ±10 GB |
| 7 | Stabilitas jadwal polling | Belum lulus | 19 job `run_check` terlewat, 14 polling >60 detik (maks. 205,8 detik) pada 18 Des 2026 sampai cutoff |
| 8 | Keandalan pengiriman alert | Belum lulus | 4 `URLError` Telegram pada 18 Des 2026; peringatan serupa 16–17 Des 2026; perlu validasi Tim IT |
| 9 | Rotasi dan pemantauan log | Sebagian | Rotasi 5 × 10 MB, supervisor 1 MB, 20 log run; belum ada pemantauan/notifikasi operator; isolasi log tes bocor |
| 10 | Backup terjadwal dan retensi | Lulus untuk mekanisme | 14 backup reguler ±603,9 MB; retensi 14; verifikasi integritas di kode; backup 18 Des 2026 ada |
| 11 | Backup off-disk dan restore teruji | Belum terverifikasi | Semua backup di drive F: yang sama; restore tidak diuji pada audit ini |
| 12 | Autostart/restart tanpa bergantung login | Sebagian | Supervisor restart berjalan; shortcut Startup memerlukan login pengguna; service belum terpasang |
| 13 | CI otomatis | Belum lulus | Tidak ada `.github/workflows`; pengujian masih manual di host |
| 14 | Bukti pengujian terkini | Sebagian | Audit ini: 7 pytest + 5 uji Node lulus; suite penuh 543 lulus pada 15 Des 2026 belum diulang; loadtest tidak dijalankan |
| 15 | Audit kerentanan dependensi terkini | Belum terverifikasi | Catatan 14–15 Des 2026 tanpa kerentanan; tidak dijalankan ulang pada audit ini |
| 16 | Konfigurasi keamanan `.env` terverifikasi | Belum terverifikasi | `.env` tidak dibaca sesuai kebijakan; startup validasi lolos; flag cookie/HSTS/proxy, password admin, dan pemisahan kunci belum diverifikasi |
| 17 | Akses jaringan aman (HTTPS/firewall) | Belum terverifikasi | Hanya loopback yang terverifikasi; reverse proxy/firewall belum terlihat berjalan; dokumentasi tersedia |
| 18 | Dokumentasi operasional akurat | Sebagian | README lengkap; berbeda dari runtime aktual (venv eksternal, port 5000) dan restore belum teruji |
| 19 | Prosedur upgrade/rollback siap | Sebagian | Backup/restore/upgrade terdokumentasi; restore belum diuji; perbedaan venv dan auto-restart supervisor perlu ditangani saat upgrade |

**Putusan kesiapan:** **Belum siap produksi penuh.** Layak dioperasikan sebagai pilot terbatas satu host dengan pengawasan aktif. Sebelum dinyatakan siap produksi, penuhi minimal R1–R8, terutama penanganan keterlambatan polling, keandalan Telegram, verifikasi restore dan backup di luar disk, penetapan runtime/service kanonis, CI di runner hosted, serta verifikasi checklist keamanan tanpa membuka rahasia.

---

## Lampiran A. Klasifikasi Bukti dan Batasan Audit

### A.1 Fakta implementasi (source code)

`backend/serve.py`, `backend/app.py` (`/healthz`, penyajian statis), `backend/config.py` (`setup_logging`, validasi, redaksi), `backend/poller.py` (interval polling, penjadwalan, peringatan poll lambat), `backend/dbbackup.py` (`DEFAULT_KEEP=14`, regex backup, backup API, `integrity_check`, pruning), `backend/manage.py` (`check-config`, `backup-db`, restore/rotasi), `backend/db/connection.py`, `tools/nms-autostart.ps1`, `tools/install-nms-autostart.ps1`, `tests/conftest.py`, `tests/test_healthz.py`, `tests/test_requirements.py`, `tests/js/fiber_projection.test.js`, `.env.example`, `requirements.lock`, `requirements-test.txt`, `README.md`.

### A.2 Fakta runtime dan pengujian audit ini (18 Desember 2026)

- Proses dan PID, ukuran memori, sampel CPU 5 detik, listener TCP, HTTP `/healthz` 200, `/` 200, `/api/me` 401, latensi loopback.
- Pemeriksaan shortcut Startup, isi log autostart, isi terbatas `logs/nms.log` yang difilter per tanggal, ukuran berkas/folder, metadata backup.
- `pytest tests/test_healthz.py tests/test_requirements.py -q -p no:cacheprovider`: 7 passed dalam 3,92 detik (database sementara; menambah 6 baris INFO ke `logs/nms.log` karena temuan §3.6).
- `node --test tests/js/fiber_projection.test.js`: 5 pass, 0 fail.

### A.3 Bukti lama (bukan hasil audit ini)

- `logs/verify-2026-12-15-final-rc2.log`: 543 passed, 2 warnings dalam 340,64 detik.
- `laporan/STATUS-PENGERJAAN.md`: catatan `pip-audit` tanpa kerentanan 14–15 Desember 2026; catatan pilot dan laporan UI sebelumnya.
- Entri `ERROR`/`CRITICAL` lama 15 Desember 2026 di `logs/nms.log` tidak digunakan untuk menilai kondisi 18 Desember 2026.

### A.4 Hal yang belum terverifikasi

- Nilai dan isi `.env` (sengaja tidak dibaca); status penggantian password admin awal; lokasi penyimpanan `ENCRYPTION_KEY`.
- Keberadaan dan konfigurasi reverse proxy HTTPS, aturan firewall, serta penerapan flag `COOKIE_SECURE`, `HSTS_ENABLED`, `TRUSTED_PROXIES`, `ALLOWED_NETWORKS`.
- Akar penyebab polling melewati interval dan `run_check` terlewat; hubungan dengan beban host/perangkat.
- Akar penyebab `URLError` Telegram dan daftar alert yang gagal terkirim.
- Kesamaan paket antara venv eksternal dan `.venv` repo.
- Pelaksanaan restore, keandalan backup saat layanan tidak berjalan, dan keberadaan salinan off-disk/offsite.
- Hasil suite penuh dan `pip-audit` terbaru setelah 15 Desember 2026.
- Apakah fitur UDP ingest diperlukan atau sekadar tidak diaktifkan.

### A.5 Daftar berkas bukti utama

- `README.md` (bagian Instalasi, Pengembangan & pengujian, Menjalankan sebagai service, Reverse proxy, Firewall, Backup & restore, Upgrade, Troubleshooting, Checklist keamanan)
- `laporan/STATUS-PENGERJAAN.md`
- `logs/nms.log`, `logs/nms-autostart.log`, `logs/nms-serve-20261218-131808.out.log`, `logs/nms-serve-20261218-131808.err.log`, `logs/verify-2026-12-15-final-rc2.log`
- `backend/serve.py`, `backend/app.py`, `backend/config.py`, `backend/poller.py`, `backend/dbbackup.py`, `backend/manage.py`, `backend/db/connection.py`
- `tools/nms-autostart.ps1`, `tools/install-nms-autostart.ps1`
- `tests/conftest.py`, `tests/test_healthz.py`, `tests/test_requirements.py`, `tests/js/fiber_projection.test.js`
- `.env.example`, `requirements.lock`, `requirements-test.txt`
- Data proses, listener, HTTP, disk, dan metadata backup hasil pemeriksaan 18 Desember 2026
