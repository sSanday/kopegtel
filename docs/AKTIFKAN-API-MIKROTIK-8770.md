# Aktifkan API MikroTik di port 8770 (read-only)

Panduan ini untuk pembimbing/Tim IT yang memegang akses WinBox ke router
MikroTik `192.168.30.1` (RouterOS 6.48.3). Tujuannya: membuat user API
**read-only** dan memastikan API aktif di port **8770**.

> **Catatan penting:** port API bukan pengganti kredensial. Port 8770 hanya
> jalur koneksi; RouterOS tetap meminta login user + password. Ini sesuai
> implementasi `librouteros` yang dipakai NMS (`/login name=... password=...`).

## Status pengecekan (30 Nov 2026)

Dari laptop NMS `192.168.30.54`, port TCP 8770 **sudah terbuka**:

```text
Test-NetConnection 192.168.30.1 -Port 8770
TcpTestSucceeded : True
```

Jadi service API kemungkinan besar sudah aktif di 8770. Yang perlu dipastikan
adalah user read-only, password, dan pembatasan sumber akses.

## Diagnosis dari NMS (30 Nov 2026)

- Perangkat **Mikrotik Utama** (id 6, `192.168.30.1`) sudah dikonfigurasi di
  NMS: API aktif, **port 8770**, user **`nms-ro`**, SSL mati.
- Poller mencatat error **`auth_failed`** untuk layer fast/medium/slow —
  bukan `timeout` atau `unreachable`.
- Artinya: koneksi TCP ke port 8770 **sudah sampai** ke RouterOS, tetapi login
  user `nms-ro` ditolak. Ini bukti tambahan bahwa API RouterOS memerlukan
  user + password; port saja tidak cukup.
- Perbaikan: pastikan user `nms-ro` ada dengan policy `read,api`, lalu
  samakan password-nya dengan yang tersimpan di NMS. Kalau password direset,
  password di form perangkat NMS juga harus diperbarui.

## 1. Pesan singkat untuk pembimbing

> Selamat siang Pak/Bu, saya Sandi (magang NMS Kopegtel). Port API MikroTik
> `192.168.30.1` di 8770 sudah bisa dijangkau dari laptop NMS
> (`192.168.30.54`), dan NMS sudah dikonfigurasi memakai user `nms-ro` di port
> itu. Namun poller mencatat **`auth_failed`**, artinya koneksi sampai tetapi
> login ditolak. Mohon bantu memastikan user API read-only `nms-ro` ada dan
> password-nya sama dengan yang dipakai NMS, lalu membatasi aksesnya ke laptop
> NMS dengan perintah di bawah. API RouterOS tetap memerlukan user + password;
> port saja tidak cukup. Kalau password lama masih dipegang, gunakan password
> itu; kalau tidak, mohon set password baru dan sampaikan lewat kanal aman
> (bukan chat/email), nanti saya perbarui di NMS. Setelah dijalankan, mohon
> konfirmasi agar saya uji dari NMS.

## 2. Jalankan di WinBox

Buka **WinBox → New Terminal** (bisa juga WebFig → Terminal). Sebelum
mengubah apa pun, cek kondisi awal:

```routeros
/ip service print where name=api
/user print where name=nms-ro
```

Kalau `api` sudah `port=8770` dan `disabled=no`, berarti tinggal user/password.
Kalau port 8770 bentrok dengan service lain, cek
`/ip service print where port=8770` sebelum melanjutkan.

1. **Backup konfigurasi** (opsional tetapi disarankan):

   ```routeros
   /system backup save name=before-nms-api-8770
   ```

2. **Buat/update grup dan user read-only**, lalu aktifkan API di port 8770.
   Ganti `GANTI-PASSWORD-KUAT` dengan password yang akan dipakai NMS (ASCII,
   minimal 16 karakter; hindari `$`, `"`, dan `\` agar tidak bentrok dengan
   sintaks RouterOS). Kalau password lama di NMS masih
   diketahui, gunakan password itu agar tidak perlu mengubah NMS; kalau tidak,
   set password baru lalu perbarui di form perangkat (langkah 4). Ganti
   `192.168.30.0/24` bila sumber NMS berbeda; untuk paling ketat gunakan
   `192.168.30.54/32`.

   ```routeros
   :if ([:len [/user group find name="nms-ro"]] = 0) do={/user group add name="nms-ro" policy=read,api} else={/user group set [find name="nms-ro"] policy=read,api}

   :if ([:len [/user find name="nms-ro"]] = 0) do={/user add name="nms-ro" group="nms-ro" password="GANTI-PASSWORD-KUAT" address=192.168.30.0/24} else={/user set [find name="nms-ro"] group="nms-ro" password="GANTI-PASSWORD-KUAT" address=192.168.30.0/24}

   /ip service set api port=8770 disabled=no address=192.168.30.0/24

   /ip firewall filter remove [find comment="NMS API"]
   /ip firewall filter remove [find comment="NMS API 8770"]
   /ip firewall filter add chain=input protocol=tcp dst-port=8770 src-address=192.168.30.0/24 action=accept place-before=0 comment="NMS API 8770"
   ```

   Catatan:
   - Jika grup/user `nms-ro` sudah ada, perintah `:if` akan memperbaruinya,
     bukan menambah duplikat.
   - `/ip service set api ... address=...` **mengganti** daftar alamat yang
     diizinkan. Jika ada sistem lain yang memakai API, tambahkan IP/subnet
     mereka (pisahkan dengan koma) atau lewati baris `address=`.
   - Jika `place-before=0` ditolak versi RouterOS tertentu, jalankan ulang
     perintah `add` tanpa `place-before=0`, lalu buka
     **IP → Firewall → Filter** dan pindahkan rule `NMS API 8770` ke atas
     rule drop.
   - Password sebaiknya hanya diberikan lewat kanal aman, bukan chat/email.

3. **Verifikasi di router:**

   ```routeros
   /ip service print where name=api
   /user print where name=nms-ro
   /user group print where name=nms-ro
   /ip firewall filter print where comment="NMS API 8770"
   ```

   Yang diharapkan:
   - service `api`: `port=8770`, `address=192.168.30.0/24`, tidak disabled;
   - user `nms-ro` ada dan memakai grup `nms-ro`;
   - grup `nms-ro` memiliki policy `read,api` (bukan `write`);
   - rule firewall `NMS API 8770` ada di chain `input`, action `accept`.

   Jika sebelumnya `auth_failed` lalu berubah menjadi `timeout`/`unreachable`
   setelah script dijalankan, berarti `address=` atau rule firewall terlalu
   ketat; pastikan IP sumber NMS benar-benar ada di `192.168.30.0/24`.

Alternatif: unggah `docs/mikrotik-api-8770.rsc` (drag & drop ke menu **Files**
router), lalu jalankan:

```routeros
/import file-name=mikrotik-api-8770.rsc
```

File `.rsc` itu berisi perintah yang sama dan lebih mudah diulang.

## 3. Uji dari laptop NMS

Pastikan laptop berada di jaringan kantor (`192.168.30.54/24`), lalu:

```powershell
Test-NetConnection 192.168.30.1 -Port 8770
```

Hasil yang diharapkan: `TcpTestSucceeded : True`.

Uji login API (password akan ditanyakan, tidak muncul di layar):

```powershell
.\.venv\Scripts\python.exe -c "from getpass import getpass; from librouteros import connect; p=getpass('Password nms-ro: '); api=connect('192.168.30.1', username='nms-ro', password=p, port=8770); print(list(api('/system/identity/print'))); print(list(api('/system/resource/print'))); api.close()"
```

Jika berhasil, akan muncul identitas dan resource RouterOS. Jika gagal,
pesan `invalid user name or password` berarti user/password belum cocok;
`timeout`/`unreachable` berarti jalur jaringan/firewall belum terbuka.

## 4. Setel di aplikasi NMS

Aplikasi sudah mendukung port kustom, jadi **tidak perlu ubah kode**. Perangkat
id 6 di database NMS sudah memakai port **8770**, user **`nms-ro`**, dan SSL
mati. Yang perlu diperbarui biasanya hanya password-nya:

1. Buka NMS `http://127.0.0.1:5000`.
2. Masuk ke halaman **MikroTik** (atau form perangkat di Inventory/Monitoring)
   → pilih **Mikrotik Utama** → **Edit**.
3. Pastikan **Gunakan MikroTik RouterOS API (hanya baca)** tercentang.
4. Isi/konfirmasi:
   - **Port API**: `8770`
   - **Pengguna RouterOS**: `nms-ro`
   - **Kata sandi**: password yang baru diset pembimbing (wajib diisi ulang
     jika password di router baru direset)
   - **Pakai SSL**: mati (API biasa di 8770)
5. Simpan, lalu klik **Uji koneksi**. Hasil MikroTik harus `ok`/terhubung dan
   data `mt_system`/`mt_interfaces` mulai terisi setelah poll berikutnya.

Perangkat id 6 sudah tersimpan dengan port 8770; kalau port di router diubah
lagi, samakan nilainya di form ini. Jika IP perangkat berubah, aplikasi memang
meminta password dimasukkan ulang (kredensial lama tidak dikirim ke alamat
baru).

## 5. Rollback

Jika perlu membatalkan:

```routeros
/ip service disable api
/ip firewall filter remove [find comment="NMS API 8770"]
/user remove [find name="nms-ro"]
/user group remove [find name="nms-ro"]
```

Atau restore backup (mengembalikan seluruh konfigurasi ke saat backup dan
biasanya memicu reboot):

```routeros
/system backup load name=before-nms-api-8770
```

Hanya hapus user/grup `nms-ro` jika memang dibuat untuk NMS. Jangan menonaktifkan
service `api` jika ada sistem lain yang memakainya; cukup cabut user/rule NMS.

## 6. Keamanan

- User `nms-ro` hanya punya policy `read,api`; tidak bisa mengubah konfigurasi.
- Akses dibatasi `address=` pada user dan service, plus rule firewall.
- API biasa (8770) tidak terenkripsi. Gunakan hanya di LAN/VPN tepercaya;
  untuk akses dari luar kantor gunakan VPN/Tailscale, atau aktifkan API-SSL
  di port terpisah.
- Jangan membuka port API ke internet publik.
- Simpan password di password manager; jangan menaruhnya di chat, email, atau
  file yang ikut di-commit.
