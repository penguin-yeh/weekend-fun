#!/usr/bin/env python3
"""Download + resize images for weekend JSON / hidden spots.
Usage: python3 fetch_images.py data/YYYY-MM-DD.json   (items with "image_src" -> site/img/<image>)
Each item may carry "image_src" (remote URL). If missing, tries og:image of item["url"].
If nothing works, draws a gradient placeholder. Writes item["image"] = "img/<slug>.jpg" back to the JSON
and item["image_placeholder"]=true when a placeholder was used."""
import sys, json, os, io, subprocess, hashlib
from PIL import Image, ImageDraw, ImageFont
TOOLS = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(TOOLS); IMG = os.path.join(BASE, "img")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
sys.path.insert(0, TOOLS)
KIND = {"萬聖節": (255,122,26), "展覽": (59,130,246), "市集": (20,184,166), "美食": (236,72,153),
        "音樂表演": (139,92,246), "藝術祭": (234,179,8), "自然": (34,160,90)}
FB_CANDIDATES = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
                 "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]

def font(size):
    for f in FB_CANDIDATES:
        if os.path.exists(f): return ImageFont.truetype(f, size, index=0)
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def get(url):
    from urllib.parse import quote
    url = quote(url, safe=":/?&=%#+,;@~!$'()*[]")
    ua = "WeekendFunBot/1.0 (github.com/penguin-yeh/weekend-fun)" if "wikimedia" in url else UA
    r = subprocess.run(["curl", "-sL", "-m", "40", "-A", ua, url], capture_output=True)
    return r.stdout

def save(data, path, w=800):
    im = Image.open(io.BytesIO(data)); im.load()
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGB", im.size, (255,255,255)); bg.paste(im, mask=im.split()[-1]); im = bg
    im = im.convert("RGB")
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    if im.width < 200: raise ValueError("too small")
    im.save(path, "JPEG", quality=78, optimize=True, progressive=True)

def placeholder(name, kind, path):
    c = KIND.get(kind, (150,150,160)); W, H = 800, 450
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    c2 = (139, 92, 246)
    for x in range(W):
        t = x / W; d.line([(x,0),(x,H)], fill=tuple(int(c[i]*(1-t)+c2[i]*t) for i in range(3)))
    f = font(44)
    lines, cur = [], ""
    for ch in name:
        if d.textlength(cur+ch, font=f) > W-120: lines.append(cur); cur = ch
        else: cur += ch
    lines.append(cur); y = H/2 - len(lines)*30
    for ln in lines:
        d.text((W/2, y), ln, font=f, fill="white", anchor="mt"); y += 60
    im.save(path, "JPEG", quality=80)

def slug(item):
    return item.get("slug") or hashlib.md5(item["name"].encode()).hexdigest()[:10]

def process(items, default_kind=None):
    os.makedirs(IMG, exist_ok=True); ph = []
    for it in items:
        fn = slug(it) + ".jpg"; path = os.path.join(IMG, fn)
        it["image"] = "img/" + fn
        if os.path.exists(path) and not it.get("refetch"): continue
        src = it.get("image_src")
        if not src and it.get("url"):
            import ogimg; src = ogimg.og(it["url"])
        ok = False
        if src:
            try: save(get(src), path); ok = True
            except Exception as e: print("  fail", it["name"], src, e)
        if not ok:
            placeholder(it["name"], it.get("kind", default_kind), path); it["image_placeholder"] = True; ph.append(it["name"])
        else: it.pop("image_placeholder", None)
        print(("PH " if not ok else "OK ") + it["name"], "->", fn)
    return ph

if __name__ == "__main__":
    p = sys.argv[1]; d = json.load(open(p))
    items = [e for s in d["sections"] for e in s["events"]] if "sections" in d else [x for g in d["groups"] for x in g["spots"]]
    ph = process(items, "自然")
    json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
    print("placeholders:", ph)
