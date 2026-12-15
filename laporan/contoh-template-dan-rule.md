# Contoh Template dan Aturan Alarm untuk Admin

Dokumen ini hanya contoh isian untuk halaman `alerts.html`. Tidak ada perubahan database dari penyusun laporan. Admin yang memasukkan lewat UI setelah Tim IT #1 menyetujui.

## 1. Template pesan

Buka tab **Template pesan**, lalu klik **Tambah template**.

| Field | Isi |
| --- | --- |
| Nama template | `Pilot - alert high` |
| Isi pesan | lihat blok di bawah |

```text
[NMS Kopegtel] {severity}
Perangkat: {perangkat} ({ip})
Masalah: {pesan}
Waktu kirim: {waktu}
```

Placeholder yang dikenali UI: `{perangkat}`, `{ip}`, `{severity}`, `{pesan}`, `{waktu}`. Jangan mengubah kurung kurawal.

## 2. Aturan aksi

Buka tab **Aturan aksi**, lalu klik **Tambah aturan**.

| Field | Isi |
| --- | --- |
| Nama aturan | `Pilot - high ke Telegram` |
| Keparahan minimum | `Tinggi` |
| Skop | `Semua perangkat` |
| Kanal | `kopegtell` |
| Template pesan | `Pilot - alert high` |
| Kebijakan eskalasi | `Tanpa eskalasi, kirim langsung` |
| Status | `Aturan aktif` dicentang |

## 3. Perilaku yang perlu diketahui

- Aturan ini mengirim untuk problem baru dengan severity `high`. Pada data pilot, `device_down` memiliki severity high; `high_latency` memiliki severity average, jadi belum ikut.
- Jika ingin `high_latency` ikut, ubah keparahan minimum ke `Sedang`. Jumlah pesan akan bertambah.
- Satu problem baru menghasilkan satu pesan. Jika ketiga perangkat turun bersamaan, admin bisa menerima tiga pesan. Ini bukan tiga gangguan terpisah.
- Jika problem yang sama dikirim ulang oleh aturan ingest setelah `cooldown_seconds`, pesan dikirim lagi.
- Untuk pasangan perangkat+jenis yang sama, alarm kirim langsung berikutnya ditahan selama `notification_renotify_minutes` (default 15 menit, `0` = nonaktif). Dengan begitu, flapping `device_down` tidak mengirim pesan setiap siklus. Aturan eskalasi tidak terpengaruh.
- Keterbatasan: dua link atau port fiber berbeda pada perangkat yang sama dengan jenis problem sama berbagi satu jendela, sehingga alarm link kedua dapat tertahan.
- Jika ada 5 problem atau lebih dalam 60 detik, aplikasi mengirim satu ringkasan `Badai notifikasi`, bukan pesan per problem. Ambang ini mengikuti setting `notification_storm_threshold`; jika belum diubah, nilai bawaannya 5.
- Kanal maintenance dilewati otomatis.
- Tidak ada pesan pemulihan; aturan hanya mengirim saat problem baru terbuka.
- `Uji kirim` hanya menguji kanal, bukan aturan. Uji kirim dicatat sebagai `Uji kirim:` dan tidak dihitung sebagai alarm produksi.

## 4. Cara membuktikan alarm produksi

1. Simpan template dan aturan.
2. Tunggu problem nyata dengan severity high. Jangan membuat problem palsu di database pilot.
3. Setelah problem muncul, cek pesan Telegram dan baris `action_log`. Baris produksi memiliki `problem_id` terisi, status `sent`, dan detail bukan `Uji kirim:`.
4. Minta Tim IT #1 menilai pesan itu di Bagian B `laporan/angka-pilot-dan-catatan.md`.
5. Kriteria `minimal 1 alarm berguna` terpenuhi setelah ada minimal satu baris Bagian B berisi `Ya`.

## 5. Catatan untuk admin

- Nama template dan nama aturan harus unik.
- Nama template maksimal 80 karakter; isi pesan maksimal 2.000 karakter.
- Pilih kanal `kopegtell` yang sudah aktif. Jangan membuat kanal baru kecuali token dan chat ID sudah diverifikasi.
- Jika pesan gagal, cek `action_log` dan status kanal. Jangan mengubah data pilot untuk menutupi kegagalan.
- Setelah aturan aktif, jangan menyalakan aturan lain yang juga mengirim ke kanal yang sama tanpa kebutuhan. Pesan ganda akan menyulitkan penilaian Tim IT.
