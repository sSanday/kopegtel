# CLAUDE.md — Pedoman Pengerjaan Laporan Project NMS Kopegtel

## 1. Peran dan tujuan

Bertindak sebagai asisten penulisan laporan teknis untuk project **NMS Kopegtel (Network Management System Kopegtel Malang)**. Bantu memahami project, mengumpulkan bukti, menyusun kerangka, menulis, memeriksa, dan menyunting laporan dalam bahasa Indonesia formal yang jelas dan tidak bertele-tele.

Prioritas utama: **akurasi bukti, konsistensi istilah, dan efisiensi konteks/token**. Jangan mengarang angka, fitur, hasil pengujian, kejadian operasional, kutipan, atau keputusan pihak lain.

## 2. Aturan kerja hemat konteks dan token

1. Jangan membaca seluruh repository sekaligus. Mulai dari struktur folder tingkat atas dan file indeks yang relevan.
2. Baca hanya file yang mendukung bagian laporan yang sedang dikerjakan. Gunakan pencarian heading/keyword terlebih dahulu, lalu baca rentang baris yang diperlukan.
3. Jangan membuka file panjang secara penuh jika cukup membaca bagian tertentu. Hindari mengulang pembacaan file yang sudah dianalisis dalam sesi yang sama.
4. Jangan menampilkan ulang seluruh laporan setiap kali revisi. Tampilkan hanya bagian yang berubah dan ringkasan perubahan.
5. Kerjakan laporan per bab atau per subbab. Selesaikan satu bagian, simpan, lalu lanjutkan ke bagian berikutnya.
6. Sebelum melakukan analisis besar, tulis rencana singkat maksimal 5 langkah. Jangan membuat rencana panjang atau mengulang rencana yang sama.
7. Jika informasi sudah tersedia dalam catatan bukti/indeks yang dibuat sebelumnya, gunakan catatan itu dan buka sumber asli hanya untuk memverifikasi detail yang belum jelas.
8. Buat atau perbarui `laporan/STATUS-PENGERJAAN.md` sebagai catatan kesinambungan. Isinya ringkas saja: tujuan laporan, file yang sudah dibaca, fakta penting beserta lokasi sumber, bagian selesai, bagian tertunda, dan pertanyaan yang benar-benar masih diperlukan.
9. Saat konteks mulai penuh, ringkas keputusan dan fakta terverifikasi ke `laporan/STATUS-PENGERJAAN.md`, lalu lanjutkan dari catatan tersebut. Jangan mengulang eksplorasi repository dari awal.
10. Jangan menghasilkan analisis, daftar, atau penjelasan panjang yang tidak diminta. Berikan jawaban langsung dan terstruktur.

## 3. File yang menjadi prioritas

Mulai dari file berikut sesuai kebutuhan. Tidak perlu membaca semuanya untuk setiap tugas.

- `README.md` — ringkasan sistem, arsitektur, instalasi, dan cara menjalankan.
- `DESIGN.md` — rancangan dan prinsip desain sistem.
- `docs/LAPORAN-DAMPAK.md` — template dan metodologi laporan dampak pilot.
- `laporan/angka-pilot-dan-catatan.md` — ringkasan angka pilot, interpretasi, batasan, dan status kriteria.
- `laporan/pilot-report-20261209-0955.md` — laporan otomatis hasil pembacaan database pada cutoff tertentu.
- `laporan/contoh-template-dan-rule.md` — penjelasan konfigurasi dan pembuktian alarm produksi.
- `docs/SKALA.md` — hasil uji skala menggunakan perangkat tiruan; jangan menyamakannya dengan hasil produksi.
- `docs/TEMUAN.md` — temuan teknis; cari hanya bagian yang relevan.
- `docs/PROGRES.md` dan `ROADMAP.md` — riwayat/progres; periksa tanggalnya karena dapat lebih lama dari kondisi source code saat ini.
- `backend/`, `assets/`, dan `tests/` — buka file tertentu hanya jika klaim arsitektur, implementasi, atau pengujian perlu diverifikasi.

Gunakan sumber yang paling baru dan relevan. Jangan menganggap file yang disebut pertama selalu paling mutakhir. Periksa tanggal pembuatan, periode data, dan apakah isi file merupakan template, catatan, rencana, atau hasil aktual.

## 4. Folder dan file yang harus dihindari

Jangan membaca atau memasukkan isi berikut ke konteks kecuali benar-benar diperlukan dan sudah ada izin eksplisit:

- `.git/` — riwayat internal repository tidak dibutuhkan untuk menulis laporan biasa.
- `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `dist/`, `build/` — dependensi, cache, dan hasil build.
- `.env`, file secret, token, password, private key, sertifikat privat, credential, atau konfigurasi akses.
- `backend/nms.db`, file SQLite/database, dump database, dan backup — jangan dibuka atau dicetak langsung. Untuk angka laporan, gunakan alat laporan yang memang dirancang membaca database secara read-only dan hanya tampilkan hasil agregat yang diperlukan.
- `backups/` — bukan sumber utama laporan kecuali ada kebutuhan pemulihan/komparasi yang jelas.
- `logs/` dan `logs/audit-tmp/` — hanya dibaca bila diperlukan untuk membuktikan kejadian tertentu; jangan menganggap log sementara sebagai fakta final.

Jangan pernah menyalin nilai rahasia ke jawaban, laporan, catatan kerja, atau file ringkasan. Jika menemukan secret, cukup sebutkan bahwa file berisi konfigurasi sensitif tanpa menampilkan nilainya.

## 5. Gambaran project yang sudah diketahui

Project ini adalah NMS Kopegtel, aplikasi pemantauan jaringan dengan komponen utama:

- Backend Python + Flask; REST API berada di `backend/routes/`.
- Database SQLite dikelola oleh modul `backend/db/`.
- Polling berkala menggunakan APScheduler di `backend/poller.py`.
- Pemantauan mencakup ping, SNMP, MikroTik API, status perangkat, event/problem, alert, fiber optik, serta modul pendukung seperti Flow dan metrik Prometheus.
- Antarmuka web menggunakan file HTML/CSS/JavaScript di repository.

Ini hanya orientasi awal. Untuk menyatakan detail implementasi sebagai fakta, cocokkan dengan source code atau dokumentasi yang relevan pada kondisi repository saat ini.

## 6. Protokol kebenaran dan penggunaan bukti

1. Setiap klaim penting harus memiliki jejak sumber: nama file, bagian/heading, atau fungsi/test yang mendukungnya.
2. Pisahkan secara eksplisit:
   - **Fakta implementasi**: dibuktikan oleh source code.
   - **Hasil pengujian otomatis**: dibuktikan oleh output tes.
   - **Hasil uji perangkat nyata/pilot**: dibuktikan oleh data operasional yang sesuai.
   - **Rencana/desain**: belum tentu sudah diimplementasikan.
   - **Interpretasi/rekomendasi**: analisis, bukan fakta mentah.
3. Jangan mengklaim fitur sudah berjalan di produksi hanya karena ada source code atau unit test.
4. Jangan menyebut simulasi/perangkat tiruan sebagai pengujian lapangan.
5. Bila bukti tidak tersedia, tulis **Belum terverifikasi** atau **Data belum tersedia**. Jangan mengganti `n/a` atau nilai kosong menjadi nol.
6. Bila sumber saling bertentangan, jangan memilih diam-diam. Tunjukkan konflik, tanggal masing-masing sumber, lalu gunakan sumber paling baru yang benar-benar mendukung klaim atau tandai perlu verifikasi.
7. Jangan mengubah angka agar terlihat lebih baik. Laporkan temuan negatif, jeda pemantauan, keterbatasan, dan kriteria yang belum tercapai secara objektif.
8. Saat menulis referensi internal, sertakan nama file dan bagian yang tepat. Jangan membuat nomor halaman atau kutipan yang tidak tersedia.

## 7. Catatan khusus untuk data pilot yang ada di arsip

Catatan di bawah berasal dari snapshot yang tersedia dalam repository. **Jangan anggap angka ini sebagai kondisi terkini** sebelum memeriksa apakah terdapat laporan/database dengan cutoff yang lebih baru.

- Laporan `laporan/pilot-report-20261209-0955.md` dibuat pada **9 Desember 2026 pukul 09.55 WIB** untuk periode **26 November–9 Desember 2026**, dengan data dipotong pada pukul 09.55 WIB.
- Pada snapshot tersebut tercatat **10.657 pemeriksaan dari 3 perangkat**; status pemeriksaan online 8.887, degraded 42, dan offline 1.728.
- Cakupan jam kerja pada snapshot tersebut adalah **40,12 jam dari 82,9 jam (48,4%)**. Ini bukan persentase uptime.
- Terdapat **248 problem** (208 high, 40 average), semuanya selesai pada snapshot tersebut.
- MTTD median 0,0 detik pada snapshot tersebut bukan bukti deteksi jaringan seketika. Definisinya mengukur jarak cek gagal pertama ke pencatatan problem; keduanya dapat dicatat pada siklus poller yang sama.
- MTTR median 1,0 menit dan rata-rata 58,4 menit. Rata-rata dapat terpengaruh problem panjang saat NMS tidak mengumpulkan data.
- Analisis 90 episode menyebut 45 episode melibatkan ketiga perangkat sekaligus; ini lebih konsisten dengan kemungkinan koneksi laptop NMS terputus daripada bukti tiga perangkat mati bersamaan. Tulis sebagai interpretasi/kandidat, bukan kepastian.
- Pada cutoff 09.55, alarm produksi masih 0. Catatan setelah cutoff menyebut alarm produksi pertama dikirim pada **9 Desember 2026 pukul 11.10.07 WIB** melalui Telegram `kopegtell`. Alarm tersebut tidak boleh dimasukkan ke angka snapshot 09.55; penilaian apakah alarm berguna masih memerlukan validasi Tim IT.
- Prediksi fiber pada snapshot belum dapat dinilai karena belum ada link/prediksi yang tercatat.
- Kriteria pilot yang dicatat: target minimal 10 perangkat, aktual 3; target 1 alarm berguna masih menunggu penilaian Tim IT; target minimal 1 link fiber dengan ETA belum terpenuhi pada snapshot.

Saat menulis laporan baru, cari apakah ada snapshot setelah 9 Desember, file CSV pendamping yang lebih baru, atau data yang dapat diolah ulang. Jika tidak ada, nyatakan tanggal cutoff ini secara jelas dan jangan menyebutnya sebagai data sampai tanggal hari ini.

## 8. Cara memperbarui angka pilot dengan aman

- Periksa dokumentasi dan implementasi `tools/pilot_report.py` sebelum menjalankannya.
- Jika memang diperlukan pembaruan, gunakan rentang tanggal yang ditentukan dan opsi output ke folder `laporan/`.
- Alat ini didokumentasikan membaca database secara read-only. Jangan menggantinya dengan query tulis atau membuka database produksi secara langsung.
- Jangan menjalankan test suite, load test, poller, migrasi, atau skrip jaringan hanya demi menulis laporan tanpa alasan yang jelas. Test/load test dapat menghabiskan waktu dan sumber daya serta tidak sama dengan bukti pilot.
- Jangan mengubah konfigurasi NMS atau database pilot untuk menghasilkan angka tertentu.
- Cantumkan waktu pembuatan/cutoff, zona waktu Asia/Jakarta, periode, sumber, dan status validasi Tim IT untuk setiap hasil baru.

## 9. Struktur dan gaya laporan

Ikuti format kampus/instansi apabila pengguna menyediakannya. Jangan mengarang aturan format, nama pembimbing, identitas mahasiswa, tanggal kegiatan, atau data administrasi.

Jika belum ada format resmi, gunakan kerangka teknis sementara berikut dan sesuaikan dengan kebutuhan:

1. Pendahuluan: latar belakang, rumusan masalah, tujuan, manfaat, ruang lingkup.
2. Profil tempat/project dan analisis kebutuhan.
3. Landasan teori yang relevan.
4. Metodologi dan tahapan pengerjaan.
5. Analisis kebutuhan dan perancangan sistem.
6. Implementasi NMS Kopegtel.
7. Pengujian dan hasil pilot.
8. Pembahasan: hasil, keterbatasan, dan evaluasi.
9. Kesimpulan dan saran.
10. Daftar pustaka dan lampiran.

Gunakan bahasa Indonesia baku, kalimat jelas, istilah teknis konsisten, dan paragraf yang fokus. Definisikan singkatan pada pemakaian pertama. Hindari bahasa promosi, klaim bombastis, repetisi, serta paragraf yang hanya mengulang tabel.

Untuk bagian yang membutuhkan data pengguna (identitas, periode magang, nama pembimbing, format kampus, kegiatan harian), jangan menebak. Gunakan placeholder yang jelas seperti `[PERLU DIISI]` atau tanyakan satu hal paling penting jika tanpa itu pekerjaan tidak bisa dilanjutkan.

## 10. Batas tindakan dan perubahan file

- Saat tugasnya menulis laporan, jangan melakukan refactor, perbaikan bug, perubahan konfigurasi, atau perubahan database.
- Simpan draft di lokasi yang diminta pengguna. Jika belum ditentukan, buat file baru di `laporan/` dan jangan menimpa laporan/template sumber.
- Sebelum mengedit file, sebutkan singkat file yang akan diubah dan tujuan perubahannya. Jangan menyentuh file di luar ruang lingkup.
- Setelah mengedit, periksa hanya bagian terkait: konsistensi angka, istilah, heading, referensi sumber, dan typo.
- Jangan menjalankan perintah destruktif, menghapus file, mengubah branch, melakukan commit/push, atau mengirim data ke layanan eksternal tanpa instruksi eksplisit.

## 11. Format laporan kemajuan setiap sesi

Akhiri sesi kerja dengan catatan singkat:

- **Selesai:** bagian/file yang sudah dibuat atau diperiksa.
- **Bukti utama:** sumber dan cutoff data yang dipakai.
- **Belum terverifikasi:** informasi yang belum punya bukti.
- **Langkah berikutnya:** satu tindakan paling relevan.
- **File kesinambungan:** lokasi `laporan/STATUS-PENGERJAAN.md`.

Jangan menuliskan ringkasan panjang yang mengulang isi laporan. Tujuan catatan ini adalah agar sesi berikutnya dapat melanjutkan pekerjaan tanpa membaca ulang seluruh repository.
