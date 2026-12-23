#!/usr/bin/env python3
"""Generate assets/calendar.svg: kalender kontribusi GitHub satu visual bersih.

Sumber data: ghchart.rshah.org (SVG kalender kontribusi publik).
Tiap sel di SVG sumber punya atribut data-score 0-4, jadi warna
ditetapkan ulang per skor, bukan menebak gradasi bawaan layanan:

    0 (tidak ada commit)  #21262d  abu gelap
    1                     #164e63  cyan gelap
    2                     #0891b2  cyan
    3                     #22d3ee  cyan cerah
    4 (paling banyak)     #67e8f9  cyan paling cerah

Label bulan/hari diganti #7d8590 agar terbaca di tema gelap dan terang.
Latar dibiarkan transparan supaya menyatu dengan halaman profil.

Pemakaian:
    python3 .github/scripts/update_calendar.py [username]

Username diambil dari argumen, env GITHUB_USERNAME, atau
GITHUB_REPOSITORY_OWNER (diisi otomatis GitHub Actions).
Output: assets/calendar.svg relatif terhadap root repo.
"""

import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

PALETTE = {
    "0": "#21262d",  # kosong: abu gelap
    "1": "#164e63",
    "2": "#0891b2",
    "3": "#22d3ee",
    "4": "#67e8f9",  # commit terbanyak: cyan paling cerah
}
LABEL_COLOR = "#7d8590"
SOURCE_URL = "https://ghchart.rshah.org/{username}"


def fetch_svg(username: str) -> str:
    request = urllib.request.Request(
        SOURCE_URL.format(username=username),
        headers={"User-Agent": "profile-calendar-updater"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def recolor(svg: str, username: str) -> str:
    # Warna sel per data-score (0-4), bukan per warna bawaan layanan.
    svg, cells = re.subn(
        r'style="fill:#[0-9A-Fa-f]{6};[^"]*"\s+data-score="([0-4])"',
        lambda m: cell_color_with_score(m),
        svg,
    )
    if cells < 300:
        raise SystemExit(f"Sel kalender terlalu sedikit ({cells}); sumber berubah?")
    # Sudut sel sedikit membulat, tanpa crispedges.
    svg = svg.replace('width="10" height="10"/>', 'width="10" height="10" rx="2"/>')
    # Label bulan/hari: abu yang terbaca di tema gelap dan terang.
    svg = re.sub(r'(<text style="fill:)#[0-9A-Fa-f]{6}', rf"\g<1>{LABEL_COLOR}", svg)
    # Judul aksesibilitas.
    svg = re.sub(
        r"(<svg[^>]*>)",
        rf"\1<title>Kalender commit {username}</title>",
        svg,
        count=1,
    )
    ET.fromstring(svg)  # validasi XML sebelum ditulis
    return svg


def cell_color_with_score(match: re.Match) -> str:
    score = match.group(1)
    return f'style="fill:{PALETTE[score]};" data-score="{score}"'


def main() -> None:
    username = (
        (sys.argv[1] if len(sys.argv) > 1 else "")
        or os.environ.get("GITHUB_USERNAME", "")
        or os.environ.get("GITHUB_REPOSITORY_OWNER", "")
    ).strip()
    if not username:
        raise SystemExit("Username kosong: beri argumen atau env GITHUB_USERNAME.")
    svg = recolor(fetch_svg(username), username)
    output = Path("assets/calendar.svg")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg, encoding="utf-8")
    print(f"{output} ditulis untuk {username} ({len(svg)} byte)")


if __name__ == "__main__":
    main()
