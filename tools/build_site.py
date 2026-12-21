#!/usr/bin/env python3
"""Build the 「週末去哪玩」 static site (GitHub Pages: penguin-yeh/weekend-fun).
Editorial / magazine design (v2): full-bleed cover photo, oversized serif display type,
numbered alternating image/text entries, thin rules, minimal sticky text filters.

Usage:
  python3 build_site.py data/2026-10-31.json            # render site/2026-10-31.html + regenerate index.html
  python3 build_site.py --spots data/hidden-spots.json  # render site/hidden-spots.html (+ index)
  python3 build_site.py --concerts                      # render site/concerts.html from data/concerts.json (+ index)
  python3 build_site.py                                 # rebuild everything found in data/

Weekend JSON = samples format (date, end, title, sections[].events[], notes[]) plus per event:
  "url", "image" ("img/<file>.jpg", set by fetch_images.py), optional "credit".
Optional top-level "cover": slug of the event whose photo becomes the cover (default: first pick).
"""
import sys, os, json, glob, html, datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repo root (tools/ 的上一層)
SITE = BASE; DATA = os.path.join(BASE, "data")
E = lambda s: html.escape(str(s or ""), quote=True)
WK = "一二三四五六日"
KIND_EN = {"萬聖節": "Halloween", "展覽": "Exhibition", "市集": "Market", "美食": "Food",
           "音樂表演": "Live", "藝術祭": "Art Night", "自然": "Nature", "遊行": "Parade", "集章": "Stamp Rally", "節慶": "Festival", "影展": "Film"}
CITY_EN = {"台北": "Taipei", "新竹": "Hsinchu", "台中": "Taichung", "台南": "Tainan", "高雄": "Kaohsiung",
           "桃園": "Taoyuan", "嘉義": "Chiayi", "新北": "New Taipei"}

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,600;1,9..144,300;1,9..144,500&family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@500;700;900&display=swap" rel="stylesheet">')

BASE_CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:"Noto Sans TC",-apple-system,BlinkMacSystemFont,"PingFang TC","Microsoft JhengHei",sans-serif;line-height:1.7;overflow-x:hidden;font-feature-settings:"palt"}
a{color:inherit}img{display:block;max-width:100%}
.serif{font-family:"Noto Serif TC","Songti TC",serif}
.num,.lat{font-family:Fraunces,"Noto Serif TC",serif}
.wrap{max-width:1180px;margin:0 auto;padding:0 clamp(20px,5vw,56px)}
.eyebrow{font-size:.72rem;letter-spacing:.22em;text-transform:uppercase;font-weight:500}
/* cover */
.cover{position:relative;min-height:92vh;min-height:92svh;display:flex;align-items:flex-end;color:#fff;overflow:hidden;background:#111}
.cover>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(1.04);animation:kb 14s ease-out forwards}
@keyframes kb{to{transform:scale(1)}}
.cover:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,.05) 30%,rgba(0,0,0,.25) 55%,rgba(0,0,0,.86) 100%)}
.cover .top{position:absolute;top:0;left:0;right:0;z-index:2;display:flex;justify-content:space-between;align-items:center;padding:22px clamp(20px,5vw,56px)}
.brand{font-family:"Noto Serif TC",serif;font-weight:900;font-size:1.05rem;letter-spacing:.08em;text-decoration:none}
.toplinks{display:flex;gap:20px}.toplinks a{font-size:.8rem;text-decoration:none;letter-spacing:.12em;opacity:.9;border-bottom:1px solid rgba(255,255,255,.5);padding-bottom:2px}
.cover .inner{position:relative;z-index:2;width:100%;padding-bottom:clamp(34px,7vh,72px)}
.cover h1{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(2.6rem,9.5vw,7.2rem);line-height:1.06;letter-spacing:-.01em;margin:.2em 0 .25em;max-width:14ch;text-wrap:balance}
.cover .dek{font-size:clamp(.98rem,1.6vw,1.15rem);max-width:36em;opacity:.9;margin:0}
.cover .facts{display:flex;gap:28px;flex-wrap:wrap;margin-top:26px;padding-top:18px;border-top:1px solid rgba(255,255,255,.35)}
.cover .facts b{display:block;font-family:Fraunces,serif;font-weight:300;font-size:2rem;line-height:1}
.cover .facts span{font-size:.72rem;letter-spacing:.18em;opacity:.8}
.cover .cap{position:absolute;right:clamp(20px,5vw,56px);bottom:14px;z-index:2;font-size:.68rem;opacity:.65;letter-spacing:.08em}
/* split cover (for event posters that carry their own text) */
.cover.split{display:grid;grid-template-columns:1fr;align-items:stretch;min-height:0;background:#16140f}
.cover.split:after{display:none}
.cover.split>img{position:relative;inset:auto;grid-row:1;height:64vh;height:64svh;min-height:340px}
.cover.split .top{background:linear-gradient(180deg,rgba(0,0,0,.55),rgba(0,0,0,0))}
.cover.split .inner{grid-row:2;padding:34px clamp(20px,5vw,56px) 44px}
.cover h1 .ph{display:inline-block}
.cover.split h1{font-size:clamp(2.3rem,10.5vw,4rem);max-width:none}
.cover.split .cap{position:static;margin-top:22px;opacity:.5}
@media(min-width:900px){
 .cover.split{grid-template-columns:6fr 5fr;min-height:92vh}
 .cover.split>img{grid-column:2;grid-row:1;height:100%;min-height:0}
 .cover.split .inner{grid-column:1;grid-row:1;align-self:end;padding:120px clamp(28px,4vw,64px) 64px clamp(20px,5vw,56px);max-width:none}
 .cover.split h1{font-size:clamp(2.8rem,4.4vw,4.4rem);line-height:1.12}
 .cover.split .top{background:none}
}
/* reveal */
.rv{opacity:0;transform:translateY(28px);transition:opacity .9s cubic-bezier(.2,.7,.2,1),transform .9s cubic-bezier(.2,.7,.2,1)}
.rv.in{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){.rv{opacity:1;transform:none;transition:none}.cover>img{animation:none;transform:none}html{scroll-behavior:auto}*{transition:none!important}}
footer{border-top:1px solid var(--rule);margin-top:80px;padding:34px 0 56px;color:var(--mute);font-size:.8rem}
footer .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
"""

WEEKEND_CSS = """
:root{--paper:#f5f0e6;--ink:#1b1916;--mute:#7b746a;--rule:#d9d0c1;--acc:#d9481c;--acc2:#3d3a8f;--free:#2f7a4c}
.lede{display:grid;grid-template-columns:1fr;gap:30px;padding:64px 0 40px}
@media(min-width:900px){.lede{grid-template-columns:5fr 7fr;gap:64px;padding:96px 0 56px}}
.lede h2{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(1.9rem,4vw,2.8rem);line-height:1.15;margin:.3em 0 0}
.lede .eyebrow{color:var(--acc)}
.picks{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.picks li{border-bottom:1px solid var(--rule)}
.picks a{display:grid;grid-template-columns:52px 1fr auto;gap:14px;align-items:center;padding:16px 0;text-decoration:none}
.picks .num{font-size:1.9rem;font-weight:300;font-style:italic;color:var(--acc);line-height:1}
.picks b{font-family:"Noto Serif TC",serif;font-weight:700;font-size:1.08rem;line-height:1.4;display:block}
.picks small{color:var(--mute);font-size:.78rem;letter-spacing:.08em}
.picks .ar{transition:transform .3s;font-family:Fraunces,serif;font-size:1.2rem}
.picks a:hover .ar{transform:translateX(6px)}
.bar{position:sticky;top:0;z-index:20;background:rgba(245,240,230,.92);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);border-top:1px solid var(--ink);border-bottom:1px solid var(--rule)}
.bar .wrap{display:flex;align-items:center;gap:6px 22px;flex-wrap:wrap;padding-top:12px;padding-bottom:12px}
.fg{display:flex;gap:16px;align-items:baseline}
.fg+.fg{padding-left:22px;border-left:1px solid var(--rule)}
.chip{background:none;border:0;padding:3px 0;font:inherit;font-size:.92rem;color:var(--mute);cursor:pointer;position:relative;letter-spacing:.04em}
.chip:after{content:"";position:absolute;left:0;right:0;bottom:-2px;height:2px;background:var(--acc);transform:scaleX(0);transform-origin:left;transition:transform .3s}
.chip.on{color:var(--ink);font-weight:700}.chip.on:after{transform:scaleX(1)}
.chip:hover{color:var(--ink)}
.cnt{margin-left:auto;font-size:.78rem;color:var(--mute);letter-spacing:.12em}
.cnt b{font-family:Fraunces,serif;font-weight:600;color:var(--ink);font-size:1rem}
@media(max-width:620px){.bar .wrap{gap:8px 14px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;-webkit-mask-image:linear-gradient(90deg,#000 82%,transparent);mask-image:linear-gradient(90deg,#000 82%,transparent)}.bar .wrap::-webkit-scrollbar{display:none}.fg{flex:none}.fg:last-of-type{padding-right:18px}.fg{gap:13px}.fg+.fg{padding-left:14px}.cnt{display:none}.chip{font-size:.88rem}}
.sechead{padding:88px 0 18px;display:flex;align-items:flex-end;justify-content:space-between;gap:20px;border-bottom:1px solid var(--ink)}
.sechead h2{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(3.4rem,11vw,8rem);line-height:.95;margin:0;letter-spacing:-.02em}
.sechead .side{text-align:right;padding-bottom:10px}
.sechead .side .lat{font-style:italic;font-weight:300;font-size:clamp(1.1rem,2.4vw,1.6rem);display:block;color:var(--acc)}
.sechead .side .eyebrow{color:var(--mute)}
.ent{display:grid;grid-template-columns:1fr;gap:22px;padding:44px 0;border-bottom:1px solid var(--rule)}
.ent .media{overflow:hidden;background:#e7dfd2;margin:0 calc(-1*clamp(20px,5vw,56px))}
.ent .media img{width:100%;aspect-ratio:4/3;object-fit:cover;transition:transform 1.2s cubic-bezier(.2,.7,.2,1)}
.ent:hover .media img{transform:scale(1.035)}
.ent .media figcaption{font-size:.62rem;color:var(--mute);padding:6px clamp(20px,5vw,56px) 0;letter-spacing:.08em;background:var(--paper)}
@media(min-width:900px){
 .ent{grid-template-columns:7fr 5fr;gap:56px;align-items:center;padding:64px 0}
 .ent .media{margin:0}.ent .media figcaption{padding-left:0}
 .ent:nth-child(even of .ent){grid-template-columns:5fr 7fr}
 .ent:nth-child(even of .ent) .media{order:2}
}
.ent .head{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 14px;margin-bottom:10px}
.ent .num{font-size:clamp(2.6rem,5vw,3.8rem);font-weight:300;font-style:italic;line-height:.9;color:var(--acc)}
.ent .kind{font-size:.7rem;letter-spacing:.22em;text-transform:uppercase;color:var(--mute);border-left:1px solid var(--rule);padding-left:14px}
.subhead{display:flex;align-items:baseline;gap:18px;padding:64px 0 14px;border-bottom:1px solid var(--ink)}
.subhead h3{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(1.8rem,4.4vw,2.8rem);margin:0;line-height:1}
.subhead .lat{font-family:Fraunces,serif;font-style:italic;font-weight:300;font-size:clamp(1rem,2vw,1.3rem);color:var(--acc)}
.sub:first-child .subhead{padding-top:28px}
.subhead .eyebrow{margin-left:auto;color:var(--mute)}
.ent .flag{font-size:.68rem;letter-spacing:.14em;font-weight:700;color:#fff;background:var(--acc);padding:2px 8px;border-radius:2px;white-space:nowrap}
.ent .flag.open{background:var(--ink)}
.ent .meta .dr{color:var(--ink);font-weight:500}
.ent .links{display:flex;gap:22px;flex-wrap:wrap}
.ent .pk{font-size:.7rem;letter-spacing:.18em;color:var(--acc);font-weight:700}
.ent h3{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(1.6rem,3vw,2.3rem);line-height:1.22;margin:4px 0 14px;text-wrap:balance}
.ent .meta{font-size:.76rem;letter-spacing:.1em;color:var(--mute);margin:0 0 16px;line-height:1.9}
.ent .meta span+span:before{content:"／";margin:0 .45em;color:var(--rule)}
.ent .meta .free{color:var(--free);font-weight:700}
.ent .tag{font-size:.68rem;letter-spacing:.12em;font-weight:700;padding:1px 8px;border:1px solid var(--free);color:var(--free);border-radius:2px;white-space:nowrap}
.ent .tag.part{border-style:dashed;letter-spacing:.04em}
.ent .meta .reg{color:var(--free)}
.ent .src{font-size:.74rem;color:var(--mute);letter-spacing:.04em;margin:.2rem 0 .7rem}
.ent .meta .paid{color:var(--ink);font-weight:700}
.ent .hi{font-family:"Noto Serif TC",serif;font-size:1.06rem;line-height:1.85;margin:0 0 22px;max-width:30em}
.more{display:inline-flex;gap:10px;align-items:center;text-decoration:none;font-size:.82rem;letter-spacing:.18em;font-weight:700;border-bottom:1px solid var(--ink);padding-bottom:4px}
.more i{font-style:normal;font-family:Fraunces,serif;transition:transform .3s}
.more:hover i{transform:translateX(5px)}.more:hover{color:var(--acc);border-color:var(--acc)}
.empty{display:none;padding:80px 0;text-align:center;font-family:"Noto Serif TC",serif;font-size:1.3rem;color:var(--mute)}
.notes{margin-top:96px;display:grid;grid-template-columns:1fr;gap:20px;border-top:1px solid var(--ink);padding-top:28px}
@media(min-width:900px){.notes{grid-template-columns:5fr 7fr;gap:64px}}
.notes h2{font-family:"Noto Serif TC",serif;font-weight:900;font-size:1.9rem;margin:0}
.notes ol{margin:0;padding:0;list-style:none;counter-reset:n}
.notes li{counter-increment:n;display:grid;grid-template-columns:40px 1fr;padding:12px 0;border-bottom:1px solid var(--rule)}
.notes li:before{content:counter(n,decimal-leading-zero);font-family:Fraunces,serif;font-style:italic;color:var(--acc)}
"""

SPOTS_CSS = """
:root{--paper:#eceee6;--ink:#222a24;--mute:#6f776d;--rule:#c9cdc0;--acc:#56704d;--stone:#a89f8d}
body{font-family:"Noto Sans TC",sans-serif}
.cover:after{background:linear-gradient(180deg,rgba(20,28,22,.5) 0%,rgba(20,28,22,0) 35%,rgba(20,28,22,.25) 60%,rgba(20,28,22,.88) 100%)}
.cover h1{font-weight:700}
.intro{padding:72px 0 10px;display:grid;grid-template-columns:1fr;gap:28px}
@media(min-width:900px){.intro{grid-template-columns:5fr 7fr;gap:64px;padding:104px 0 20px}}
.intro p.big .ph{display:inline-block}
.grouphead h2 small{display:block;font-family:"Noto Sans TC",sans-serif;font-weight:400;font-size:.9rem;letter-spacing:.2em;color:var(--mute);margin-top:12px}
.intro p.big{font-family:"Noto Serif TC",serif;font-size:clamp(1.3rem,2.4vw,1.75rem);line-height:1.7;margin:0;font-weight:500}
.note{border-left:2px solid var(--stone);padding:4px 0 4px 20px;color:#4d5249;font-size:.93rem;line-height:1.9}
.note .eyebrow{display:block;color:var(--acc);margin-bottom:6px;font-weight:700}
.grouphead{padding:96px 0 18px;border-bottom:1px solid var(--ink);display:flex;justify-content:space-between;align-items:flex-end;gap:20px}
.grouphead h2{font-family:"Noto Serif TC",serif;font-weight:700;font-size:clamp(2rem,6vw,4.2rem);line-height:1.1;margin:0}
.grouphead .eyebrow{color:var(--mute);white-space:nowrap;padding-bottom:8px}
.spot{display:grid;grid-template-columns:1fr;gap:24px;padding:48px 0;border-bottom:1px solid var(--rule)}
.spot .media{margin:0 calc(-1*clamp(20px,5vw,56px));overflow:hidden;background:#d9dccf}
.spot .media img{width:100%;aspect-ratio:3/2;object-fit:cover;filter:saturate(.88);transition:transform 1.4s cubic-bezier(.2,.7,.2,1),filter .8s}
.spot:hover .media img{transform:scale(1.03);filter:saturate(1)}
.spot figcaption{font-size:.62rem;color:var(--mute);padding:6px clamp(20px,5vw,56px) 0;letter-spacing:.08em}
@media(min-width:900px){
 .spot{grid-template-columns:7fr 5fr;gap:60px;align-items:center;padding:72px 0}
 .spot .media{margin:0}.spot figcaption{padding-left:0}
 .spot:nth-child(even of .spot){grid-template-columns:5fr 7fr}
 .spot:nth-child(even of .spot) .media{order:2}
}
.spot .num{font-family:Fraunces,serif;font-style:italic;font-weight:300;font-size:1.05rem;color:var(--acc);letter-spacing:.1em}
.spot h3{font-family:"Noto Serif TC",serif;font-weight:700;font-size:clamp(1.7rem,3.2vw,2.5rem);line-height:1.2;margin:6px 0 4px}
.spot .area{font-size:.78rem;letter-spacing:.2em;color:var(--mute);margin-bottom:20px}
.spot .why{font-family:"Noto Serif TC",serif;font-size:1.12rem;line-height:1.9;margin:0 0 22px}
.spot dl{display:grid;grid-template-columns:auto 1fr;gap:8px 18px;margin:0 0 22px;font-size:.88rem;border-top:1px solid var(--rule);padding-top:16px}
.spot dt{font-size:.68rem;letter-spacing:.2em;color:var(--mute);padding-top:3px}
.spot dd{margin:0}
.spot dd.warn{color:#8a4b2a}.spot dd.ok{color:var(--acc)}
.more{display:inline-flex;gap:10px;align-items:center;text-decoration:none;font-size:.82rem;letter-spacing:.18em;font-weight:700;border-bottom:1px solid var(--ink);padding-bottom:4px}
.more i{font-style:normal;font-family:Fraunces,serif;transition:transform .3s}.more:hover i{transform:translateX(5px)}.more:hover{color:var(--acc);border-color:var(--acc)}
"""

INDEX_CSS = """
:root{--paper:#f5f0e6;--ink:#1b1916;--mute:#7b746a;--rule:#d9d0c1;--acc:#d9481c}
.cover.split h1{font-size:clamp(3.2rem,15vw,5rem)}
@media(min-width:900px){.cover.split h1{font-size:clamp(4rem,7vw,7rem)}}
.issue{display:grid;grid-template-columns:1fr;gap:26px;padding:72px 0 0;text-decoration:none}
@media(min-width:900px){.issue{grid-template-columns:7fr 5fr;gap:60px;align-items:end;padding:110px 0 0}}
.issue .media{overflow:hidden;margin:0 calc(-1*clamp(20px,5vw,56px))}
@media(min-width:900px){.issue .media{margin:0}}
.issue img{width:100%;aspect-ratio:4/3;object-fit:cover;transition:transform 1.2s cubic-bezier(.2,.7,.2,1)}
.issue:hover img{transform:scale(1.03)}
.issue .eyebrow{color:var(--acc)}
.issue h2 .ph{display:inline-block}
.issue h2{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(1.9rem,4vw,3rem);line-height:1.2;margin:10px 0 14px}
.issue p{color:var(--mute);margin:0 0 22px}
.more{display:inline-flex;gap:10px;align-items:center;text-decoration:none;font-size:.82rem;letter-spacing:.18em;font-weight:700;border-bottom:1px solid var(--ink);padding-bottom:4px}
.more i{font-style:normal;font-family:Fraunces,serif;transition:transform .3s}.issue:hover .more i,.more:hover i{transform:translateX(5px)}
.sh{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:1px solid var(--ink);padding:100px 0 14px}
.sh h2{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(2.2rem,6vw,4rem);line-height:1;margin:0}
.sh .eyebrow{color:var(--mute);padding-bottom:6px}
.quiet{display:grid;grid-template-columns:1fr;gap:24px;padding-top:36px;text-decoration:none;background:none}
@media(min-width:900px){.quiet{grid-template-columns:5fr 7fr;gap:60px;align-items:center}.quiet .media{order:2}}
.quiet .media{overflow:hidden;margin:0 calc(-1*clamp(20px,5vw,56px))}
@media(min-width:900px){.quiet .media{margin:0}}
.quiet img{width:100%;aspect-ratio:16/9;object-fit:cover;filter:saturate(.85);transition:transform 1.2s}
.quiet:hover img{transform:scale(1.03)}
.quiet h3{font-family:"Noto Serif TC",serif;font-weight:700;font-size:clamp(1.6rem,3vw,2.3rem);margin:8px 0 10px;color:#2f4a33}
.quiet p{color:var(--mute);margin:0 0 20px}
.quiet .eyebrow{color:#56704d}
.conc h3 .ph{display:inline-block}.conc img{filter:none;aspect-ratio:12/5}.conc h3{color:var(--ink)}.conc .eyebrow{color:var(--acc)}
.arch{list-style:none;margin:0;padding:0}
.arch a{display:grid;grid-template-columns:minmax(120px,auto) 1fr auto;gap:22px;align-items:baseline;padding:22px 0;border-bottom:1px solid var(--rule);text-decoration:none}
.arch .d{font-family:Fraunces,serif;font-size:1.5rem;font-weight:300}
.arch .t{font-family:"Noto Serif TC",serif;font-weight:700}
.arch .ar{font-family:Fraunces,serif;transition:transform .3s}.arch a:hover .ar{transform:translateX(6px)}.arch a:hover .t{color:var(--acc)}
@media(max-width:620px){.arch a{grid-template-columns:1fr auto;gap:4px 14px}.arch .d{grid-column:1/-1;font-size:1.2rem}}
"""

REVEAL_JS = """<script>(function(){var els=document.querySelectorAll('.rv');
if(!('IntersectionObserver' in window)||matchMedia('(prefers-reduced-motion: reduce)').matches){els.forEach(function(e){e.classList.add('in')});return;}
var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');io.unobserve(x.target);}})},{rootMargin:'0px 0px -8% 0px',threshold:.08});
els.forEach(function(e){io.observe(e)});})();</script>"""

def page(title, css, body, extra_js=""):
    return f"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon-32.png" type="image/png" sizes="32x32"><link rel="apple-touch-icon" href="apple-touch-icon.png" sizes="180x180"><link rel="manifest" href="site.webmanifest"><meta property="og:title" content="{E(title)}"><meta name="theme-color" content="#1b1916">
{FONTS}<style>{BASE_CSS}{css}</style></head><body>
{body}
<footer><div class="wrap"><span class="serif" style="font-weight:900;color:var(--ink)">週末去哪玩</span><span>為 Penguin 整理 · 資訊以各活動官方頁面為準，出發前再確認一下</span></div></footer>
{REVEAL_JS}{extra_js}</body></html>"""

def ttl(s):
    """Display title: keep each comma-separated phrase together when it fits."""
    import re
    parts = [p for p in re.split(r"(?<=[，、！？])", str(s or "")) if p]
    return "".join(f'<span class="ph">{E(p)}</span>' for p in parts)

def md(s):
    d = datetime.date.fromisoformat(s); return f"{d.month}/{d.day}（{WK[d.weekday()]}）"
def mdshort(s):
    d = datetime.date.fromisoformat(s); return f"{d.month:02d}.{d.day:02d}"

def img(src, alt, eager=False):
    return f'<img src="{E(src)}" alt="{E(alt)}" {"fetchpriority=\"high\"" if eager else "loading=\"lazy\""} decoding="async">'

def price_span(e):
    p = str(e.get("price") or "").strip() or "沒寫"
    if e.get("free"): return f'<span class="free">{E("免費" if p == "免費入場" else p)}</span>'
    if "沒寫" in p: return f'<span>票價{E(p)}</span>'
    return f'<span class="paid">{E(p)}</span>'

def cover(src, alt, links, eyebrow, h1, dek, facts="", cap="", split=False):
    nav = "".join(f'<a href="{h}">{E(t)}</a>' for h, t in links)
    capd = f'<div class="cap">{E(cap)}</div>' if cap else ''
    return f"""<header class="cover{' split' if split else ''}">{img(src, alt, True)}
<div class="top"><a class="brand" href="index.html">週末去哪玩</a><nav class="toplinks">{nav}</nav></div>
<div class="inner{'' if split else ' wrap'}"><div class="eyebrow">{eyebrow}</div><h1>{h1}</h1><p class="dek">{dek}</p>{facts}{capd if split else ''}</div>
{'' if split else capd}</header>"""

WKD = "一二三四五六日"

def flag(e, sat, sun):
    """Small marker: 週六最後一天 / 週日開幕 when last_day / opening falls on this weekend."""
    for key, word in (("last_day", "最後一天"), ("opening", "開幕")):
        v = e.get(key)
        if isinstance(v, str) and v in (sat, sun):
            w = "週" + WKD[datetime.date.fromisoformat(v).weekday()]
            return f'<span class="flag{" open" if key == "opening" else ""}">{w}{word}</span>'
    return ""

def entry(e, n, region, sat="", sun=""):
    days = " ".join(d for d, f in (("sat", e.get("sat", True)), ("sun", e.get("sun", True))) if f)
    k = e.get("kind", "")
    cap = f'<figcaption>Photo · {E(e["credit"])}</figcaption>' if e.get("credit") else ""
    pk = '<span class="pk">★ 本週必去</span>' if e.get("pick") else ""
    link = f'<a class="more" href="{E(e["url"])}" target="_blank" rel="noopener">{"展覽頁" if k == "展覽" else "活動頁"} <i>→</i></a>' if e.get("url") else ""
    if e.get("ticket_url"):
        link += f'<a class="more" href="{E(e["ticket_url"])}" target="_blank" rel="noopener">購票 <i>→</i></a>'
    if e.get("reg_url"):
        link += f'<a class="more" href="{E(e["reg_url"])}" target="_blank" rel="noopener">{E(e.get("reg_label") or "免費取票")} <i>→</i></a>'
    dr = f'<span class="dr">展期 {E(e["date_range"])}</span>' if e.get("date_range") else ""
    tag = (f'<span class="tag">{"免費・需先取票" if e.get("reg_required") else "免費"}</span>' if e.get("free")
           else (f'<span class="tag part">{E(e["free_note"])}</span>' if e.get("free_note") else ""))
    reg = f'<span class="reg">取票：{E(e["reg_note"])}</span>' if e.get("reg_note") else ""
    src = f'<p class="src">線索：{E(e["source"])}・已核對官方頁</p>' if e.get("source") else ""
    return f"""<article class="ent rv" id="e{n}" data-region="{region}" data-kind="{'ex' if k == '展覽' else 'ev'}" data-days="{days}" data-free="{1 if e.get('free') else 0}">
<figure class="media" style="margin-top:0;margin-bottom:0">{img(e.get('image',''), e['name'] + ' 活動圖片')}{cap}</figure>
<div class="txt"><div class="head"><span class="num">{n:02d}</span><span class="kind">{E(k)} · {KIND_EN.get(k,'')}</span>{tag}{pk}{flag(e, sat, sun)}</div>
<h3>{E(e['name'])}</h3>
<p class="meta"><span>{E(e.get('city'))}・{E(e.get('venue'))}</span>{dr}<span>{E(e.get('time'))}</span>{price_span(e)}{reg}</p>
<p class="hi">{E(e.get('hi'))}</p>{src}<div class="links">{link}</div></div></article>"""

FILTER_JS = """<script>
(function(){var st={region:'all',day:'all',kind:'all',free:false};
function sync(){document.querySelectorAll('.chip').forEach(function(b){var g=b.dataset.g,v=b.dataset.v,on;
 if(g==='all')on=st.region==='all'&&st.day==='all'&&st.kind==='all'&&!st.free;else if(g==='free')on=st.free;else on=st[g]===v;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on);});}
function apply(){var n=0;document.querySelectorAll('.ent').forEach(function(c){
 var ok=(st.region==='all'||c.dataset.region===st.region)&&(st.day==='all'||(' '+c.dataset.days+' ').indexOf(' '+st.day+' ')>=0)&&(st.kind==='all'||c.dataset.kind===st.kind)&&(!st.free||c.dataset.free==='1');
 c.style.display=ok?'':'none';if(ok){n++;c.classList.add('in');}});
 document.querySelectorAll('section.grp').forEach(function(s){var k=[].filter.call(s.querySelectorAll('.ent'),function(c){return c.style.display!=='none'}).length;
  s.style.display=k?'':'none';var el=s.querySelector('.scount');if(el)el.textContent=k;});
 document.querySelectorAll('.sub').forEach(function(b){var k=[].filter.call(b.querySelectorAll('.ent'),function(c){return c.style.display!=='none'}).length;
  b.style.display=k?'':'none';var el=b.querySelector('.subcount');if(el)el.textContent=k;});
 document.getElementById('empty').style.display=n?'none':'block';document.getElementById('cnt').textContent=n;sync();}
document.querySelectorAll('.chip').forEach(function(b){b.addEventListener('click',function(){var g=b.dataset.g,v=b.dataset.v;
 if(g==='all'){st={region:'all',day:'all',kind:'all',free:false};}
 else if(g==='free'){st.free=!st.free;}
 else{st[g]=(st[g]===v)?'all':v;}
 apply();});});apply();})();
</script>"""

def render_weekend(d):
    sat = d["date"]; sun = d.get("end") or (datetime.date.fromisoformat(sat) + datetime.timedelta(days=1)).isoformat()
    evs = [e for s in d["sections"] for e in s["events"]]
    nfree = sum(1 for e in evs if e.get("free"))
    picks = [e for e in evs if e.get("pick")]
    cov = next((e for e in evs if d.get("cover") and e.get("slug") == d["cover"]), None) or (picks[0] if picks else evs[0])
    secs, plist, n = [], [], 0
    nums = {}
    for s in d["sections"]:
        region = "taipei" if s["label"] == "台北" else "other"
        en = "Taipei" if region == "taipei" else "Around Taiwan"
        items = []
        evs_ = [e for e in s["events"] if e.get("kind") != "展覽"]
        exs_ = [e for e in s["events"] if e.get("kind") == "展覽"]
        blocks = [(None, evs_ + exs_)] if not (evs_ and len(exs_) >= 4) else [("活動", evs_), ("展覽", exs_)]
        for lab, lst in blocks:
            its = []
            for e in lst:
                n += 1; nums[id(e)] = n; its.append(entry(e, n, region, sat, sun))
            if lab is None:
                items += its; continue
            eng = "Exhibitions" if lab == "展覽" else "Happenings"
            unit = "檔展覽" if lab == "展覽" else "個活動"
            items.append(f'<div class="sub"><div class="subhead rv"><h3>{lab}</h3><span class="lat">{eng}</span><span class="eyebrow"><b class="subcount">{len(lst)}</b> {unit}</span></div>{"".join(its)}</div>')
        secs.append(f"""<section class="grp"><div class="sechead rv"><h2>{E(s['label'])}</h2><div class="side"><span class="lat">{en}</span><span class="eyebrow"><b class="scount">{len(s['events'])}</b> 個活動</span></div></div>{''.join(items)}</section>""")
    for e in picks:
        plist.append(f'<li><a href="#e{nums[id(e)]}"><span class="num">{nums[id(e)]:02d}</span><span><b>{E(e["name"])}</b><small>{E(e.get("city"))} · {E(e.get("time"))}</small></span><span class="ar">→</span></a></li>')
    facts = f'<div class="facts"><div><b>{len(evs)}</b><span>個活動</span></div><div><b>{nfree}</b><span>免費</span></div><div><b>{len(picks)}</b><span>本週必去</span></div></div>'
    notes = "".join(f"<li><span>{E(x)}</span></li>" for x in d.get("notes", []))
    body = cover(cov.get("image", ""), cov["name"], [("index.html", "首頁"), ("concerts.html", "演唱會登記"), ("hidden-spots.html", "私藏景點")],
                 f"Weekend Issue · {mdshort(sat)}—{mdshort(sun)}", ttl(d.get("title") or "這週末去哪玩"),
                 f"{md(sat)} – {md(sun)}｜台北為主，其他城市值得專程去的也一起放進來。", facts, f"封面　{cov['name']}", split=True)
    body += f"""<main><div class="wrap"><section class="lede rv"><div><div class="eyebrow">This Week's Picks</div><h2>如果只能去幾個，<br>就去這幾個。</h2></div><ol class="picks">{''.join(plist)}</ol></section></div>
<nav class="bar" aria-label="篩選"><div class="wrap"><div class="fg"><button class="chip on" data-g="all" data-v="all">全部</button><button class="chip" data-g="region" data-v="taipei">台北</button><button class="chip" data-g="region" data-v="other">其他地方</button></div>
<div class="fg"><button class="chip" data-g="day" data-v="sat">週六</button><button class="chip" data-g="day" data-v="sun">週日</button></div>
<div class="fg"><button class="chip" data-g="kind" data-v="ex">展覽</button><button class="chip" data-g="kind" data-v="ev">活動</button></div>
<div class="fg"><button class="chip" data-g="free" data-v="1">免費</button></div><span class="cnt">顯示 <b id="cnt">{len(evs)}</b> 個</span></div></nav>
<div class="wrap">{''.join(secs)}<div class="empty" id="empty">這個組合沒有活動，換個篩選看看。</div>
{f'<section class="notes rv"><h2>出發前注意</h2><ol>{notes}</ol></section>' if notes else ''}</div></main>"""
    return page(f"週末去哪玩 · {md(sat)}–{md(sun)}", WEEKEND_CSS, body, FILTER_JS)

def render_spots(d):
    allsp = [x for g in d["groups"] for x in g["spots"]]
    cov = next((x for x in allsp if x.get("slug") == d.get("cover", "spot-xiangtian-lake")), allsp[0])
    out, n = [], 0
    for g in d["groups"]:
        items = []
        for s in g["spots"]:
            n += 1
            cap = f'<figcaption>Photo · {E(s["credit"])}</figcaption>' if s.get("credit") else ""
            rows = []
            if s.get("ride"): rows.append(f'<dt>RIDE</dt><dd>騎車 {E(s["ride"])}（估計）</dd>')
            if s.get("cost"): rows.append(f'<dt>COST</dt><dd>{E(s["cost"])}</dd>')
            if s.get("caution"):
                ok = s.get("ok") and len(s["caution"]) < 12
                rows.append(f'<dt>{"STATUS" if ok else "NOTE"}</dt><dd class="{"ok" if ok else "warn"}">{E(s["caution"])}</dd>')
            items.append(f"""<article class="spot rv"><figure class="media" style="margin-top:0;margin-bottom:0">{img(s.get('image',''), s['name'] + '（' + s['area'] + '）')}{cap}</figure>
<div><div class="num">No. {n:02d}</div><h3>{E(s['name'])}</h3><div class="area">{E(s['area'])}</div><p class="why">{E(s['why'])}</p>
{f'<dl>{"".join(rows)}</dl>' if rows else ''}<a class="more" href="{E(s['url'])}" target="_blank" rel="noopener">景點資訊 <i>→</i></a></div></article>""")
        import re
        m = re.match(r"(.+?)（(.+)）$", g["label"]); gl = f'{E(m.group(1))}<small>{E(m.group(2))}</small>' if m else E(g["label"])
        out.append(f'<section><div class="grouphead rv"><h2>{gl}</h2><span class="eyebrow">{len(g["spots"])} places</span></div>{"".join(items)}</section>')
    body = cover(cov.get("image", ""), cov["name"], [("index.html", "首頁")], "Quiet Places · 私藏",
                 E(d.get("title")), E(d.get("subtitle")) + "。", "", f"封面　{cov['name']}・{cov['area']}")
    body += f"""<main><div class="wrap"><section class="intro rv"><p class="big">不排隊、不人擠人。<br><span class="ph">挑一個晴朗的早上，</span><span class="ph">往山裡、海邊去走走。</span></p>
<div class="note"><span class="eyebrow">颱風後路況</span>{E(d.get('alert'))}</div></section>{''.join(out)}</div></main>"""
    return page("私藏清幽景點 · 週末去哪玩", SPOTS_CSS, body)

def weekend_jsons():
    return sorted(glob.glob(os.path.join(DATA, "20??-??-??.json")), reverse=True)

def best_photo(evs):
    """Pick a landscape, full-res photo for the index feature (posters/thumbs look blurry big)."""
    try:
        from PIL import Image
    except ImportError:
        return evs[0] if evs else None
    for e in evs:
        p = os.path.join(SITE, e.get("image", "") or "_")
        if e.get("image") and os.path.exists(p):
            w, h = Image.open(p).size
            if w >= 780 and 1.3 <= w / h <= 1.8:
                return e
    return evs[0] if evs else None


def html_only_weeks(have):
    """週末頁 HTML 在、但 data/ 裡沒有 JSON 的期數（例如 Grok 交接時沒備份到的 2026-12-19），
    從頁面 <title> 取標題放進首頁的往期清單，避免重建 index 時把它弄丟。"""
    import re
    out = []
    for p in glob.glob(os.path.join(SITE, "20??-??-??.html")):
        d = os.path.basename(p)[:-5]
        if d in have: continue
        m = re.search(r"<h1>(.*?)</h1>", open(p, encoding="utf-8").read(), re.S)
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else d
        end = (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).isoformat()
        out.append({"date": d, "end": end, "title": t})
    return out

def render_index():
    ws = [json.load(open(p)) for p in weekend_jsons()]
    ws = [w for w in ws if os.path.exists(os.path.join(SITE, w["date"] + ".html"))]
    latest, cov_img, cov_alt = "", "", ""
    if ws:
        w = ws[0]; sun = w.get("end") or w["date"]
        evs = [e for s in w["sections"] for e in s["events"]]
        picks = [e for e in evs if e.get("pick")]
        c = picks[0] if picks else evs[0]; cov_img, cov_alt = c.get("image", ""), c["name"]
        feat = best_photo([e for e in picks + evs if e is not c]) or c
        latest = f"""<a class="issue rv" href="{w['date']}.html"><div class="media">{img(feat.get('image',''), feat['name'])}</div>
<div><div class="eyebrow">Latest Issue · {mdshort(w['date'])}—{mdshort(sun)}</div><h2>{ttl(w.get('title'))}</h2>
<p>{md(w['date'])} – {md(sun)}　{len(evs)} 個活動，{sum(1 for e in evs if e.get('free'))} 個免費。</p><span class="more">翻開這一期 <i>→</i></span></div></a>"""
    arch_ws = ws + html_only_weeks({w["date"] for w in ws})
    arch_ws.sort(key=lambda w: w["date"], reverse=True)
    arch = "".join(f'<li><a href="{w["date"]}.html"><span class="d">{mdshort(w["date"])} — {mdshort(w.get("end") or w["date"])}</span><span class="t">{E(w.get("title"))}</span><span class="ar">→</span></a></li>' for w in arch_ws)
    spots = ""
    sp = os.path.join(DATA, "hidden-spots.json")
    if os.path.exists(sp):
        s = json.load(open(sp)); allsp = [x for g in s["groups"] for x in g["spots"]]
        c = next((x for x in allsp if x.get("slug") == "spot-tefuye"), allsp[0])
        spots = f"""<div class="sh rv"><h2>私藏景點</h2><span class="eyebrow">Quiet Places</span></div>
<a class="quiet rv" href="hidden-spots.html"><div class="media">{img(c.get('image',''), c['name'])}</div><div><div class="eyebrow">{len(allsp)} places · 遠離人群</div>
<h3>回歸大自然的清幽角落</h3><p>山裡的古道、霧中的湖、沒什麼人的海岸沙丘，留給想安靜一下的週末。</p><span class="more">去看看 <i>→</i></span></div></a>"""
    conc = ""
    cp = os.path.join(DATA, "concerts.json")
    if os.path.exists(cp) and os.path.exists(os.path.join(SITE, "concerts.html")):
        cd = json.load(open(cp)); ci = cd["items"] if isinstance(cd, dict) else cd
        now = datetime.datetime.now(TZ8)
        up = sorted(((k, e) for e in ci for k in e.get("keydates", []) if _dt(k["at"]) > now), key=lambda x: x[0]["at"])
        fe = next((e for e in ci if e.get("feature")), ci[0])
        nx = ""
        fu = [k for k in fe.get("keydates", []) if _dt(k["at"]) > now]
        k, e = (fu[0], fe) if fu else (up[0] if up else (None, None))
        if k:
            a, b = _fmt(k["at"]); nx = f"下一個重點：{a}{b} {e.get('artist')} {k['label']}。"
        conc = f"""<div class="sh rv"><h2>演唱會登記</h2><span class="eyebrow">Concerts · {len(ci)}</span></div>
<a class="quiet conc rv" href="concerts.html"><div class="media">{img(fe.get('image',''), fe.get('artist',''))}</div><div><div class="eyebrow">Updated {E(cd.get('updated','') if isinstance(cd, dict) else '')}</div>
<h3>{ttl("登記、優先購、開賣，一次看")}</h3><p>{E(nx)}</p><span class="more">看全部時間表 <i>→</i></span></div></a>"""
    body = cover(cov_img, cov_alt, [("concerts.html", "演唱會登記"), ("hidden-spots.html", "私藏景點")], "A Weekend Guide for Penguin",
                 "週末去哪玩", "每週四晚上更新　台北為主，桃園、新竹、台中、嘉義、台南、高雄值得去的展覽、市集與活動。", "", f"封面　{cov_alt}", split=True)
    body += f"""<main><div class="wrap">{latest}{conc}{spots}<div class="sh rv"><h2>往期</h2><span class="eyebrow">Archive · {len(ws)}</span></div><ul class="arch">{arch}</ul></div></main>"""
    return page("週末去哪玩 🐧", INDEX_CSS, body)


CONCERT_CSS = """
.ccover{background:#16140f;color:#f5f0e6;position:relative}
.ccover .top{position:relative}
.ccover .inner{display:grid;grid-template-columns:1fr;gap:40px;padding:64px 0 64px}
.ccover h1{font-family:"Noto Serif TC",serif;font-weight:900;font-size:clamp(3.4rem,10vw,7.4rem);line-height:1;margin:14px 0 18px;letter-spacing:-.02em}
.ccover .dek{color:#c9c1b3;max-width:30em;margin:0 0 22px}
.ccover .upd{font-size:.72rem;letter-spacing:.18em;color:#9b9384}
.ccover .eyebrow{color:var(--acc)}
.nextdl{display:block;border-top:1px solid #f5f0e6;padding-top:20px;text-decoration:none;color:inherit}
.nextdl .eyebrow{color:#f5f0e6;opacity:.7}
.nextdl .when{font-family:Fraunces,"Noto Serif TC",serif;font-weight:300;font-size:clamp(3rem,8vw,5.6rem);line-height:1;margin:14px 0 6px;color:#ff7a4d;letter-spacing:-.02em}
.nextdl .when small{font-size:.32em;letter-spacing:.06em;margin-left:.4em;color:#f5f0e6;font-family:"Noto Sans TC",sans-serif;font-weight:500}
.nextdl b{font-family:"Noto Serif TC",serif;font-size:clamp(1.4rem,3vw,2rem);display:block;margin:8px 0 2px}
.nextdl .what{color:#c9c1b3}
.nextdl .cd{display:inline-block;margin-top:14px;font-size:.78rem;letter-spacing:.16em;border:1px solid #ff7a4d;color:#ff7a4d;padding:4px 10px}
@media(min-width:900px){.ccover .inner{grid-template-columns:6fr 5fr;gap:72px;align-items:end;padding:110px 0 80px}}
.tl{padding:72px 0 8px}
.tl ol{list-style:none;margin:18px 0 0;padding:0}
.tl li a{display:grid;grid-template-columns:11em 1fr auto;gap:4px 22px;align-items:baseline;padding:14px 0;border-bottom:1px solid var(--rule);text-decoration:none;color:inherit}
.tl li:first-child a{border-top:1px solid var(--ink)}
.tl .t{font-family:Fraunces,serif;font-size:1.15rem;color:var(--acc);white-space:nowrap}
.tl .t small{font-family:"Noto Sans TC",sans-serif;font-size:.72rem;color:var(--mute);margin-left:4px}
.tl b{font-family:"Noto Serif TC",serif;font-size:1.05rem}
.tl .l{color:var(--mute);font-size:.86rem;margin-left:8px}
.tl .ar{font-family:Fraunces,serif}
.tl a:hover b{color:var(--acc)}
@media(max-width:620px){.tl li a{grid-template-columns:1fr auto}.tl .t{grid-column:1/-1}.tl .l{display:block;margin:2px 0 0}}
.ccover .top{display:flex;justify-content:space-between;align-items:center;padding:22px clamp(20px,5vw,56px);border-bottom:1px solid rgba(245,240,230,.14)}
.ccover a{color:inherit}
.cpage .sechead h2{font-size:clamp(2.4rem,6.4vw,4.8rem);line-height:1.05}
.cpage .sechead .lat{white-space:nowrap}
.cc>*{min-width:0}
.cc dd{overflow-wrap:anywhere}
.cc .media img{aspect-ratio:auto}
.cc .sub{font-size:.8rem;letter-spacing:.06em;color:var(--mute);margin:-6px 0 18px}
.cc dl{display:grid;grid-template-columns:5.2em 1fr;gap:10px 16px;margin:0 0 26px;font-size:.92rem;line-height:1.7}
.cc dt{font-size:.68rem;letter-spacing:.2em;color:var(--mute);padding-top:.3em}
.cc dd{margin:0}
.cc dd.k{font-weight:700}
.btn{display:inline-flex;gap:10px;align-items:center;background:var(--ink);color:var(--paper);text-decoration:none;font-size:.84rem;letter-spacing:.16em;font-weight:700;padding:12px 20px;transition:background .3s}
.btn:hover{background:var(--acc)}
.btn i{font-style:normal;font-family:Fraunces,serif}
.ent .flag.next{background:#ff7a4d}
"""

TZ8 = datetime.timezone(datetime.timedelta(hours=8))

def _dt(s):
    return datetime.datetime.fromisoformat(s).replace(tzinfo=TZ8)

def _fmt(s):
    d = _dt(s)
    return f"{d.month}/{d.day}", f"（{WK[d.weekday()]}）{d:%H:%M}"

COUNTDOWN_JS = """<script>(function(){var el=document.querySelectorAll('[data-at]');function f(){var now=Date.now();el.forEach(function(e){var t=new Date(e.dataset.at).getTime()-now;
if(t<=0){e.textContent='已截止';return}var h=Math.floor(t/36e5),m=Math.floor(t%36e5/6e4);e.textContent=h>=48?('還有 '+Math.floor(h/24)+' 天'):('還有 '+h+' 小時 '+m+' 分');});}
f();setInterval(f,30000);})();</script>"""

def render_concerts(d, now=None):
    items = d["items"] if isinstance(d, dict) else d
    upd = d.get("updated", "") if isinstance(d, dict) else ""
    now = now or datetime.datetime.now(TZ8)
    def upcoming(e):
        return [k for k in e.get("keydates", []) if _dt(k["at"]) > now]
    far = "9999-12-31T00:00"
    key = lambda e: (upcoming(e)[0]["at"] if upcoming(e) else far, e.get("dates", ""))
    secs = [("open", "現在可以登記／購票", "Open now"), ("soon", "快要開放", "Coming soon")]
    allup = sorted(((k, e) for e in items for k in upcoming(e)), key=lambda x: x[0]["at"])
    feat = next((e for e in items if e.get("feature") and upcoming(e)), None)
    fk = upcoming(feat)[0] if feat else (allup[0][0] if allup else None)
    fe = feat or (allup[0][1] if allup else None)
    ids = {}
    out, n = [], 0
    for st, label, en in secs:
        lst = sorted([e for e in items if e.get("status") == st], key=key)
        if not lst: continue
        arts = []
        for e in lst:
            n += 1; ids[e["slug"]] = n
            up = upcoming(e)
            fl = ""
            if up:
                a, b = _fmt(up[0]["at"])
                fl = f'<span class="flag{" next" if fk and up[0] is fk else ""}">下一關 {a} {b[3:]}</span>'
            rows = [("演出", E(e.get("dates")), "k"), ("地點", f'{E(e.get("venue"))}・{E(e.get("city"))}', "")]
            if e.get("reg_window"): rows.append(("登記", E(e["reg_window"]), ""))
            if e.get("sale_time"): rows.append(("售票", E(e["sale_time"]), ""))
            rows += [("平台", E(e.get("platform")), ""), ("票價", E(e.get("price")), "")]
            if e.get("requirements"): rows.append(("規定", E(e["requirements"]), ""))
            dl = "".join(f'<dt>{a}</dt><dd class="{c}">{b}</dd>' for a, b, c in rows)
            arts.append(f"""<article class="ent cc rv" id="c{n}"><figure class="media" style="margin-top:0;margin-bottom:0">{img(e.get('image',''), e.get('artist','') + ' 演唱會')}</figure>
<div class="txt"><div class="head"><span class="num">{n:02d}</span><span class="kind">{E(e.get('platform','').split('（')[0])}</span>{fl}</div>
<h3>{E(e.get('artist'))}</h3><p class="sub">{E(e.get('name'))}</p><dl>{dl}</dl>
<a class="btn" href="{E(e.get('url'))}" target="_blank" rel="noopener">官方售票頁 <i>→</i></a></div></article>""")
        out.append(f"""<section class="grp"><div class="sechead rv"><h2>{label}</h2><div class="side"><span class="lat">{en}</span><span class="eyebrow"><b>{len(lst)}</b> 場</span></div></div>{''.join(arts)}</section>""")
    nxt = ""
    if fk:
        a, b = _fmt(fk["at"])
        nxt = f"""<a class="nextdl" href="#c{ids.get(fe['slug'],1)}"><div class="eyebrow">Next Deadline · 最近的截止</div><div class="when">{a}<small>{b}</small></div>
<b>{E(fe.get('artist'))}</b><span class="what">{E(fk['label'])}・{E(fe.get('platform','').split('（')[0])}</span><br><span class="cd" data-at="{_dt(fk['at']).isoformat()}"></span></a>"""
    tl = "".join(f'<li><a href="#c{ids[e["slug"]]}"><span class="t">{_fmt(k["at"])[0]}<small>{_fmt(k["at"])[1]}</small></span><span><b>{E(e.get("artist"))}</b><span class="l">{E(k["label"])}</span></span><span class="ar">→</span></a></li>' for k, e in allup[:8])
    nopen = sum(1 for e in items if e.get("status") == "open")
    body = f"""<header class="ccover"><div class="top"><a class="brand" href="index.html">週末去哪玩</a><nav class="toplinks"><a href="index.html">首頁</a><a href="hidden-spots.html">私藏景點</a></nav></div>
<div class="wrap inner"><div><div class="eyebrow">Concert Registration · Taiwan</div><h1>演唱會登記</h1>
<p class="dek">近期開放登記、優先購與開賣的演唱會。{len(items)} 場，其中 {nopen} 場現在就能登記或購票，按截止時間排好了。</p>
<div class="upd">Updated {E(upd)}　·　{E(d.get('note','時間皆為台灣時間（UTC+8）') if isinstance(d, dict) else '時間皆為台灣時間（UTC+8）')}</div></div>{nxt}</div></header>
<main class="cpage"><div class="wrap">{f'<section class="tl rv"><div class="eyebrow">Timeline · 接下來的關鍵時間</div><ol>{tl}</ol></section>' if tl else ''}{''.join(out)}</div></main>"""
    return page("演唱會登記 · 週末去哪玩", WEEKEND_CSS + CONCERT_CSS, body, COUNTDOWN_JS)

def write(name, s):
    os.makedirs(SITE, exist_ok=True)
    open(os.path.join(SITE, name), "w").write(s); print("wrote", os.path.join(SITE, name))

def main(argv):
    if os.path.isdir(SITE): open(os.path.join(SITE, ".nojekyll"), "a").close()
    if not argv:
        for p in weekend_jsons(): d = json.load(open(p)); write(d["date"] + ".html", render_weekend(d))
        sp = os.path.join(DATA, "hidden-spots.json")
        if os.path.exists(sp): write("hidden-spots.html", render_spots(json.load(open(sp))))
    elif argv[0] == "--concerts":
        pass
    elif argv[0] == "--spots":
        write("hidden-spots.html", render_spots(json.load(open(argv[1]))))
    else:
        for p in argv:
            d = json.load(open(p)); write(d["date"] + ".html", render_weekend(d))
            dst = os.path.join(DATA, os.path.basename(p))
            if os.path.abspath(p) != os.path.abspath(dst): json.dump(d, open(dst, "w"), ensure_ascii=False, indent=1)
    cp = os.path.join(DATA, "concerts.json")
    if os.path.exists(cp) and (not argv or argv[0] == "--concerts"):
        write("concerts.html", render_concerts(json.load(open(cp))))
    write("index.html", render_index())

if __name__ == "__main__":
    main(sys.argv[1:])
