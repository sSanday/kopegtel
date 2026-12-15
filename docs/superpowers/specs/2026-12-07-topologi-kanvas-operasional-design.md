# Peta Topologi Kanvas Operasional

Tanggal: 2026-12-07
Status: disetujui, termasuk tambahan elemen
Cakupan: satu fitur, halaman Pemantauan, view Peta

## Kenapa

Panel topologi sudah berfungsi, tetapi dengan data saat ini (3 perangkat, 0 relasi uplink, 0 link fiber) hasilnya terasa datar: tiga kartu sejajar tanpa garis, legend link fiber tetap tampil, dan tidak ada jalan untuk membenahi relasi dari panel yang sama.

Perombakan ini membuat peta tetap menjadi fokus, keadaan "belum ada relasi" terbaca jelas, dan admin/operator bisa menetapkan uplink langsung dari inspector.

## Tujuan

- Peta terbaca sebagai jaringan saat relasi ada, dan tetap jujur saat relasi belum ada.
- Admin/operator bisa mengubah uplink dari inspector tanpa membuka form perangkat terpisah.
- Filter grup, filter status, pencarian, link fiber, dan detail perangkat tetap tersedia.
- Semua keadaan terisi: kosong, memuat, gagal, dan hasil filter kosong.
- Keyboard, layar kecil, tema terang, dan tema gelap tetap bekerja.

## Bukan tujuan

- Deteksi topologi otomatis dari LLDP/SNMP atau penggabungan saran MikroTik ke peta. Saran MikroTik tetap di halaman MikroTik.
- Menata posisi node bebas dengan drag and drop.
- Menambah library graf, CDN, atau font eksternal.
- Mengubah data perangkat selain `parent_id` dari panel peta.
- Membuat data contoh atau link palsu.

## Tambahan elemen

Tambahan ini tidak mengubah tujuan di atas, hanya melengkapi panel agar data yang belum lengkap lebih cepat dibenahi.

- Toggle "Tanpa uplink" di toolbar menampilkan jumlah perangkat tanpa induk dan menyaring kanvas. Saat aktif dan tidak ada hasil, tampil keadaan "Semua perangkat sudah punya uplink" dengan tombol "Hapus filter".
- Tombol "Hapus filter" muncul saat filter status, pencarian, atau toggle tanpa uplink aktif.
- Baris "Uplink" di inspector menampilkan nama induk saat ini atau "Tanpa uplink". Bila induk berada di luar tampilan, namanya tetap tampil dari `parent_name`.
- Tombol "Simpan relasi" nonaktif sampai pilihan berubah. Setelah berubah, tampil keterangan "Belum disimpan" agar pengguna tahu ada perubahan yang belum tersimpan.
- Muat ulang otomatis 15 detik dilewati saat ada perubahan uplink yang belum disimpan agar pilihan pengguna tidak hilang.

## Pendekatan yang dipertimbangkan

- **A. Kanvas Operasional (dipilih):** peta dengan inspector di sisi kanan. Relasi bisa dibenahi di tempat. Perubahan paling dekat dengan struktur panel sekarang.
- **B. Alur Berlapis:** node disusun per lapisan jenis perangkat. Rapi untuk banyak perangkat, tetapi lapisan bukan relasi sebenarnya dan terasa kurang seperti peta.
- **C. Papan Relasi:** daftar relasi di kiri, pratinjau peta di kanan. Paling cepat untuk melengkapi data, tetapi lebih terasa seperti halaman pengaturan.

A dipilih karena menjaga peta sebagai fokus pemantauan, menyelesaikan masalah data kosong di tempat yang sama, dan tetap memakai alur data yang sudah ada.

Mockup arah A ada di `.superpowers/brainstorm/6004-1796582398/content/topology-directions.html`.

## Desain

### Susunan halaman

- Deretan statistik di atas panel tidak berubah: total, tersambung, degradasi, terputus.
- Panel peta menjadi satu kartu dengan tiga bagian: header alat, kanvas, inspector.
- Desktop: kanvas sekitar 65%, inspector sekitar 35%. Inspector selalu tampil.
- Mobile: inspector turun ke bawah kanvas. Tidak ada dialog baru untuk detail peta.
- Inspector tanpa pilihan menampilkan keadaan "Pilih perangkat pada peta".

### Header panel

- Judul "Peta topologi".
- Subjudul dinamis: `3 perangkat · 0 punya uplink · 0 link fiber`.
- Alat: filter grup (memuat ulang data), filter status (di klien), pencarian nama/IP (di klien), toggle "Tanpa uplink" (di klien), tombol "Hapus filter" saat filter klien aktif, dan tombol "Atur relasi" untuk admin/operator.
- Tombol "Atur relasi" memilih perangkat pertama yang belum punya uplink, membuka inspector, lalu memfokuskan pilihan uplink. Bila semua sudah punya uplink, ia memilih perangkat pertama. Bila filter sedang menyembunyikan semua perangkat, filter direset lebih dulu.
- Viewer tidak melihat tombol "Atur relasi" dan tidak melihat kontrol simpan.

### Kanvas

- Tata letak deterministik dari `parent_id`: akar di atas, anak di bawah, satu baris per tingkat. Kanvas boleh digulir horizontal bila lebar.
- Garis parent-child memakai gaya yang sudah ada. Garis fiber digambar di atasnya dengan warna status.
- Bila tidak ada satu pun perangkat punya uplink, tampilkan kartu sintetis "Relasi belum diatur" di atas. Kartu ini bukan perangkat, tidak bisa diklik, dan dihubungkan dengan garis putus-putus ke setiap akar.
- Bila ada perangkat tetapi tidak ada satu pun garis uplink yang bisa digambar (semua induk berada di luar tampilan), jangan tampilkan kartu sintetis. Tampilkan catatan "Uplink berada di luar tampilan saat ini."
- Bila tidak ada perangkat sama sekali: keadaan kosong dengan satu langkah berikutnya, "Tambahkan perangkat lewat Inventaris".
- Bila filter menghasilkan nol perangkat: "Tidak ada perangkat yang cocok" dan tombol "Hapus filter".
- Memuat: teks "Memuat topologi..." dengan `aria-live="polite"`, SVG disembunyikan.
- Gagal: pesan "Gagal memuat topologi" dan tombol "Coba lagi".
- Legend status selalu tampil. Legend link fiber hanya tampil bila ada link fiber. Legend "relasi belum diatur" hanya tampil saat kartu sintetis tampil.

### Inspector

- Menampilkan nama, jenis, status, IP, latensi, grup, lokasi, dan uplink saat ini.
- Baris "Uplink" menampilkan nama induk atau "Tanpa uplink". Bila induk berada di luar tampilan, nama tetap tampil dari `parent_name`.
- Daftar link fiber yang melibatkan perangkat tetap seperti sekarang, termasuk ujung B non-perangkat.
- Admin/operator melihat pilihan "Uplink (induk)" dan tombol "Simpan relasi".
- Pilihan uplink berisi "Tanpa uplink", node yang terlihat di kanvas kecuali perangkat itu sendiri dan turunannya, serta uplink saat ini bila berada di luar daftar terlihat.
- Bila uplink yang diinginkan tidak ada di daftar, tersedia tautan "Buka detail" ke form perangkat lengkap.
- Viewer hanya melihat teks uplink, tanpa pilihan dan tanpa tombol simpan.
- Tombol simpan nonaktif sampai pilihan berubah. Saat berubah, tampil "Belum disimpan".
- Tombol simpan menampilkan keadaan "Menyimpan..." dan tidak bisa ditekan dua kali.
- Sukses: toast "Relasi disimpan." lalu data topologi dimuat ulang tanpa kehilangan pilihan perangkat.
- Gagal: pesan galat di inspector, pilihan tetap seperti yang dicoba.

### Alur simpan relasi

1. Pengguna memilih node.
2. Pengguna memilih uplink baru.
3. Tekan "Simpan relasi".
4. Klien mengirim `PATCH /api/devices/<id>/uplink` dengan `{ "parent_id": 6 }` atau `{ "parent_id": null }`.
5. Server memvalidasi dan memperbarui hanya `parent_id`.
6. Klien memuat ulang `/api/topology` dengan filter grup yang aktif, memilih kembali perangkat yang sama, dan menampilkan toast.

### Backend

- Tambah `PATCH /api/devices/<int:device_id>/uplink` dengan peran admin/operator.
- Body JSON hanya `parent_id` (bilangan bulat atau `null`).
- Validasi: perangkat ada, induk ada bila tidak null, bukan dirinya sendiri, dan tidak membentuk siklus.
- Logika siklus diambil dari `_validate_device` menjadi helper bersama agar tidak duplikat.
- Perubahan hanya menulis `parent_id` dan `updated_at`, tanpa menyentuh kredensial atau field lain.
- Tidak menjadwalkan ulang poller karena konfigurasi pemantauan tidak berubah.
- Audit `device.uplink` dengan nama perangkat dan nama uplink baru.
- Respons `{ "device": ... }` memakai bentuk publik `row_to_device`.
- Tambah `parent_name` pada node `/api/topology` lewat `LEFT JOIN devices` agar inspector tetap bisa menampilkan uplink yang berada di luar daftar terlihat.
- Perbarui `docs/route-map.baseline.txt` dengan rute baru.

### Data dan keadaan klien

- `topologyData` menyimpan node, edge, fiber link, total, dan status potong.
- Pilihan perangkat disimpan terpisah dari data agar bisa dipulihkan setelah muat ulang.
- Filter status, pencarian, dan toggle "Tanpa uplink" hanya menyaring node di klien. Edge hanya digambar bila kedua ujung terlihat.
- Jumlah "punya uplink" dihitung dari node yang dimuat dan punya `parent_id`.
- Bila `parent_id` menunjuk ke perangkat di luar daftar terlihat, node tetap dihitung punya uplink, tetapi garisnya tidak digambar. Inspector menampilkan `parent_name`.
- Perubahan uplink yang belum disimpan disimpan di state inspector. Muat ulang otomatis dilewati selama state itu ada.

### Aksesibilitas dan responsif

- Node SVG tetap `tabindex="0"`, `role="button"`, dan bisa dibuka dengan Enter atau Space.
- Setiap kontrol punya label yang terlihat atau `sr-only`. Status tidak hanya dibedakan lewat warna.
- Fokus terlihat jelas. Inspector dan tombol simpan mengumumkan hasil lewat `aria-live`.
- Hormati `prefers-reduced-motion`: animasi garis putus-putus dimatikan.
- Di layar kecil, alat panel membungkus, inspector turun ke bawah, dan kanvas tidak menyebabkan halaman melebar.
- Warna memakai token yang ada. Tidak ada warna baru, gradien baru, atau glow baru.

## Pengujian dan verifikasi

- Tes backend baru untuk endpoint uplink: sukses, `null`, diri sendiri, siklus, induk tidak ada, viewer ditolak, operator diterima, `parent_name` untuk induk di luar grup.
- `tests/test_uplink_cycle.py` tetap lulus.
- `pytest tests/ -q` lulus.
- `python tools/route_map.py rute.txt` dan baseline cocok.
- Uji manual di browser: keadaan kosong, kartu sintetis, pilih node, simpan relasi, tombol simpan nonaktif sebelum berubah, galat validasi, filter grup, filter status, pencarian, toggle tanpa uplink, hapus filter, keyboard, mobile, tema terang, tema gelap.
- Tidak ada error konsol.

## Keputusan yang diambil

- Memakai endpoint khusus `PATCH .../uplink`, bukan `PUT /api/devices/<id>`, supaya kredensial dan field lain tidak ikut dikirim atau berisiko tertimpa.
- Inspector selalu tampil di desktop dan turun ke bawah di mobile, bukan dialog.
- Pilihan uplink memakai node yang terlihat ditambah uplink saat ini. Perangkat di luar daftar memakai form lengkap lewat "Buka detail".
- Tidak ada deteksi topologi otomatis pada iterasi ini.
- Tata letak tetap satu baris per tingkat, tanpa pembungkusan baris baru, agar perubahan tetap kecil. Kanvas mendukung gulir horizontal.
- Tidak menambah library atau aset eksternal.
