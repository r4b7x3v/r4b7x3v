#!/usr/bin/env python3
import argparse
import base64
import datetime as dt
import pathlib
import re
import urllib.request

LEVEL_COLORS = {
    0: ("#111318", "#1B1F27"),
    1: ("#0E4429", "#145A36"),
    2: ("#16793D", "#1E964D"),
    3: ("#1DB954", "#27D665"),
    4: ("#2EE66B", "#52F287"),
}

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch_html(username: str) -> str:
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "github-profile-contribution-chart/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_contributions(html_text: str):
    total_match = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html_text)
    total_str = total_match.group(1) if total_match else "0"

    raw_cells = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"',
        html_text,
    )
    day_map = {}
    for date_str, lvl_str in raw_cells:
        day_map[dt.date.fromisoformat(date_str)] = min(4, max(0, int(lvl_str)))

    if not day_map:
        today = dt.date.today()
        for offset in range(365):
            day_map[today - dt.timedelta(days=offset)] = 0

    return total_str, sorted(day_map.items())


def build_svg(total_str: str, days: list[tuple[dt.date, int]], font_b64: str) -> str:
    first_date = days[0][0]
    first_dow = (first_date.weekday() + 1) % 7
    grid_start = first_date - dt.timedelta(days=first_dow)

    last_date = days[-1][0]
    total_weeks = ((last_date - grid_start).days // 7) + 1
    if total_weeks > 53:
        grid_start += dt.timedelta(days=(total_weeks - 53) * 7)
        days = [(d, lvl) for d, lvl in days if d >= grid_start]

    grid_x = 66
    grid_y = 78
    cell = 12
    pitch = 15

    cells_svg = []
    month_labels_svg = []
    seen_months = set()
    last_month_x = -100

    for d, lvl in days:
        week_idx = (d - grid_start).days // 7
        dow = (d.weekday() + 1) % 7
        cx = grid_x + week_idx * pitch
        cy = grid_y + dow * pitch

        month_key = (d.year, d.month)
        if month_key not in seen_months and d.day <= 7:
            seen_months.add(month_key)
            if cx - last_month_x >= 34:
                month_labels_svg.append(
                    f'    <text x="{cx}" y="66" class="ui-font" font-size="10" font-weight="500" fill="#6D7584">{MONTHS[d.month - 1]}</text>'
                )
                last_month_x = cx

        fill_c, stroke_c = LEVEL_COLORS[lvl]
        if lvl == 0:
            cells_svg.append(
                f'    <rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="3" fill="{fill_c}" stroke="{stroke_c}" stroke-width="0.6"/>'
            )
        else:
            glow_attr = ' filter="url(#cellGlow)"' if lvl >= 3 else ""
            delay = f"{(week_idx % 7) * 0.35:.2f}s"
            cells_svg.append(
                f'    <rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="3" fill="{fill_c}" stroke="{stroke_c}" stroke-width="0.7"{glow_attr}>'
                f'<animate attributeName="opacity" values="0.82;1;0.82" dur="3.2s" begin="{delay}" repeatCount="indefinite"/>'
                f"</rect>"
            )

    font_face = ""
    if font_b64:
        font_face = f'''    @font-face {{
      font-family: "Plus Jakarta Sans";
      font-style: normal;
      font-weight: 400 800;
      src: url("data:font/woff2;base64,{font_b64}") format("woff2");
    }}'''

    plural = "contribution" if total_str == "1" else "contributions"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="206" viewBox="0 0 900 206" fill="none" role="img" aria-label="GitHub contribution chart: {total_str} {plural} in the last year">
  <title>GitHub Contributions — {total_str} {plural} in the last year</title>
  <defs>
    <radialGradient id="chartGlowLeft" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(120 35) scale(220 110)">
      <stop offset="0%" stop-color="#1DB954" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chartGlowRight" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(800 175) scale(240 120)">
      <stop offset="0%" stop-color="#5372B8" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <filter id="cellGlow" x="-45%" y="-45%" width="190%" height="190%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="898" height="204" rx="16"/>
    </clipPath>
  </defs>
  <style>
{font_face}
    .ui-font {{
      font-family: "Plus Jakarta Sans", "Avenir Next", "Segoe UI", sans-serif;
    }}
  </style>
  <g clip-path="url(#cardClip)">
    <rect x="0" y="0" width="900" height="206" fill="#000000"/>
    <rect x="0" y="0" width="900" height="206" fill="url(#chartGlowLeft)"/>
    <rect x="0" y="0" width="900" height="206" fill="url(#chartGlowRight)"/>
  </g>
  <rect x="1" y="1" width="898" height="204" rx="16" stroke="#1E1E1E" stroke-width="1"/>
  <g>
    <circle cx="35" cy="33" r="3.5" fill="#1DB954">
      <animate attributeName="opacity" values="0.45;1;0.45" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <text x="48" y="37.5" class="ui-font" font-size="14" font-weight="700" letter-spacing="-0.2" fill="#FFFFFF">Contributions</text>
    <text x="155" y="37.5" class="ui-font" font-size="12" font-weight="500" fill="#7A8291">{total_str} {plural} in the last year</text>
    <text x="760" y="37" text-anchor="end" class="ui-font" font-size="10.5" font-weight="500" fill="#6D7584">Less</text>
    <rect x="768" y="28" width="10" height="10" rx="2.5" fill="#111318" stroke="#1B1F27" stroke-width="0.6"/>
    <rect x="782" y="28" width="10" height="10" rx="2.5" fill="#0E4429"/>
    <rect x="796" y="28" width="10" height="10" rx="2.5" fill="#16793D"/>
    <rect x="810" y="28" width="10" height="10" rx="2.5" fill="#1DB954"/>
    <rect x="824" y="28" width="10" height="10" rx="2.5" fill="#2EE66B"/>
    <text x="870" y="37" text-anchor="end" class="ui-font" font-size="10.5" font-weight="500" fill="#6D7584">More</text>
  </g>
  <g>
{chr(10).join(month_labels_svg)}
  </g>
  <g class="ui-font" font-size="9.5" font-weight="500" fill="#5A6170">
    <text x="30" y="{grid_y + 1 * pitch + 9.5}">Mon</text>
    <text x="30" y="{grid_y + 3 * pitch + 9.5}">Wed</text>
    <text x="30" y="{grid_y + 5 * pitch + 9.5}">Fri</text>
  </g>
  <g>
{chr(10).join(cells_svg)}
  </g>
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default="r4b7x3v")
    parser.add_argument("--html")
    parser.add_argument("--font", default="assets/fonts/font.woff2")
    parser.add_argument("--out", default="assets/chart.svg")
    args = parser.parse_args()

    html_text = pathlib.Path(args.html).read_text(encoding="utf-8") if args.html else fetch_html(args.username)
    total_str, days = parse_contributions(html_text)

    font_path = pathlib.Path(args.font)
    font_b64 = base64.b64encode(font_path.read_bytes()).decode("ascii") if font_path.exists() else ""

    svg = build_svg(total_str, days, font_b64)
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
