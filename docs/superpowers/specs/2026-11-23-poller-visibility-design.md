# Design: Poller Visibility & Alasan Masalah (Opsi B)

**Tanggal:** 2026-11-23
**Status:** menunggu persetujuan
**Branch dasar:** `main`

## 1. Intent & Why

Pengguna tidak tahu mengapa perangkat berstatus "Terputus" atau kapan terakhir diperiksa. Poller berjalan di background tanpa visibilitas. Tujuan: memberi **kepercayaan** bahwa monitoring benar-benar bekerja, dengan menampilkan kapan perangkat terakhir diperiksa dan alasan masalahnya, plus status poller di dasbor.

## 2. Goals

- **G1**: Tabel perangkat menampilkan kolom "Terakhir diperiksa" (waktu relatif, mis. "2 menit lalu").
- **G2**: Perangkat offline menampilkan alasan masalah (mis. "tidak merespons ping", "SNMP timeout") — diambil dari `device_checks.detail_json` terakhir atau `metrics_error`.
- **G3**: Dasbor menampilkan panel status poller: worker aktif, interval bawaan, pemeriksaan terakhir, error terakhir.

## 3. Non-goals

- Tidak menampilkan log poller penuh (opsi C).
- Tidak mengubah mekanisme polling.
- Tidak menambah fitur monitoring baru.

## 4. Constraints

- Backend Python + Flask + SQLite.
- Frontend Vanilla JS.
- `device_checks` sudah menyimpan `detail_json` (reason per metode).
- `devices.metrics_error` sudah ada.
- Poller memakai APScheduler `BackgroundScheduler` dengan `MAX_WORKERS`.

## 5. Approaches (dipilih)

**Opsi B (Lengkap)**: kolom terakhir diperiksa + alasan masalah di tabel, panel status poller di dasbor.

**Mengapa bukan A/C**: A terlalu minimal (tanpa panel poller); C (log penuh) overkill untuk quick win.

## 6. Bagian yang sudah diputuskan

- `last_checked` & `check_reason` ditambahkan ke respons `/api/devices` dan `/api/devices/<id>` via join `device_checks` terakhir.
- Endpoint baru `/api/poller/status` mengembalikan `{workers, interval, last_check_at, last_error, scheduled_devices}`.
- Panel poller di dasbor: kartu kecil dengan 4 angka.
- Kolom "Terakhir diperiksa" ditambahkan di tabel inventaris & pemantauan (monitoring hosts).
- Alasan masalah ditampilkan sebagai sub-teks di bawah status perangkat.

## 7. Yang diserahkan ke builder

- Implementasi join `device_checks` terakhir di `db.query_devices` / `row_to_device`.
- Endpoint `/api/poller/status`.
- Panel poller di `dashboard.html` + `dashboard.js`.
- Kolom + alasan di `inventory.html`/`inventory.js` dan `monitoring.html`/`monitoring.js`.
- Test: `last_checked`/`check_reason` ada di respons API; poller status endpoint mengembalikan field yang benar.

## 8. Non-goals tambahan

- Tidak menampilkan log poller penuh.
- Tidak mengubah mekanisme polling.
- Tidak menambah fitur monitoring baru.