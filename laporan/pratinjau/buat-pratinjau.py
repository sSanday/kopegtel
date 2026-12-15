"""Buat pratinjau HTML berbentuk halaman PDF dari laporan KP Kopegtel.

Setiap halaman PDF dirender menjadi gambar JPEG dan disusun berurutan,
sehingga pratinjau tampil sama seperti file PDF aslinya.

Pemakaian:
    python laporan/pratinjau/buat-pratinjau.py
    python laporan/pratinjau/buat-pratinjau.py --pdf "F:\\Laporan\\Laporan_KP_Kopegtel_Malang.pdf"

Membutuhkan PyMuPDF: python -m pip install pymupdf
"""

from __future__ import annotations

import argparse
import base64
import shutil
from pathlib import Path

WORKSPACE_PREVIEW = Path(
    r"F:\Tugas Kuliah\Magang\kopegtel\laporan\pratinjau\laporan-kp.html"
)
ARCHIVE_PREVIEW = Path(r"F:\Laporan\pratinjau\laporan-kp.html")
DEFAULT_PDF = Path(r"F:\Laporan\Laporan_KP_Kopegtel_Malang.pdf")

TEMPLATE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Laporan KP Kopegtel Malang</title>
<style>
  :root {{ color-scheme: light; }}
  html {{ background: #525659; }}
  body {{ margin: 0; font-family: system-ui, "Segoe UI", Arial, sans-serif; }}
  .viewer-bar {{
    position: sticky; top: 0; z-index: 10;
    display: flex; align-items: center; gap: 14px;
    padding: 10px 18px; background: #323639; color: #f5f5f5;
    box-shadow: 0 1px 4px rgba(0, 0, 0, .35);
  }}
  .viewer-title {{ font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .viewer-meta {{ font-size: 12px; color: #b9bfc4; white-space: nowrap; }}
  .viewer-open {{
    margin-left: auto; color: #fff; text-decoration: none; font-size: 12px;
    border: 1px solid #6b7278; border-radius: 4px; padding: 5px 10px; white-space: nowrap;
  }}
  .viewer-open:hover {{ background: #4a5054; }}
  .pages {{ display: flex; flex-direction: column; align-items: center; gap: 22px; padding: 24px 12px 48px; }}
  .page {{
    width: 827px; max-width: 100%; margin: 0; background: #fff;
    box-shadow: 0 1px 7px rgba(0, 0, 0, .55); line-height: 0; scroll-margin-top: 64px;
  }}
  .page img {{ display: block; width: 100%; height: auto; }}
  @media (max-width: 640px) {{
    .pages {{ padding: 14px 0 28px; gap: 12px; }}
    .page {{ box-shadow: none; }}
    .viewer-meta {{ display: none; }}
  }}
  @media print {{
    html, body {{ background: #fff; }}
    .viewer-bar {{ display: none; }}
    .pages {{ display: block; padding: 0; }}
    .page {{ width: auto; box-shadow: none; break-after: page; }}
    .page:last-child {{ break-after: auto; }}
  }}
</style>
</head>
<body>
<header class="viewer-bar">
  <div class="viewer-title">Laporan KP Kopegtel Malang</div>
  <div class="viewer-meta">{page_count} halaman PDF</div>
  <a class="viewer-open" href="../Laporan_KP_Kopegtel_Malang.pdf" target="_blank" rel="noopener">Buka PDF</a>
</header>
<main class="pages">
{cards}
</main>
</body>
</html>
"""


def build_preview(pdf: Path, out: Path, dpi: int = 100, quality: int = 85) -> int:
    import pymupdf

    doc = pymupdf.open(pdf)
    pages: list[tuple[int, int, int, str]] = []
    for number, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
        data = pix.tobytes("jpeg", jpg_quality=quality)
        pages.append(
            (number, pix.width, pix.height, base64.b64encode(data).decode("ascii"))
        )

    cards = "\n".join(
        f'<figure class="page" id="hal-{number}">'
        f'<img src="data:image/jpeg;base64,{data}" alt="Halaman {number}" '
        f'width="{width}" height="{height}"></figure>'
        for number, width, height, data in pages
    )
    html = TEMPLATE.format(page_count=len(pages), cards=cards)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")
    return len(pages)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF, help="File PDF sumber")
    parser.add_argument("--dpi", type=int, default=100, help="Resolusi render halaman")
    parser.add_argument("--quality", type=int, default=85, help="Kualitas JPEG (1-95)")
    args = parser.parse_args()

    if not args.pdf.exists():
        raise SystemExit(f"PDF tidak ditemukan: {args.pdf}")

    count = build_preview(args.pdf, WORKSPACE_PREVIEW, args.dpi, args.quality)
    ARCHIVE_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(WORKSPACE_PREVIEW, ARCHIVE_PREVIEW)

    size_mb = WORKSPACE_PREVIEW.stat().st_size / 1024 / 1024
    print(f"Pratinjau dibuat: {WORKSPACE_PREVIEW}")
    print(f"Salinan arsip:    {ARCHIVE_PREVIEW}")
    print(f"{count} halaman, {size_mb:.2f} MB")


if __name__ == "__main__":
    main()
