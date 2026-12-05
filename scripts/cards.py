"""Renders the project cards in ../assets with headless Chrome + ffmpeg.

    python scripts/cards.py
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent / "assets"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CARDS = [
    ("doem", "01", "Do'Em", "SaaS · AI planner", "doem.online",
     "Plain-language goals (“gym, work, study”) become a conflict-free daily timeline.",
     "doem.png"),
    ("suri", "02", "Suri", "🏆 9th · AppBuildersPH 2026", "watch demo",
     "On-device AI scam checker for iPhone. Placed 9th of 281 submissions.",
     "suri.jpg"),
    ("relic", "03", "Relic", "World history", "relic-steel.vercel.app",
     "An interactive world-history atlas: spin the globe, follow eras, find local stories.",
     "relic.png"),
    ("portfolio", "04", "sam-richmond.com", "Portfolio", "sam-richmond.com",
     "Where everything lives: projects, field notes, certificates, and a tiny game.",
     "portfolio.png"),
]

HTML = """<!doctype html><html><head><style>
@font-face{{font-family:Sans;src:url(fonts/dm-sans-400-700-normal.woff2)}}
@font-face{{font-family:Mono;src:url(fonts/dm-mono-400-normal.woff2)}}
*{{box-sizing:border-box;margin:0}}
body{{width:1200px;height:870px;background:#0a0a0a;font-family:Sans;color:#ededed;
  padding:28px;display:flex;flex-direction:column;gap:24px}}
.shot{{flex:none;height:660px;border-radius:14px;overflow:hidden;border:1px solid #2a2a2a;
  background:url(shots/{img}) center top/cover;position:relative}}
.shot:after{{content:"";position:absolute;inset:0;box-shadow:inset 0 0 0 1px rgba(255,255,255,.04)}}
.num{{position:absolute;top:18px;left:18px;font:500 15px Mono;letter-spacing:2px;color:#ededed;
  background:rgba(10,10,10,.78);padding:6px 10px;border-radius:7px;border:1px solid #2a2a2a}}
.row{{display:flex;align-items:center;gap:16px}}
h1{{font-size:44px;font-weight:600;letter-spacing:-1.5px}}
.tag{{font:15px Mono;color:#c7ccd1;border:1px solid #2a2a2a;background:#151515;padding:6px 12px;border-radius:999px}}
.url{{margin-left:auto;font:18px Mono;color:#a9c4d6}}
p{{font-size:23px;color:#8a8f98;line-height:1.35;margin-top:-10px}}
</style></head><body>
<div class="shot"><span class="num">{num}</span></div>
<div class="row"><h1>{name}</h1><span class="tag">{tag}</span><span class="url">{url} ↗</span></div>
<p>{desc}</p>
</body></html>"""

if __name__ == "__main__":
    for key, num, name, tag, url, desc, img in CARDS:
        page = ROOT / f"_card-{key}.html"
        png = ROOT / f"_card-{key}.png"
        page.write_text(HTML.format(num=num, name=name, tag=tag, url=url, desc=desc, img=img),
                        encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--allow-file-access-from-files", "--window-size=1200,870",
                        "--force-device-scale-factor=1", f"--screenshot={png}", page.as_uri()],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(png),
                        "-c:v", "libwebp", "-quality", "86", str(ASSETS / f"{key}.webp")], check=True)
        page.unlink()
        png.unlink()
        print(f"{key}.webp", (ASSETS / f"{key}.webp").stat().st_size // 1024, "KB")
