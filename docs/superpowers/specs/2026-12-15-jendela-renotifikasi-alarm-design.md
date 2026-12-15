# Jendela re-notifikasi alarm per perangkat+jenis — design

Tanggal: 2026-12-15
Status: disetujui dan diterapkan pada v1.0.0-rc.2 (15 Desember 2026)

## Maksud dan alasan

Saat perangkat flapping (pulih lalu gagal lagi dalam waktu singkat), NMS membuka
problem baru setiap kali dan mengirim alarm lagi. Operator menerima pesan
berulang untuk gangguan yang sama. Tujuan perubahan: **satu alarm per
perangkat+jenis dalam satu jendela waktu**, tanpa menyembunyikan alarm pertama.

## Tujuan

- Alarm pertama untuk `(device_id, kind)` tetap terkirim seperti sekarang.
- Problem baru dengan pasangan yang sama di dalam jendela tidak dikirim ulang;
  percobaan itu tercatat di `action_log` sebagai `skipped` beserta alasannya.
- Jendela dapat diatur lewat setting; `0` menonaktifkan perilaku ini.

## Non-tujuan

- Bukan pengganti storm gate yang sudah ada (≥N problem berbeda/60 detik).
- Bukan mengubah mesin eskalasi, kebijakan eskalasi, atau `repeat_minutes`.
- Bukan deduplikasi problem di database; baris problem tetap dibuat seperti biasa.
- Tidak menambah kolom atau tabel baru.

## Anti-tujuan

- Menekan alarm pertama atau alarm untuk perangkat/jenis yang berbeda.
- Menghitung alarm yang **gagal** terkirim sebagai dasar penekanan, sehingga
  kegagalan jaringan justru menyembunyikan alarm berikutnya.

## Batasan

- Jalur dispatch: `alerts.dispatch_problem()` dipanggil hanya saat problem baru
  (`poller._problem_this`, `poller._dispatch_fiber_problem`,
  `ingest/service.py`, `ingest/rules.py`).
- Bukti pengiriman sudah tersedia di `action_log` (kolom `ts`, `device_id`,
  `problem_id`, `status`), dengan indeks `idx_action_log_time`.
- Timestamp DB berformat `YYYY-MM-DDTHH:MM:SSZ` sehingga perbandingan string
  aman untuk rentang waktu.
- Aturan dengan `escalation_policy_id` tidak mengirim langsung; pengirimannya
  diatur mesin eskalasi.

## Pendekatan yang dipertimbangkan

1. **Cooldown di jalur kirim berbasis `action_log` (dipilih).**
   Sebelum mengirim, cari pengiriman `sent` terakhir untuk `(device_id, kind)`
   dalam X menit. Jika ada, lewati aturan kirim langsung dan catat `skipped`.
   Kecil, tanpa perubahan skema, mudah diuji.
2. Tandai problem sebagai flap saat dibuka. Semantiknya bagus dan terlihat di UI,
   tetapi butuh kolom baru serta perubahan di beberapa pemanggil.
3. Cooldown per aturan aksi (`action_rules.cooldown_minutes`). Paling fleksibel,
   tetapi butuh perubahan skema, UI, dan validasi; manfaatnya sama untuk kasus ini.

Pendekatan 1 dipilih karena memenuhi kebutuhan dengan perubahan terkecil dan
memakai data yang sudah ada.

## Keputusan desain

- **Kunci jendela:** `(device_id, kind)` sesuai permintaan. Konsekuensi yang
  diterima: dua link fiber berbeda pada perangkat yang sama dengan `kind` yang
  sama dalam satu jendela hanya memicu satu alarm. Catat sebagai keterbatasan.
- **Sumber bukti:** `action_log` di-join ke `problems` untuk mendapatkan `kind`:
  `status = 'sent'`, `problem_id` tidak NULL, `ts >= cutoff`. Uji kirim kanal
  (`problem_id` NULL) dan pengiriman gagal tidak dihitung.
- **Cakupan:** hanya aturan kirim langsung. Aturan dengan `escalation_policy_id`
  tetap registrasi ke mesin eskalasi seperti sekarang.
- **Setting baru:** `notification_renotify_minutes`, default `15`, rentang
  `0..1440`, `0` = nonaktif. Ditambahkan ke `SETTING_DEFAULTS` dan daftar
  validasi `PUT /api/settings`. Tidak ada field UI baru pada perubahan ini.
- **Urutan gate:** setelah storm gate. Ringkasan badai tetap berjalan; gate
  re-notifikasi hanya berlaku untuk pengiriman langsung per problem.
- **Pencatatan:** setiap aturan langsung yang dilewati menulis `action_log`
  status `skipped`, detail menyebut jendela dan waktu kirim terakhir.
- **Waktu acuan:** waktu dinding saat dispatch (bukan `started_at` problem),
  karena pertanyaannya adalah "apakah operator baru saja diberi tahu".

## Rencana pengujian (red-green)

1. Problem kedua dengan perangkat+jenis sama di dalam jendela tidak mengirim;
   `action_log` berisi `skipped`.
2. Perangkat atau jenis berbeda tetap mengirim.
3. Pengiriman terakhir lebih lama dari jendela tetap mengirim.
4. `notification_renotify_minutes = 0` menonaktifkan penekanan.
5. Aturan eskalasi tetap registrasi meski jendela aktif.

## Rilis

Perubahan ini adalah commit fitur setelah `v1.0.0-rc.1`. Tag rc.1 tetap
menunjuk snapshot 15 Desember; setelah verifikasi, perubahan ini menjadi
`v1.0.0-rc.2`.
