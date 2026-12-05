"""Builds the animated SVGs in ../assets.

Fonts are subset to the glyphs each SVG uses and embedded as base64 woff2,
because GitHub renders README images in a sandbox that can't load web fonts.

    pip install fonttools brotli
    python scripts/build.py
"""
import base64
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent / "assets"
FONTS = {
    "Sans": "dm-sans-400-700-normal.woff2",
    "Mono": "dm-mono-400-normal.woff2",
    "Serif": "libre-baskerville-400-italic.woff2",
}

THEMES = {
    "dark": dict(bg="#0a0a0a", fg="#ededed", muted="#8a8f98", faint="#2a2a2a",
                 accent="#a9c4d6", panel="#111111", live="#7ee2a8"),
    "light": dict(bg="#f7f6f2", fg="#111111", muted="#6b6f76", faint="#dcdad2",
                  accent="#4f7489", panel="#efede6", live="#1f9d55"),
}

MONO_ADV = 0.6  # DM Mono advance width, in em


# ---------------------------------------------------------------- fonts ----

def font_face(family: str, text: str) -> str:
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.drop_tables += ["DSIG"]
    font = TTFont(ROOT / "fonts" / FONTS[family])
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:{family};"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")


def with_fonts(svg: str) -> str:
    """Embed only the glyphs each font family actually uses."""
    used = {f: set() for f in FONTS}
    for m in re.finditer(r'class="([^"]*)"[^>]*>([^<]*)<', svg):
        classes, text = m.group(1).split(), m.group(2)
        fam = "Mono" if "m" in classes else "Serif" if "s" in classes else "Sans"
        used[fam].update(text.replace("&amp;", "&").replace("&lt;", "<"))
    faces = "".join(font_face(f, "".join(chars)) for f, chars in used.items() if chars)
    return svg.replace("/*FONTS*/", faces)


def write(name: str, svg: str) -> None:
    out = ASSETS / name
    out.write_text(with_fonts(svg), encoding="utf-8")
    print(f"{name:28} {out.stat().st_size / 1024:6.1f} KB")


BASE_CSS = """/*FONTS*/
text{font-family:Sans,Arial,sans-serif}
.m{font-family:Mono,monospace}
.s{font-family:Serif,Georgia,serif;font-style:italic}
"""


def t(x, y, s, cls="", **attrs) -> str:
    extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<text x="{x}" y="{y}" class="{cls}"{extra}>{escape(s)}</text>'


# ----------------------------------------------------------------- hero ----

ROLES = [
    "full-stack developer",
    "next.js · react native · supabase",
    "learning aws, one course at a time",
    "shipping fast, fixing faster.",
]


def typing(x, y, size, color, roles, slot=4.0, type_s=1.5, del_s=0.5):
    """Type each role, hold, delete; one shared cursor follows the text."""
    total = slot * len(roles)
    cw = size * MONO_ADV
    els, cursor_times, cursor_vals = [], [], []
    for i, role in enumerate(roles):
        n, start = len(role), i * slot
        times, vals = [0.0], [0.0]
        for k in range(1, n + 1):
            times.append(start + type_s * k / n)
            vals.append(k * cw)
        times.append(start + slot - del_s)
        vals.append(n * cw)
        for k in range(n - 1, -1, -2):
            times.append(start + slot - del_s + del_s * (n - k) / n)
            vals.append(max(k, 0) * cw)
        times.append(start + slot)
        vals.append(0.0)
        # normalise, keep strictly increasing
        pts, last = [], -1.0
        for tm, v in zip(times, vals):
            tm = max(tm, last + 1e-4)
            pts.append((tm, v))
            last = tm
        if pts[-1][0] < total:
            pts.append((total, 0.0))
        cursor_times += [p[0] for p in pts if start <= p[0] <= start + slot]
        cursor_vals += [p[1] for p in pts if start <= p[0] <= start + slot]
        kt = ";".join(f"{p[0] / total:.4f}" for p in pts)
        vs = ";".join(f"{p[1]:.1f}" for p in pts)
        els.append(
            f'<clipPath id="r{i}"><rect x="{x}" y="{y - size}" width="0" height="{size * 1.4}">'
            f'<animate attributeName="width" values="{vs}" keyTimes="{kt}" dur="{total}s" '
            f'calcMode="discrete" repeatCount="indefinite"/></rect></clipPath>'
            f'<g clip-path="url(#r{i})">{t(x, y, role, "m", fill=color, font_size=size)}</g>'
        )
    # cursor
    seen, pts = set(), []
    for tm, v in sorted(zip(cursor_times, cursor_vals)):
        key = round(tm, 4)
        if key in seen:
            continue
        seen.add(key)
        pts.append((tm, v))
    if pts[0][0] > 0:
        pts.insert(0, (0.0, 0.0))
    pts[-1] = (total, pts[-1][1])
    kt = ";".join(f"{p[0] / total:.4f}" for p in pts)
    vs = ";".join(f"{x + p[1] + 2:.1f}" for p in pts)
    els.append(
        f'<rect class="cur" y="{y - size + 2}" width="{size * 0.55}" height="{size * 1.1}" fill="{color}">'
        f'<animate attributeName="x" values="{vs}" keyTimes="{kt}" dur="{total}s" '
        f'calcMode="discrete" repeatCount="indefinite"/></rect>'
    )
    return "\n".join(els)


def hero(c):
    W, H = 1200, 500
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Sam Richmond Go — full-stack developer based in Imus, Cavite, Philippines">
<style>{BASE_CSS}
.up{{opacity:0;animation:up .9s cubic-bezier(.2,.7,.2,1) forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(28px)}}to{{opacity:1;transform:none}}}}
.fade{{opacity:0;animation:fade 1s ease forwards}}
@keyframes fade{{to{{opacity:1}}}}
.ring{{transform-origin:center;transform-box:fill-box;animation:ring 2s ease-out infinite}}
@keyframes ring{{0%{{transform:scale(1);opacity:.7}}100%{{transform:scale(3.2);opacity:0}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.draw{{stroke-dasharray:1200;stroke-dashoffset:1200;animation:draw 1.6s .2s cubic-bezier(.6,0,.2,1) forwards}}
.vdraw{{stroke-dasharray:300;stroke-dashoffset:300;animation:draw 1.2s .9s ease forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.grain{{animation:drift 9s ease-in-out infinite alternate}}
@keyframes drift{{to{{transform:translate(-40px,10px)}}}}
</style>
<defs>
  <radialGradient id="glow" cx="78%" cy="18%" r="60%">
    <stop offset="0" stop-color="{c['accent']}" stop-opacity=".16"/>
    <stop offset="1" stop-color="{c['accent']}" stop-opacity="0"/>
  </radialGradient>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
    <circle cx="1" cy="1" r="1" fill="{c['muted']}" opacity=".18"/>
  </pattern>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>
</defs>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{c['bg']}"/>
  <rect class="grain" x="0" y="0" width="{W + 80}" height="{H}" fill="url(#dots)"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="20" fill="none" stroke="{c['faint']}"/>

<g class="fade">
  {t(56, 58, "SRG", "", fill=c['fg'], font_size=22, font_weight=700, letter_spacing=-1)}
  <circle cx="110" cy="51" r="3.5" fill="{c['fg']}"/>
  {t(600, 57, "SHIROE28  /  README  /  2026", "m", fill=c['muted'], font_size=13, letter_spacing=2, text_anchor="middle")}
  <circle cx="954" cy="52" r="4.5" fill="{c['live']}"/>
  <circle class="ring" cx="954" cy="52" r="4.5" fill="none" stroke="{c['live']}" stroke-width="1.5"/>
  {t(970, 57, "AVAILABLE FOR WORK ↗", "m", fill=c['fg'], font_size=13, letter_spacing=2)}
</g>
<line class="draw" x1="56" y1="86" x2="{W - 56}" y2="86" stroke="{c['faint']}"/>

{t(56, 134, "01 — INTRODUCTION", "m fade", fill=c['muted'], font_size=13, letter_spacing=2, style="animation-delay:.3s")}
<g style="letter-spacing:-6px">
  <g class="up" style="animation-delay:.35s">{t(50, 238, "SAM", "", fill=c['fg'], font_size=118, font_weight=700)}</g>
  <g class="up" style="animation-delay:.5s">{t(50, 338, "RICHMOND", "", fill=c['fg'], font_size=118, font_weight=700)}</g>
</g>
<g class="up" style="animation-delay:.7s">{t(58, 448, "GO", "s", fill=c['accent'], font_size=124)}</g>

<line class="vdraw" x1="780" y1="128" x2="780" y2="420" stroke="{c['faint']}"/>
<g class="fade" style="animation-delay:1s">
  {t(812, 140, "BASED IN", "m", fill=c['muted'], font_size=12, letter_spacing=2)}
  {t(812, 172, "Imus, Cavite", "", fill=c['fg'], font_size=22, font_weight=600)}
  {t(812, 200, "Philippines", "", fill=c['fg'], font_size=22, font_weight=600)}

  {t(812, 254, "Making useful digital products", "", fill=c['muted'], font_size=17)}
  {t(812, 280, "from a rough idea to a working", "", fill=c['muted'], font_size=17)}
  {t(812, 306, "experience.", "", fill=c['muted'], font_size=17)}

  {t(812, 370, "$ whoami", "m", fill=c['muted'], font_size=13)}
</g>
<g class="fade" style="animation-delay:1.3s">
{typing(812, 400, 14, c['accent'], ROLES)}
</g>
<g class="fade" style="animation-delay:1.2s">
  {t(56, H - 30, "Full-stack developer · web + mobile · backend + hardware-to-software", "m", fill=c['muted'], font_size=12, letter_spacing=1)}
  {t(W - 56, H - 30, "SCROLL ↓", "m", fill=c['muted'], font_size=12, letter_spacing=2, text_anchor="end")}
</g>
</svg>'''


# ------------------------------------------------------- section titles ----

def section(c, num, label, line1, line2, note):
    W, H = 1200, 190
    note_lines = "".join(
        t(800, 128 + i * 24, ln, "", fill=c['muted'], font_size=16) for i, ln in enumerate(note)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{escape(label)} — {escape(line1)} {escape(line2)}">
<style>{BASE_CSS}
.up{{opacity:0;animation:up .9s cubic-bezier(.2,.7,.2,1) forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
.draw{{stroke-dasharray:1300;stroke-dashoffset:1300;animation:draw 1.4s cubic-bezier(.6,0,.2,1) forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.sweep{{animation:sweep 5s ease-in-out 1.5s infinite}}
@keyframes sweep{{0%,70%{{transform:translateX(-160px);opacity:0}}75%{{opacity:1}}100%{{transform:translateX(560px);opacity:0}}}}
</style>
<defs>
  <linearGradient id="sh" x1="0" x2="1">
    <stop offset="0" stop-color="{c['fg']}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{c['fg']}" stop-opacity=".9"/>
    <stop offset="1" stop-color="{c['fg']}" stop-opacity="0"/>
  </linearGradient>
  <mask id="mk"><rect class="sweep" x="0" y="0" width="160" height="{H}" fill="url(#sh)"/></mask>
</defs>
<line class="draw" x1="0" y1="1" x2="{W}" y2="1" stroke="{c['faint']}"/>
{t(0, 42, f"{num} — {label}", "m", fill=c['muted'], font_size=13, letter_spacing=2)}
<g class="up" style="animation-delay:.1s">{t(-3, 112, line1, "", fill=c['fg'], font_size=62, font_weight=500, letter_spacing=-2.5)}</g>
<g class="up" style="animation-delay:.25s">{t(0, 172, line2, "s", fill=c['accent'], font_size=58, letter_spacing=-2)}</g>
<g mask="url(#mk)">{t(0, 172, line2, "s", fill=c['fg'], font_size=58, letter_spacing=-2, opacity=.55)}</g>
<g class="up" style="animation-delay:.4s">{note_lines}</g>
</svg>'''


SECTIONS = {
    "work": ("02", "SELECTED WORK", "Things I've", "made so far.",
             ["Featured builds — team products,", "mobile apps, and experiments."]),
    "tools": ("03", "TOOLKIT", "A practical", "set of tools.",
              ["What I reach for to take an idea", "from rough sketch to production."]),
    "notes": ("04", "FIELD NOTES", "Random things", "that happen.",
              ["Short posts — dev diary, small", "wins, and whatever's going on."]),
    "break": ("05", "QUICK BREAK", "Take five,", "jump a few.",
              ["The real game lives on my site.", "Space to jump · Shift to crouch."]),
    "activity": ("06", "GITHUB ACTIVITY", "A record of", "small progress.",
                 ["Live public contribution activity,", "eaten one square at a time."]),
}


# --------------------------------------------------------------- runner ----

def runner(c):
    W, H = 1200, 300
    gy = 236            # ground line
    cat_x = 220
    loop = 3.0
    # Obstacles cross x=cat_x at t=0.836s and t=2.336s; the cat jumps over both.
    jt = [0, 0.586, 0.836, 1.086, 2.086, 2.336, 2.586, 3.0]
    jv = [0, 0, -86, 0, 0, -86, 0, 0]
    kt = ";".join(f"{x / loop:.4f}" for x in jt)
    vs = ";".join(f"0 {v}" for v in jv)
    ease_up, ease_dn, flat = ".2 .7 .4 1", ".6 0 .8 .3", "0 0 1 1"
    splines = ";".join([flat, ease_up, ease_dn, flat, ease_up, ease_dn, flat])

    def obstacle(begin, tall):
        h = 44 if tall else 30
        return f'''<g><animateTransform attributeName="transform" type="translate" from="1180 0" to="-60 0" dur="{loop}s" begin="{begin}s" repeatCount="indefinite"/>
  <rect x="0" y="{gy - h}" width="16" height="{h}" rx="3" fill="{c['muted']}"/>
  <rect x="-9" y="{gy - h + 12}" width="8" height="14" rx="3" fill="{c['muted']}"/>
  <rect x="17" y="{gy - h + 6}" width="8" height="12" rx="3" fill="{c['muted']}"/></g>'''

    stars = []
    for i, (sx, sy, r) in enumerate([(140, 130, 1.6), (380, 112, 1.2), (560, 150, 2), (760, 118, 1.4),
                                     (930, 140, 1.8), (1080, 108, 1.2)]):
        stars.append(f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="{c["muted"]}" opacity=".6"/>')
    stars_g = "".join(stars)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Fourseason Runner: a small cat jumping over obstacles. Play it on sam-richmond.com">
<style>{BASE_CSS}
.legs rect{{animation:step .24s steps(1) infinite}}
.legs rect:nth-child(2){{animation-delay:.12s}}
@keyframes step{{50%{{transform:translateY(-3px)}}}}
.blink{{animation:eye 3.2s infinite}}
@keyframes eye{{0%,92%,100%{{transform:scaleY(1)}}95%{{transform:scaleY(.1)}}}}
.blink{{transform-origin:center;transform-box:fill-box}}
.cur{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}
</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{c['panel']}" stroke="{c['faint']}"/>
{t(28, 36, "MINI BREAK · ORBIT", "m", fill=c['muted'], font_size=12, letter_spacing=2)}
{t(W / 2, 36, "FOURSEASON RUNNER", "m", fill=c['fg'], font_size=13, letter_spacing=2, text_anchor="middle", font_weight=500)}
{t(W - 28, 36, "SCORE 00", "m", fill=c['muted'], font_size=12, letter_spacing=2, text_anchor="end")}
<rect x="24" y="56" width="{W - 48}" height="{H - 104}" rx="8" fill="{c['bg']}" stroke="{c['faint']}"/>
<g>
  <animateTransform attributeName="transform" type="translate" from="0 0" to="-1200 0" dur="24s" repeatCount="indefinite"/>
  {stars_g}<g transform="translate(1200 0)">{stars_g}</g>
</g>
{t(60, 100, "00", "m", fill=c['fg'], font_size=22, font_weight=500)}
{t(W - 56, 96, "Press start on sam-richmond.com", "m", fill=c['muted'], font_size=12, text_anchor="end")}
<line x1="24" y1="{gy}" x2="{W - 24}" y2="{gy}" stroke="{c['muted']}" stroke-width="1.5"/>
<svg x="24" y="56" width="{W - 48}" height="{H - 104}" viewBox="24 56 {W - 48} {H - 104}" overflow="hidden">
  {obstacle(0, False)}
  {obstacle(-1.5, True)}
  <g>
    <animateTransform attributeName="transform" type="translate" values="{vs}" keyTimes="{kt}" keySplines="{splines}" calcMode="spline" dur="{loop}s" repeatCount="indefinite"/>
    <g transform="translate({cat_x} {gy - 36})">
      <path d="M4 10 L8 0 L14 8 Z M24 8 L30 0 L34 10 Z" fill="{c['accent']}"/>
      <rect x="2" y="6" width="34" height="24" rx="9" fill="{c['accent']}"/>
      <g class="blink"><rect x="11" y="14" width="4" height="5" rx="1.5" fill="{c['bg']}"/><rect x="23" y="14" width="4" height="5" rx="1.5" fill="{c['bg']}"/></g>
      <g class="legs"><rect x="8" y="28" width="6" height="8" rx="2" fill="{c['accent']}"/><rect x="24" y="28" width="6" height="8" rx="2" fill="{c['accent']}"/></g>
      <path d="M36 20 q10 -2 8 -12" stroke="{c['accent']}" stroke-width="4" fill="none" stroke-linecap="round"/>
    </g>
  </g>
</svg>
<rect x="28" y="{H - 38}" width="66" height="24" rx="5" fill="none" stroke="{c['faint']}"/>
{t(61, H - 21, "▶ Start", "m", fill=c['fg'], font_size=12, text_anchor="middle")}
{t(108, H - 21, "Jump", "m", fill=c['muted'], font_size=12)}
{t(156, H - 21, "Crouch", "m", fill=c['muted'], font_size=12)}
{t(W - 28, H - 21, "click to play ↗", "m", fill=c['accent'], font_size=12, text_anchor="end")}
</svg>'''


# ----------------------------------------------------------------- logo ----

def logo(c):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 28" width="64" height="28">
<style>{BASE_CSS}</style>
{t(0, 22, "SRG", "", fill=c['fg'], font_size=24, font_weight=700, letter_spacing=-1.2)}
<circle cx="56" cy="14" r="3.6" fill="{c['fg']}"/>
</svg>'''


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        write(f"hero-{theme}.svg", hero(c))
        write(f"runner-{theme}.svg", runner(c))
        write(f"srg-{theme}.svg", logo(c))
        for key, args in SECTIONS.items():
            write(f"title-{key}-{theme}.svg", section(c, *args))
