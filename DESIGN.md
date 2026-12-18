# DESIGN.md — NMS Kopegtel

Sistem desain **Calm Obsidian Telemetry v2** untuk ruang kendali jaringan (NOC) dan teknisi lapangan.
Arah: terang seperti kertas krem, gelap seperti obsidian maroon. Tenang, padat data, tanpa dekorasi yang mengalahkan telemetri.

Dial: **ENERGY 2 / RHYTHM 2 / MOTION 1**. Gerak hanya untuk umpan balik hover, focus, tekan, dan transisi panel/dialog.

## 1. Prinsip

- **Tenang dan presisi.** Bidang datar berlapis (`--bg` → `--panel` → `--panel-2`), border hairline 1px, sudut lembut. Tanpa blob gradien, glassmorphism, glow neon, atau bayangan berat.
- **Data dulu.** Angka metrik, status perangkat, dan alarm adalah fokus. Kartu KPI seragam dan kartu dekoratif dihindari; metrik disusun sebagai ledger berharga.
- **Satu identitas.** Maroon Kopegtel sebagai aksi/identitas, emas/tembaga sebagai aksen sekunder; logo resmi `assets/img/kopegtel-malang.png` (sidebar ±42 px, login 72 px, mobile 38 px).
- **Motif identitas.** Jalinan topologi jaringan (`.mesh`) hanya di panel masuk; topologi interaktif di halaman Pemantauan memakai SVG nyata, bukan hiasan.
- **Vanilla saja.** HTML5, CSS3, ES6+. Tanpa framework, CDN, atau font eksternal.

## 2. Token dan tema

`assets/css/tokens.css` satu-satunya sumber nilai (dimuat sebagai `tokens.css?v=5` di semua halaman). Tema mengikuti `prefers-color-scheme`; override lewat `<html data-theme="light|dark">` (dipakai pratinjau/mock). Jangan menyalin nilai token ke CSS komponen.

| Peran | Terang | Gelap |
|---|---|---|
| Kanvas `--bg` | `#f6f2ed` | `#0b0507` |
| Panel `--panel` | `#fffdfa` | `#170b11` |
| Sub-panel `--panel-2` | `#f1eae2` | `#211018` |
| Teks `--ink` | `#211a1a` | `#f7f1ec` |
| Teks redup `--muted` | `#6a5d57` | `#b09f96` |
| Aksen/aksi `--accent` | `#7a1226` | `#d9b36c` |
| Aksen sekunder `--accent-2` | `#8a6128` | `#ff4d6d` |
| Tombol terisi `--accent-fill-a` | `#7a1226` (hover `#8e1b33`) | `#7a1226` |
| Berhasil `--ok` | `#0f766e` | `#10b981` |
| Waspada `--warn` | `#925c00` | `#f59e0b` |
| Kritis `--danger` | `#c0264a` | `#f43f5e` |
| Pemeliharaan `--maintenance` | `#6d28d9` | `#8b5cf6` |
| Idle `--idle` | `#55657c` | `#94a3b8` |

- Tombol terisi memakai `--accent-fill-a` (maroon) dan teks `--on-accent` di kedua tema; `--accent` gelap (emas) hanya untuk teks, ikon, garis, dan fokus.
- Permukaan transparan `--surface-1..5`, garis `--line`/`--line-strong`, dan `--field-line` (kontras ≥ 3:1) untuk kontrol formulir.
- Radius: `--radius-xl` 18px (card login) · `--radius-lg` 14px (panel/dialog) · `--radius-md` 10px · `--radius-sm` 8px (input/tombol) · `--radius-pill` 999px.
- Gerak: `--dur` 0.18s, `--ease` `cubic-bezier(0.16, 1, 0.3, 1)`.

## 3. Tipografi

- Judul & display: `--font-display` (Bahnschrift → Segoe UI Semibold → system-ui). Judul topbar `.topbar__title` 1.6rem/700, judul panel `.panel__title` 1rem/600, judul card login 1.5rem/700.
- Antarmuka: `--font` (Segoe UI → system-ui).
- Telemetri: `--mono` (Cascadia Mono/Consolas) untuk IP, port, angka, jam, redaman dB/dBm, OID.
- `font-variant-numeric: tabular-nums` untuk angka KPI, jam, dan metrik.
- Tanpa kicker/eyebrow di atas judul. Tanpa label kapital bertracking lebar (uppercase + letter-spacing) kecuali nama merek/logo.
- Paragraf bantuan maksimal ~62–64ch. Tidak ada font web yang dimuat (deployment internal/offline).

## 4. Layout dan halaman

- **Shell operasional** (`dashboard.html`, `monitoring.html`, dan seluruh halaman modul): grid `.shell` `252px + 1fr` pada ≥1024px; di bawahnya sidebar menjadi off-canvas dengan tombol hamburger. Sidebar sticky dengan logo, grup navigasi, penanda jumlah masalah, kartu pengguna, dan tombol Keluar.
- Konten utama `.main` `max-width: 1440px`, padding `24px 30px 40px`, topbar sticky dengan judul, subjudul, `#refresh`, dan `#clock`.
- Setiap halaman memakai kelas body `page-<nama>` (mis. `page-alerts`, `page-fiber`, `page-traffic`, `page-login`); seluruh gaya halaman ditulis sebagai blok terpisah di `assets/css/dashboard.css` (dimuat `?v=53`) di area v2 sebelum `@media (prefers-reduced-motion: reduce)`.
- **Dasbor**: komposisi `.overview` asimetris — rel status perangkat + legenda, ledger metrik, modul Fiber/MikroTik — diikuti strip status poller dan grid perangkat/aktivitas. Efek kursor `.pointer-aura`/`.pointer-ring` dinonaktifkan.
- **Pemantauan**: tab hash (`#hosts`, `#map`, `#services`, `#events`), ledger keparahan (`.sev-ledger`), dan kanvas topologi dalam `.map-scroll` yang menggulir horizontal (SVG min. 818px) agar node tidak mengecil di layar sempit.
- **Fiber/MikroTik**: tab garis bawah; tabel dan grafik memakai pola v2; dialog detail lebar `sheet-dialog--wide`.
- **Lalu lintas**: toolbar `.flow-toolbar` berisi tab garis bawah `.flow-tabs` dan filter eksporter/rentang; panel grafik `.flow-grid`, bar `.flow-bars`, dan `.flow-note`.
- **Laporan**: tab garis bawah; filter panel rata kanan; tabel `.mon-table` dengan `.cell-link`/`.log-detail`.
- **Halaman autentikasi** (`index.html`, `ganti-password.html`): `assets/css/login.css?v=15`. Login dua kolom: panel merek bergradien lembut `--panel-deep-*` dengan daftar fitur bergaris tipis, dan panel kanan berkanvas `--bg` dengan kartu `--panel` (max-width 404px). `ganti-password.html` memakai kanvas penuh dengan kartu terpusat. Di ≤1020px panel merek menjadi header tipis (logo + wordmark).

## 5. Komponen

1. **Topbar & header halaman.** `.topbar` sticky dengan hairline bawah, tanpa blur berat; aksi kanan (`Muat ulang`, jam) memakai tombol/chip yang sama dengan modul.
2. **Tab garis bawah.** `.page-tabs` (juga `.mt-tabs`, `.flow-tabs`) berupa deretan tombol teks dengan indikator 2px `--accent` di bawah tab aktif; `role="tab"`, `aria-selected`, sinkron dengan hash/`data-tab`. Tidak memakai pill.
3. **Ledger statistik.** `.stats` berupa grid sel berharga (4 sel; `.sev-ledger` 5 sel; `.fleet-ledger`/`.map-ledger` 4 sel) dengan pemisah hairline, label kecil redup, nilai display besar, dan titik warna status — bukan kartu KPI terpisah. Di ≤1100px menyusun 2 kolom, ≤640px padat.
4. **Panel.** `.panel` berlatar `--panel`, hairline `--line`, radius 14px; `.panel__head` menyatukan judul, subjudul, dan aksi/filter; `.panel__head--stack` untuk header yang perlu wrap. `.panel__head .filters` rata kanan dengan `flex: 1 1 <basis>px; justify-content: flex-end`.
5. **Tabel.** `.mon-table` di dalam `.table-wrap` (`overflow-x: auto`). Header sentence-case redup (`.th--sentence`), padding sel v2 `0.72rem` dengan tepi pertama/terakhir `1.25rem`, angka rata kanan (`.num`), tautan sel `.cell-link` + `.cell-sub`, baris kosong `.empty-row`, aksi `.row-actions` rapat. Kolom teks panjang boleh wrap; kolom kode/angka `nowrap`. Tabel link fiber memakai `min-width: 880px` + wrap kolom nama agar 10 kolom muat di desktop 1440px.
6. **Dialog `<dialog class="sheet-dialog">`.** Form tambah/edit; `.sheet-dialog--wide` (min(1040px, 100vw−2rem)) untuk detail port/link dengan grafik dan rincian langkah. Tutup lewat tombol, `Esc`, dan klik backdrop; di layar sempit menjadi bottom sheet.
7. **Grafik SVG.** `.chart` memakai `viewBox` asli (Fiber `0 0 640 190`, MikroTik `0 0 600 170`) dan `width: 100%; height: auto; aspect-ratio` sehingga melebar penuh di dialog. Garis utama `--accent`, garis pembanding `--accent-2`, area fill ±12%, grid putus-putus.
8. **Formulir.** `.admin-form`/`.admin-field` untuk form admin; target sentuh ≥44px di layar sentuh. Fokus input memakai border `--accent` + ring 2px; `aria-invalid="true"` memakai `--danger`. Catatan `.form-note`, `.hint-bar`, `.note-info`, dan `.flow-note` memakai border kiri aksen tipis.
9. **Badge status.** `.status` = pill netral: teks `--ink-soft`, latar 8% warna status, ring 20%, titik 6px warna status. Varian `.sev` untuk keparahan memakai teks berwarna + titik. Tidak memakai glow.
10. **Tombol.** `.btn` (primary maroon), `.btn--ghost` (hairline), `.btn--sm`; `:focus-visible` selalu terlihat; disabled menurunkan saturasi.
11. **Login.** Kartu `.card`, input 50px, tombol penuh 50px, toggle sandi 38px (44px di layar sentuh), badge build sentence-case dengan titik status; daftar fitur bergaris tipis (tanpa kartu berbingkai).
12. **Aksesibilitas.** Pertahankan `.skip-link`, `aria-live`, `aria-expanded`, `aria-selected`, dan ring fokus; `prefers-reduced-motion` mematikan animasi/transisi.

## 6. Bahasa dan judul

- Semua teks UI berbahasa Indonesia, kalimat aktif dan ringkas.
- `<title>` memakai pemisah `·`: `Kejadian · NMS Kopegtel`.
- Istilah baku: Dasbor, Pemantauan, Layanan, Fiber, MikroTik, Lalu lintas, Kejadian, Inventaris, Pengumpulan Data, Notifikasi, Aturan aksi, Template pesan, Kanal notifikasi, Eskalasi, Pengguna, Administrasi, Profil.
- Empty state menyebut kondisi dan satu langkah berikutnya.

## 7. Larangan

- Jangan ubah `id`, `name`, `data-view`, `data-tab`, `data-range`, `value`, atau struktur `<tbody>`/`<select>` yang dipakai JS di `assets/js/`.
- Jangan hapus fitur atau ubah logika bisnis; jangan menulis ulang `dashboard.css` sekaligus.
- Jangan tambah framework, CDN, atau font eksternal.
- Jangan pakai atribut `style="..."` di HTML statis; pindahkan ke class CSS.
- Jangan pakai palet lama (mint/cobalt), preview hijau/lime, kartu KPI identik, label kapital bertracking lebar, blob gradien, glassmorphism, atau glow neon.
- Jangan menambah query version bump tanpa perubahan berkas; setiap blok baru di `dashboard.css` diikuti bump `?v=` di semua halaman pemakainya.
