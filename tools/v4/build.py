"""The Live v4 page builder: the home page (live4-bit.html and live4-bit.js) and the project pages (vt/<slug>.html,
live4-vt.html) that tools/site/build_v4.py turns into the site.

build_v4.py copies this folder to a stage and runs:  python3 -I build.py
It reads the pages build_site.py just wrote (through content.py) and writes its output beside itself.

The home page is built in layers, as it grew: the v3 layout (home3) and its CSS (CSS, EXTRA_CSS, CSS3), then the v4
changes patched onto it (home, CSS4), then build_v4.py's own patches. This file was build4.py to build8.py and
make_bit.py until 16 Dec 2026, cut to what the live site uses; the older prototype pages (trailhead, meguri, the
merged page, live, live2, live3) are in the git history before then.
"""
import html
import html as H
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import content as C  # noqa: E402
from content import load, ROOT  # noqa: E402

ROVER = 'live4-rover-bit.js'   # the bit rover make_bit() writes, in place of the to-scale live4-rover.js


# ---------------------------------------------------------------- the bit rover (was make_bit.py)
BIT_ROVER = r"""      // bit mode: v3's rover and its two-link grabber (v4's scan flash on the camera wedges is kept)
      let bx = 0, by = 0;
      if (act) { const p = (now - act.t0) / (act.type === 'pick' ? 2200 : 1100), it = act.it, ix = (it.x + .5) * CELL, iy = (it.y + .5) * CELL, ox = rx * CELL + Math.cos(rh) * 10, oy = ry * CELL + Math.sin(rh) * 10;
        if (act.type === 'bump') { const k2 = Math.sin(Math.PI * Math.min(1, p * 1.4)) * 7; bx = Math.cos(rh) * k2; by = Math.sin(rh) * k2; }
        if (act.type === 'scan') { const a2 = Math.max(0, 1 - Math.abs(p - .4) * 3); for (const c of CAM) { const cx = (rx + Math.cos(rh) * c.x - Math.sin(rh) * c.y) * CELL, cy = (ry + Math.sin(rh) * c.x + Math.cos(rh) * c.y) * CELL;
          ctx.fillStyle = `rgba(255,255,255,${a2 * .8})`; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, CAM_R * CELL, rh - CAM_FOV / 2, rh + CAM_FOV / 2); ctx.closePath(); ctx.fill(); } }
        if (act.type === 'pick') {   // a two-link arm reaches out, grips and brings the find aboard
          const reach = p < .35 ? p / .35 : p < .5 ? 1 : Math.max(0, 1 - (p - .5) / .45), tx = ox + (ix - ox) * reach, ty = oy + (iy - oy) * reach;
          const mx = (ox + tx) / 2 - Math.sin(rh) * 12 * reach, my = (oy + ty) / 2 + Math.cos(rh) * 12 * reach;
          ctx.strokeStyle = C.ink; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(mx, my); ctx.lineTo(tx, ty); ctx.stroke();
          ctx.strokeStyle = C.yel; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(mx, my); ctx.lineTo(tx, ty); ctx.stroke();
          ctx.fillStyle = C.ind; ctx.beginPath(); ctx.arc(mx, my, 3.5, 0, 7); ctx.fill();
          const grip = p > .3 ? 2 : 6; ctx.strokeStyle = C.ink; ctx.lineWidth = 2.5; const ang = Math.atan2(ty - my, tx - mx);
          for (const s2 of [-1, 1]) { ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx + Math.cos(ang + s2 * .6) * 7, ty + Math.sin(ang + s2 * .6) * 7); ctx.lineTo(tx + Math.cos(ang) * 9 + Math.cos(ang + s2 * 1.57) * grip, ty + Math.sin(ang) * 9 + Math.sin(ang + s2 * 1.57) * grip); ctx.stroke(); }
          if (p > .5) { const sc = Math.max(.2, 1 - (p - .5) * 1.6), fake = { ...it, x: tx / CELL - .5, y: ty / CELL - .5 }; ctx.save(); ctx.globalAlpha = sc;
            it.kind === 'aruco' ? drawAruco(fake, 16 * sc) : drawFind(fake, 14 * sc, now); ctx.restore(); }
          ctx.lineCap = 'butt'; } }
      ctx.save(); ctx.translate(rx * CELL + bx, ry * CELL + by); ctx.rotate(rh);
      ctx.fillStyle = C.ink; for (const [wx, wy] of [[-9, -11], [5, -11], [-9, 7], [5, 7]]) ctx.fillRect(wx, wy, 8, 4);
      ctx.fillStyle = C.ind; ctx.fillRect(-11, -8, 22, 16); ctx.fillStyle = C.yel; ctx.fillRect(4, -4, 6, 8); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(-3, 0, 3, 0, 7); ctx.fill();
      ctx.restore();
"""


def make_bit():
    """Write live4-rover-bit.js from live4-rover.js: the same autonomy, as a small bit character at v3's size
    (19 Nov 2026). Isaac: the to-scale rover reads as stuck on things; either act exactly like the real one, or be a
    'bit' character like v3. This keeps v4's brain (cameras, coverage exploration, A* round a footprint, LIVO cloud, finds, eggs, the 3D
    inset) and changes only how it looks and moves:
      - the world is zoomed out: 14 px cells of 0.45 m (v4: 12 px of 0.15 m), so the rover is about 30 px across like v3,
        and the cameras, footprint, rocks and blind ring keep their real proportions to it;
      - it drives like v3: quick turns on the spot, no slow arcs, a brisker pace;
      - v3's drawn rover and its two-link grabber replace the CAD sprite and bucket.
    """
    s = (HERE / 'live4-rover.js').read_text()

    def swap(old, new, n=1):
        nonlocal s
        assert s.count(old) == n, (s.count(old), old[:70])
        s = s.replace(old, new)

    # scale and pace
    swap('const CELL = 12, MPC = 0.15, SPEED = 0.6 / MPC;', 'const CELL = 14, MPC = 0.45, SPEED = 3.6;   /* bit mode: 0.45 m cells, v3 pace */')
    # reach distances were in 15 cm cells
    swap("< (task.type === 'scan' ? 8 : 4.2))", "< (task.type === 'scan' ? 3 : 1.7))")
    # turn on the spot while acting, like v3 (v4 arcs round, which reads as circling at this size)
    swap("if (Math.abs(da) > .05) { rh += Math.sign(da) * Math.min(Math.abs(da), dt * .9); rx += Math.cos(rh) * dt * .6; ry += Math.sin(rh) * dt * .6; }   // arcs, never a spin on the spot",
         "rh += da * Math.min(1, dt * 8);   // bit mode: turns on the spot, like v3")
    # path following: quick turns, no slow-down in big turns
    swap("turn = Math.abs(da) > .9 ? .35 : 1;", "turn = 1;")
    swap("rh += Math.sign(da) * Math.min(Math.abs(da), dt * 1.6);", "rh += Math.max(-1, Math.min(1, da)) * Math.min(1, dt * 6);")
    # dust sprites at v3's pace and reach (they were tuned in 15 cm cells)
    swap("const sp = (power ? 2 : 3.2) * dt", "const sp = (power ? 1.6 : 2.6) * dt")
    swap("if (d < 3) { if (power)", "if (d < 1.2) { if (power)")
    # the rover itself: v3's bit character and grabber in place of the CAD sprite and bucket
    a = s.index('      // Theseus V from its CAD, to scale; the arm and bucket reach out for pickups\n')
    b = s.index('      ctx.restore();\n', a) + len('      ctx.restore();\n')
    s = s[:a] + BIT_ROVER + s[b:]
    s = '/* GENERATED by make_bit.py from live4-rover.js: edit that file (or make_bit.py), then rerun. */\n' + s
    (HERE / 'live4-rover-bit.js').write_text(s)


# ---------------------------------------------------------------- home page data and the v3 CSS (was build4.py, build5.py)
D = load()
P = D['projects']
YEAR = {p['slug']: p['meta'].split(' · ')[-1] for p in P}
FOUND = [p['slug'] for p in P]   # every project card has a marker, in the home page's order


def flight():
    s = (ROOT / 'assets/figures/havoc2-flight.html').read_text()
    i = s.find('const D =') + len('const D =')
    d, _ = json.JSONDecoder().raw_decode(s[i:].lstrip())
    return {'asc': [[t, round(a, 1)] for t, a in d['asc']], 'dsc': [[t, round(a, 1)] for t, a in d['dsc']],
            'ev': d['events']}


CSS = """
:root{--paper:#ECEAE4;--paper2:#E1DED5;--panel:#F5F4F0;--ink:#1E2126;--mute:#5D626B;--ind:#2E1499;--red:#BB0700;--yel:#FFC908;--org:#FF5102;--leaf:#3E9B5F;--line:#1E212624;
 --head:'Barlow Condensed',Arial Narrow,sans-serif;--body:Sanchez,Georgia,serif;--mono:'Chivo Mono',ui-monospace,monospace;
 --stripe:linear-gradient(90deg,var(--yel) 0 20%,var(--org) 20% 40%,var(--red) 40% 60%,var(--ind) 60% 80%,var(--leaf) 80%)}
.stripe{display:block;height:6px;background:var(--stripe)}
.code{display:inline-flex;align-items:center;gap:10px;font:600 13px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--ink);margin:0 0 14px}
.code i{width:28px;height:12px;background:var(--c,var(--ind));display:inline-block}
.code em{font-style:normal;color:var(--mute)}
*{box-sizing:border-box} html{scroll-padding-top:64px} body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.6 var(--body)}
a{color:inherit} img{max-width:100%;display:block}
.vh{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.mono{font:500 12px/1.4 var(--mono);letter-spacing:.04em}
header.top{position:sticky;top:0;z-index:40;display:flex;align-items:center;gap:24px;padding:0 28px;height:56px;background:color-mix(in srgb,var(--panel) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
header.top::after{content:"";position:absolute;left:0;right:0;bottom:-6px;height:6px;background:var(--stripe)}
header.top .nm{font:700 1.25rem var(--head);letter-spacing:.06em;text-transform:uppercase;text-decoration:none;display:flex;align-items:center;gap:10px}
header.top .nm i{width:30px;height:30px;border:2px solid var(--ink);display:grid;place-items:center;font:normal 600 11px var(--mono);letter-spacing:0}
header.top nav{margin-left:auto;display:flex;gap:4px}
header.top nav a{font:500 13px var(--mono);text-decoration:none;padding:8px 10px;border-radius:6px;color:var(--mute)}
header.top nav a:hover,header.top nav a:focus-visible,header.top nav a.on{color:var(--ink);background:var(--paper2);outline:0}
.btn{display:inline-flex;align-items:center;gap:8px;font:700 15px var(--head);letter-spacing:.12em;text-transform:uppercase;padding:11px 18px;border-radius:2px;border:2px solid var(--ink);background:none;color:var(--ink);cursor:pointer;text-decoration:none;transition:background .2s,color .2s}
.btn:focus-visible{background:var(--ink);color:var(--paper);outline:0}@media (hover:hover){.btn:hover{background:var(--ink);color:var(--paper)}}
.btn.solid{background:var(--ind);border-color:var(--ind);color:#fff}.btn.solid:focus-visible{background:#220E73;border-color:#220E73}@media (hover:hover){.btn.solid:hover{background:#220E73;border-color:#220E73}}
section{position:relative}
.wrap{max-width:1240px;margin:0 auto;padding:0 28px}
.eyebrow{font:600 13px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--mute);margin:0 0 12px;display:flex;align-items:center;gap:10px}
.eyebrow::before{content:"";width:28px;height:12px;background:var(--c,var(--ind))}
h2{font:700 clamp(2.6rem,5vw,4.4rem)/.95 var(--head);margin:0 0 14px;letter-spacing:.01em;text-transform:uppercase}
.intro{max-width:56ch;color:var(--mute);margin:0}

/* 1 explore */
#explore{height:min(88vh,860px);min-height:560px;border-bottom:1px solid var(--line);overflow:hidden}
#arena{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:crosshair;touch-action:manipulation}
.hero-copy{position:absolute;left:28px;top:34px;max-width:520px;z-index:3;pointer-events:none}
.hero-copy>*{pointer-events:auto}
.hero-copy{background:color-mix(in srgb,var(--panel) 90%,transparent);border:2px solid var(--ink);padding:22px 24px 24px;box-shadow:6px 6px 0 var(--ink)}
.hero-copy::before{content:"";display:block;height:6px;background:var(--stripe);margin:-22px -24px 18px}
.hero-copy h1{font:700 clamp(3rem,6vw,5.6rem)/.88 var(--head);margin:0 0 14px;letter-spacing:.01em;text-transform:uppercase}
.hero-copy h1 span{color:var(--ind);display:block}
.hero-copy p{margin:0 0 18px;max-width:42ch;font-size:1.05rem}
.hero-copy .acts{display:flex;flex-wrap:wrap;gap:10px}
.status{position:absolute;left:28px;bottom:22px;z-index:3;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.status .mono b{color:var(--red);font-weight:600}
.status .bar{width:140px;height:4px;background:var(--line);border-radius:2px;overflow:hidden}
.status .bar i{display:block;height:100%;width:0;background:var(--ind);transition:width .4s}
.placard{position:absolute;z-index:4;transform:translate(-50%,calc(-100% - 14px)) scale(.6);opacity:0;transition:opacity .35s,transform .45s cubic-bezier(.2,1.4,.4,1);
 background:var(--panel);border:2px solid var(--ink);border-radius:2px;padding:8px 12px 9px;cursor:pointer;text-align:left;font:inherit;color:var(--ink);box-shadow:0 6px 18px #1d173622;max-width:220px}
.placard.on{opacity:1;transform:translate(-50%,calc(-100% - 14px)) scale(1)}
.placard::before{content:"";position:absolute;left:0;right:0;top:0;height:4px;background:var(--stripe)}
.placard::after{content:"";position:absolute;left:50%;bottom:-8px;width:12px;height:12px;background:var(--panel);border-right:2px solid var(--ink);border-bottom:2px solid var(--ink);transform:translateX(-50%) rotate(45deg)}
.placard b{display:block;font:700 17px/1.05 var(--head);text-transform:uppercase;letter-spacing:.03em;margin-top:3px}
.placard span{display:block;font:500 11px var(--mono);color:var(--red);margin-top:3px}
.placard:hover,.placard:focus-visible{background:var(--yel);outline:0}.placard:hover::after,.placard:focus-visible::after{background:var(--yel)}
.legend{position:absolute;right:24px;bottom:22px;z-index:3;display:flex;gap:14px;flex-wrap:wrap}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:10px;height:10px;display:inline-block;border-radius:2px}

/* 2 flight */
#flight{border-bottom:1px solid var(--line)}
.fl{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);gap:40px}
.fl-steps{padding:90px 0 40vh}
.fl-steps .head{margin-bottom:30vh}
.step{min-height:62vh;display:flex;flex-direction:column;justify-content:center;opacity:.32;transition:opacity .4s}
.step.on{opacity:1}
.step h3{font:700 2.2rem/1 var(--head);text-transform:uppercase;margin:0 0 10px}
.step p{margin:0;max-width:40ch}
.step .mono{color:var(--red);margin-bottom:8px}
.fl-chart{position:sticky;top:76px;height:calc(100vh - 100px);display:flex;flex-direction:column;justify-content:center}
.readout{display:grid;grid-template-columns:repeat(3,1fr);gap:0;border:2px solid var(--ink);border-radius:2px;overflow:hidden;margin-bottom:14px;background:#15171B;color:#FFB22E}
.readout span{color:#9aa0a8!important}
.readout div{padding:12px 16px;border-right:1px solid var(--line)}.readout div:last-child{border-right:0}
.readout b{display:block;font:600 30px/1.1 var(--mono);font-variant-numeric:tabular-nums}
.readout span{font:500 11px var(--mono);color:var(--mute);text-transform:uppercase;letter-spacing:.08em}
#alt{width:100%;height:auto;border:2px solid var(--ink);border-radius:2px;background:var(--panel)}

/* 3 projects */
#projects{padding:100px 0;border-bottom:1px solid var(--line)}
.pj{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr);gap:36px;margin-top:40px;align-items:start}
.plist{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.prow{position:relative;display:grid;grid-template-columns:64px minmax(0,1fr) auto;gap:16px;align-items:center;padding:10px 6px;border-bottom:1px solid var(--line);cursor:pointer;transition:background .2s,padding .25s}
.prow .card{display:block}.prow .icon{display:block;width:64px;height:64px}
.prow h3{font:700 1.3rem/1.05 var(--head);text-transform:uppercase;letter-spacing:.02em;margin:0}
.prow h3 button{all:unset;cursor:pointer}.prow h3 button::after{content:"";position:absolute;inset:0}
.prow h3 button:focus-visible{outline:3px solid var(--red);outline-offset:3px}
.prow p{margin:2px 0 0;font:500 12px var(--mono);color:var(--mute)}
.prow .r{font:500 12px var(--mono);color:var(--red);text-align:right;max-width:150px}
.prow.on{background:var(--panel);padding-left:14px;box-shadow:inset 6px 0 0 var(--yel)}
.prow.on h3{color:var(--ind)}
.preview{position:sticky;top:80px}
.pv{position:relative;aspect-ratio:16/11;border:2px solid var(--ink);border-radius:2px;overflow:hidden;background:#fff;box-shadow:6px 6px 0 var(--ink)}
.pv::before{content:"";position:absolute;left:0;right:0;top:0;height:6px;background:var(--stripe);z-index:3}
.pv iframe,.pv img,.pv .ph{position:absolute;inset:0;width:100%;height:100%;border:0;object-fit:contain;opacity:0;transition:opacity .45s;background:#fff}
.pv .on{opacity:1}
.pv .ph{display:grid;place-items:center;font:500 13px var(--mono);color:var(--mute);opacity:1}
.pv-cap{display:flex;justify-content:space-between;gap:16px;margin-top:12px;align-items:flex-start}
.pv-cap b{font:700 1.6rem/1.05 var(--head);text-transform:uppercase;display:block}
.pv-cap p{margin:4px 0 0;font-size:.95rem;color:var(--mute);max-width:52ch}
.pv-cap .btn{flex:none}

/* 4 orrery */
#orrery{padding:100px 0;border-bottom:1px solid var(--line);background:#14161A;color:var(--paper)}
#orrery .intro{color:#C9C3DD}
#orrery h2{color:var(--paper)}
.orb{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,.6fr);gap:30px;margin-top:36px;align-items:center}
#sky{width:100%;aspect-ratio:1.25;display:block;cursor:pointer;border-radius:2px;border:2px solid #3a3f47;background:radial-gradient(circle at 50% 50%,#22263a,#101216 72%)}
.olist{list-style:none;margin:0;padding:0}
.olist button{all:unset;box-sizing:border-box;width:100%;display:flex;justify-content:space-between;gap:10px;padding:8px 10px;border-radius:8px;cursor:pointer;font:500 13px var(--mono);color:#E6E1F5}
.olist button:hover,.olist button:focus-visible,.olist button.on{background:#ffffff14;color:#fff;outline:0}
.olist button i{font-style:normal;color:var(--yel)}
.mission{font:500 13px/1.5 var(--mono);color:var(--yel);min-height:3em;margin:14px 0 0}

/* about + contact */
#about{padding:100px 0;border-bottom:1px solid var(--line)}
.ab{display:grid;grid-template-columns:240px minmax(0,1fr) minmax(0,.8fr);gap:40px;margin-top:30px}
.ab img{border-radius:2px;border:2px solid var(--ink);aspect-ratio:1;object-fit:cover;width:100%;height:auto;filter:grayscale(1);transition:filter .5s}
.ab img:hover{filter:none}
.ab p{margin:0 0 14px}
.exp{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.exp li{padding:9px 0;border-bottom:1px solid var(--line);font-size:.92rem}
.exp b{display:block;font:700 1.1rem var(--head);text-transform:uppercase;letter-spacing:.02em}.exp i{font:normal 500 11px var(--mono);color:var(--mute)}
.cw{columns:2;column-gap:30px;list-style:none;padding:0;margin:14px 0 0}
.cw a{display:block;padding:5px 0;text-decoration:none;font-size:.95rem;break-inside:avoid}
.cw a b{font:500 11px var(--mono);color:var(--red);display:block}
.cw a:hover span{text-decoration:underline}
#contact{padding:110px 0 140px;text-align:center}
#contact h2{font-size:clamp(2.6rem,6vw,5rem)}
#contact .acts{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin-top:22px}

dialog.full{width:min(1200px,calc(100vw - 24px));height:min(820px,calc(100vh - 24px));padding:0;border:2px solid var(--ink);border-radius:2px;background:var(--panel);color:var(--ink);overflow:hidden}
dialog.full::backdrop{background:#1d1736aa;backdrop-filter:blur(3px)}
.full .g{display:grid;grid-template-columns:minmax(260px,360px) 1fr;height:100%}
.full .side{padding:26px;overflow:auto;border-right:1px solid var(--line)}
.full h3{font:700 2.2rem/1 var(--head);text-transform:uppercase;margin:6px 0 8px}
.full .r{font:500 13px var(--mono);color:var(--red)}
.full dl{font-size:.9rem;margin:14px 0}.full dl div{border-top:1px solid var(--line);padding:6px 0}
.full dt{font:500 11px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}.full dd{margin:0}
.full .live{position:relative;background:#fff}
.full .live iframe,.full .live img{position:absolute;inset:0;width:100%;height:100%;border:0;object-fit:contain}
.full .acts{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}
.full .x{position:absolute;right:12px;top:12px;z-index:2}

.proto-switch{position:fixed;right:12px;bottom:12px;z-index:99;display:flex;gap:4px;align-items:center;background:#111;color:#fff;font:600 12px/1 system-ui,sans-serif;padding:6px;border-radius:8px;box-shadow:0 4px 16px #0005}
.proto-switch a{color:#fff;text-decoration:none;padding:6px 8px;border-radius:5px}.proto-switch a[aria-current]{background:#FFC908;color:#111}

@media (max-width:900px){header.top{padding:0 14px;gap:10px}header.top nav a{padding:8px 5px;font-size:11px}.wrap{padding:0 16px}
 .hero-copy{left:16px;right:16px;top:20px}.hero-copy h1{font-size:2.6rem}.hero-copy p{font-size:.95rem;background:color-mix(in srgb,var(--paper) 85%,transparent)}.legend{display:none}.status{left:16px;bottom:14px}
 .fl{grid-template-columns:1fr}.fl-chart{top:60px;height:auto;padding:12px 0;background:var(--paper);z-index:2}.fl-steps{padding-top:20px}.step{min-height:48vh}.readout b{font-size:20px}
 .pj,.orb,.ab{grid-template-columns:1fr}.preview{position:static;order:-1}.prow .r{display:none}.full .g{grid-template-columns:1fr;grid-template-rows:auto 1fr}.full .side{border-right:0;border-bottom:1px solid var(--line);max-height:45vh}.cw{columns:1}}
@media (max-width:600px){header.top .nm{font-size:.95rem}header.top nav a:nth-child(n+5){display:none}}
"""


CUBES = [
    {'key': 'rank', 'name': 'Green', 'col': '#3E9B5F', 'label': '1st of 17', 'sub': 'Theseus V, ARC 2026'},
    {'key': 'apogee', 'name': 'Blue', 'col': '#2E1499', 'label': 'About 540 m', 'sub': 'HAVOC-2 first flight'},
    {'key': 'drc', 'name': 'Red', 'col': '#BB0700', 'label': '0 ERC errors', 'sub': 'OSIRIS V0 schematic'},
    {'key': 'sims', 'name': 'Orange', 'col': '#FF5102', 'label': '200 simulated flights', 'sub': 'Airbrake controllers'},
    {'key': 'rows', 'name': 'Yellow', 'col': '#FFC908', 'label': '98,218 rows passed', 'sub': 'Launch-site weather station'},
    {'key': 'lighter', 'name': 'White', 'col': '#F5F4F0', 'label': '21% lighter', 'sub': 'Titanium crank arm'},
]


def board_parts():
    s = (ROOT / 'projects/osiris.html').read_text()
    out = []
    for m in re.finditer(r'<button type="button" class="bm-mark( bm-under)?" data-part="(\d)" style="left:([\d.]+)%;top:([\d.]+)%" aria-label="\d\. ([^:]+): ([^"]+)">', s):
        out.append({'n': int(m.group(2)), 'x': float(m.group(3)), 'y': round(float(m.group(4)) * 1.043, 2), 'name': html.unescape(m.group(5)),
                    'detail': html.unescape(m.group(6)), 'under': bool(m.group(1))})
    return out


EXTRA_CSS = """
.top-bulletin{display:flex;align-items:center;gap:14px;background:var(--ink);color:#d9dce1;font:600 12px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;padding:8px 28px;overflow:hidden;white-space:nowrap}
.top-bulletin b{color:var(--leaf);display:inline-flex;align-items:center;gap:7px}
.top-bulletin b::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--leaf);box-shadow:0 0 8px var(--leaf);animation:blink 1.4s steps(2) infinite}
@keyframes blink{50%{opacity:.2}}
.hero-copy h1{font:900 clamp(2.8rem,5.4vw,5rem)/.92 Fraunces,Georgia,serif!important;text-transform:none!important;letter-spacing:-.02em!important}
h2{font-family:Fraunces,Georgia,serif!important;font-weight:900!important;text-transform:none!important;letter-spacing:-.015em!important}
.dlog{position:absolute;right:22px;top:22px;bottom:70px;width:300px;z-index:3;display:flex;flex-direction:column;background:color-mix(in srgb,var(--panel) 92%,transparent);border:2px solid var(--ink);box-shadow:6px 6px 0 var(--ink)}
.dlog::before{content:"";display:block;height:6px;background:var(--stripe)}
.dlog .hd{display:flex;justify-content:space-between;align-items:center;padding:9px 12px;border-bottom:1px solid var(--line);font:600 12px var(--mono);letter-spacing:.08em;text-transform:uppercase}
.dlog .hd b{color:var(--red)}
.dlog ol{list-style:none;margin:0;padding:6px;overflow:auto;flex:1}
.dlog li{animation:slidein .45s cubic-bezier(.2,1,.3,1)}
@keyframes slidein{from{opacity:0;transform:translateX(18px)}}
.dlog button{all:unset;box-sizing:border-box;width:100%;display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:center;padding:8px 6px;border-bottom:1px dashed var(--line);cursor:pointer;font:500 12px/1.35 var(--mono)}
.dlog button b{font-weight:600}.dlog button em{display:block;font-style:normal;color:var(--red)}
.dlog button i{font-style:normal;color:var(--leaf);font-weight:600}
.dlog button:hover,.dlog button:focus-visible{background:var(--yel);outline:0}
.dlog .empty{font:500 12px/1.5 var(--mono);color:var(--mute);padding:10px 8px}
.glyph{width:20px;height:20px;border:1.5px solid var(--ink);display:block}
.glyph.aruco{display:grid;grid-template-columns:repeat(4,1fr);padding:2px;background:#111;border-color:#111}
.glyph.aruco i{display:block}
.tip{position:absolute;z-index:6;transform:translate(14px,-50%);background:var(--ink);color:#fff;padding:7px 10px;font:500 12px/1.35 var(--mono);pointer-events:none;max-width:240px}
.tip b{display:block;font:700 15px/1.1 var(--head);text-transform:uppercase;letter-spacing:.03em}
.tip span{color:var(--yel)}
#instruments{padding:70px 0 40px;border-bottom:1px solid var(--line)}
.inst{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:24px;margin-top:22px;align-items:stretch}
.six{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;padding:22px;background:linear-gradient(180deg,#F1EFEA,#DCD8CE);border:2px solid var(--ink);position:relative}
.six::before{content:"";position:absolute;left:0;right:0;top:0;height:6px;background:var(--stripe)}
.gauge{margin:0;text-align:center;transition:opacity .5s,filter .5s}
.gauge.dim{opacity:.45;filter:grayscale(1)}
.gauge svg{width:100%;max-width:150px}
.gauge .bez{fill:#1b1a17;stroke:#5c564a;stroke-width:2}.gauge .face{fill:#121110}.gauge .tk line{stroke:#e9e3d6;stroke-width:1.2}
.gauge .gl{fill:#b9ad92;font:600 7px var(--head);letter-spacing:.14em;text-anchor:middle;text-transform:uppercase}
.gauge .gv{fill:#FFB22E;font:600 13px var(--mono);text-anchor:middle}
.gauge .gu{fill:#b9ad92;font:600 5.5px var(--head);letter-spacing:.12em;text-anchor:middle}
.gauge .needle{transform-origin:50px 50px;transform:rotate(calc(var(--a) + 90deg));transition:transform 1.6s cubic-bezier(.3,1.4,.5,1)}
.gauge .needle path{stroke:var(--leaf);stroke-width:2.4;stroke-linecap:round}.gauge .needle circle{fill:#d9d2c0}
.gauge.zero .needle{transform:rotate(-135deg)}
.gauge figcaption{font:600 12px/1.3 var(--head);letter-spacing:.12em;text-transform:uppercase;margin-top:6px}
.ginfo{display:flex;justify-content:space-between;align-items:center;gap:14px;margin-top:12px;flex-wrap:wrap}
.status-panel{border:2px solid var(--ink);background:var(--panel);display:flex;flex-direction:column}
.status-panel .sp{padding:12px 16px;border-bottom:1px solid var(--line)}
.status-panel .sp:last-child{border-bottom:0}
.status-panel .k{font:600 11px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--mute);display:flex;justify-content:space-between}
.status-panel b{display:block;font:700 1.25rem/1.1 var(--head);text-transform:uppercase;margin:4px 0 2px}
.status-panel p{margin:0;font-size:.92rem}
.lampx{display:inline-flex;align-items:center;gap:6px;color:var(--leaf)}.lampx::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--leaf);box-shadow:0 0 8px var(--leaf)}
.pj2{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:28px;margin-top:36px;align-items:start}
.pgrid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.pcard{position:relative;background:#FFF7DA;border:2px solid var(--ink);display:flex;flex-direction:column;padding:12px 14px 14px;transition:transform .2s,box-shadow .2s}
.pcard:hover,.pcard:focus-within,.pcard.on{transform:translate(-3px,-3px);box-shadow:6px 6px 0 var(--ink)}
.pcard.on{box-shadow:6px 6px 0 var(--ind)}
.pcard .icon{display:block;width:100%;aspect-ratio:1;margin:0 auto 6px}
.pcard h3{font:900 1.06rem/1.15 Fraunces,Georgia,serif;margin:0 0 4px}
.pcard h3 button{all:unset;cursor:pointer}.pcard h3 button::after{content:"";position:absolute;inset:0}
.pcard h3 button:focus-visible{outline:3px solid var(--red);outline-offset:4px}
.pcard .m{font:500 11px var(--mono);color:var(--mute);margin:0}
.pcard .r{font:600 12px var(--mono);color:var(--red);margin:8px 0 0}
.pcard .pill{margin-top:auto;align-self:flex-start;font:700 12px var(--head);letter-spacing:.12em;text-transform:uppercase;background:var(--red);color:#fff;padding:6px 10px;margin-top:10px;transition:transform .2s}
.pcard:hover .pill{transform:translateY(-2px)}
.preview2{position:sticky;top:80px}
.systems{padding:100px 0;border-bottom:1px solid var(--line)}
.sys{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin-top:30px}
.panel2{border:2px solid var(--ink);background:var(--panel);position:relative;box-shadow:6px 6px 0 var(--ink)}
.panel2::before{content:"";display:block;height:6px;background:var(--stripe)}
.panel2 .ph2{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:14px 18px 6px}
.panel2 h3{font:900 1.5rem/1.1 Fraunces,Georgia,serif;margin:0}
.panel2 .note{font:500 12px/1.5 var(--mono);color:var(--mute);padding:0 18px 14px;margin:0}
#ab{width:100%;height:auto;display:block;border-top:1px solid var(--line);border-bottom:1px solid var(--line);touch-action:none}
.abro{display:grid;grid-template-columns:repeat(3,1fr)}
.abro div{padding:10px 16px;border-right:1px solid var(--line)}.abro div:last-child{border-right:0}
.abro b{display:block;font:600 22px var(--mono)}.abro span{font:500 11px var(--mono);color:var(--mute);text-transform:uppercase;letter-spacing:.08em}
.abctl{display:flex;gap:12px;align-items:center;padding:10px 18px;border-top:1px solid var(--line);font:500 12px var(--mono)}
.abctl input{flex:1;accent-color:var(--org)}
#pcb{position:relative;border-top:1px solid var(--line);border-bottom:1px solid var(--line);background:#fff}
#pcb img{width:100%;height:auto;display:block}
#pcb-svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.trace{fill:none;stroke:var(--c);stroke-width:.7;stroke-linejoin:round;opacity:.75;stroke-dasharray:1.2 1.2;transition:opacity .3s,stroke-width .3s}
.trace.power{stroke-width:1}
#pcb.focus .trace{opacity:.15}#pcb.focus .trace.lit{opacity:1;stroke-width:1.3}
.pulse{filter:drop-shadow(0 0 1px #000)}
.pm{position:absolute;transform:translate(-50%,-50%);width:28px;height:28px;border-radius:50%;border:2px solid var(--ink);background:var(--yel);font:700 13px var(--mono);cursor:pointer;z-index:2;color:var(--ink)}
.pm.under{background:#fff;border-style:dashed}
.pm:hover,.pm:focus-visible{background:var(--ink);color:var(--yel);outline:0}
.pcb-cap{padding:10px 18px;font-size:.92rem;min-height:3.2em;margin:0}
.pcb-leg{display:flex;gap:14px;flex-wrap:wrap;padding:0 18px 14px;font:500 12px var(--mono)}
.pcb-leg span{display:inline-flex;align-items:center;gap:6px}.pcb-leg i{width:16px;height:4px;display:inline-block}
.redband{background:var(--red);color:#FFF6DE;padding:80px 0}
.redband h2{color:#FFF6DE}
.redband .eyebrow{color:#ffd9cf}.redband .eyebrow::before{background:var(--yel)}
.xp{list-style:none;margin:28px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,1fr);gap:0 40px}
.xp li{display:flex;justify-content:space-between;gap:20px;padding:12px 0;border-top:1px solid #ffffff44}
.xp b{display:block;font:900 1.1rem Fraunces,Georgia,serif}.xp span{font-size:.92rem}.xp i{font:normal 500 12px var(--mono);white-space:nowrap;color:var(--yel)}
.redband .edu{margin-top:22px;font-size:.95rem}
.term{background:#15171B;border:2px solid var(--ink);color:#FFB22E;font:500 15px/1.6 var(--mono);padding:20px 24px;box-shadow:6px 6px 0 var(--ink);margin-top:26px}
.term .hd{color:var(--leaf);margin:0 0 10px}
.term ul{list-style:none;margin:0;padding:0;columns:2;column-gap:40px}
.term a{display:grid;grid-template-columns:100px 1fr;text-decoration:none;padding:2px 4px;break-inside:avoid}
.term a:hover,.term a:focus-visible{background:#FFB22E;color:#15171B;outline:0}
.ab2{display:grid;grid-template-columns:240px minmax(0,1fr);gap:40px;margin-top:30px}
.ab2 img{border:2px solid var(--ink);aspect-ratio:1;object-fit:cover;width:100%;height:auto;filter:grayscale(1);transition:filter .5s;box-shadow:6px 6px 0 var(--ink)}
.ab2 img:hover{filter:none}
@media (max-width:1100px){.dlog{width:240px}.six{grid-template-columns:repeat(3,1fr)}.inst,.pj2,.sys{grid-template-columns:1fr}.preview2{position:static;order:-1}.pgrid{grid-template-columns:repeat(3,1fr)}}
@media (max-width:900px){.dlog{position:relative;right:auto;top:auto;bottom:auto;width:auto;margin:0 16px;max-height:220px}#explore{height:auto!important;min-height:0!important;display:flex;flex-direction:column;padding-bottom:16px}
 #arena{position:relative!important;height:520px!important;order:2}.hero-copy{position:relative!important;left:auto!important;top:auto!important;margin:16px;order:1}.dlog{order:3}.status{position:relative!important;left:auto!important;bottom:auto!important;margin:10px 16px 0;order:4}
 .pgrid{grid-template-columns:repeat(2,1fr)}.xp{grid-template-columns:1fr}.term ul{columns:1}.term a{grid-template-columns:1fr}.ab2{grid-template-columns:1fr}.ab2 img{max-width:240px}.top-bulletin{padding:8px 16px}}
@media (max-width:600px){.six{grid-template-columns:repeat(2,1fr)}.pgrid{grid-template-columns:1fr 1fr;gap:10px}.pcard{padding:8px}.pcard h3{font-size:.95rem}}
"""

# ---------------------------------------------------------------- home page, v3 layout (was build6.py)
e = html.escape


CSS3 = """
#explore{height:auto!important;min-height:0!important;overflow:visible!important;border-bottom:1px solid var(--line)}
.ex{display:grid;grid-template-columns:minmax(0,1fr) 360px;height:min(84vh,820px);min-height:580px}
#arena-wrap{position:relative;overflow:hidden;border-right:2px solid var(--ink)}
#arena{position:absolute;inset:0;width:100%;height:100%}
.side{display:flex;flex-direction:column;background:var(--panel);min-height:0}
.side::before{content:"";display:block;height:6px;background:var(--stripe);flex:none}
.side .hd{display:flex;justify-content:space-between;align-items:center;padding:10px 14px;border-bottom:1px solid var(--line);font:600 12px var(--mono);letter-spacing:.08em;text-transform:uppercase}
.side .hd b{color:var(--red)}
#latest{display:grid;grid-template-columns:96px 1fr;gap:12px;padding:14px;border-bottom:2px solid var(--ink);min-height:150px;align-items:start;animation:slidein .45s cubic-bezier(.2,1,.3,1)}
#latest .lt-ic{width:96px;height:96px;display:grid;place-items:center;background:#FFF7DA;border:2px solid var(--ink)}
#latest .lt-ic .icon{display:block;width:100%;height:100%}
#latest .lt-ic .glyph{width:44px;height:44px}
#latest .mono{margin:0 0 4px;color:var(--mute);font-size:11px}
#latest b{display:block;font:900 1.15rem/1.15 Fraunces,Georgia,serif;margin-bottom:4px}
#latest p{margin:0 0 8px;font-size:.9rem}
#latest .btn{padding:7px 12px;font-size:13px}
#latest .empty{grid-column:1/-1;font:500 13px/1.5 var(--mono);color:var(--mute);margin:0}
.side ol{list-style:none;margin:0;padding:6px 8px;overflow:auto;flex:1;min-height:0}
.side li{animation:slidein .45s cubic-bezier(.2,1,.3,1)}
.side .row{all:unset;box-sizing:border-box;width:100%;display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:center;padding:7px 4px;border-bottom:1px dashed var(--line);font:500 12px/1.3 var(--mono)}
button.row{cursor:pointer}button.row:hover,button.row:focus-visible{background:var(--yel);outline:0}
.side .row b{font-weight:600;display:block}.side .row em{font-style:normal;color:var(--mute)}.side .row i{font-style:normal;color:var(--leaf);font-weight:600}
.side .ft{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 14px;border-top:1px solid var(--line);font:600 12px var(--mono)}
.side .ft .btn{padding:8px 12px;font-size:13px}
.counts{display:flex;gap:16px}.counts span b{color:var(--ind);font-size:14px}
.hero-copy{max-width:470px}
.status{left:22px;bottom:16px}
.ab3{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);border-top:1px solid var(--line)}
.ab3 canvas{width:100%;height:auto;display:block;touch-action:none;border-right:1px solid var(--line)}
#ab-model{position:relative;aspect-ratio:1;background:#FFF7DA;margin:0}
#ab-model img{position:absolute;inset:0;width:100%;height:100%}
#ab-model .abf{opacity:0;transition:opacity .12s}#ab-model .abf.on{opacity:1}
#ab-model figcaption{position:absolute;left:12px;bottom:10px;font:600 12px var(--mono);background:var(--panel);border:1.5px solid var(--ink);padding:5px 8px}
#ab-model figcaption b{color:var(--org);font-size:15px}
.abro{grid-template-columns:repeat(4,1fr)!important}
.la{display:grid;grid-template-columns:minmax(0,.75fr) minmax(0,1.25fr);border-top:1px solid var(--line);align-items:start}
#la-board{position:relative;background:#fff;border-right:1px solid var(--line)}
#la-board img{width:100%;height:auto;display:block}
#la-board .pm{transition:box-shadow .15s,background .15s}
#la-board .pm.act{background:var(--leaf);color:#fff;box-shadow:0 0 0 5px rgba(62,155,95,.35),0 0 16px rgba(62,155,95,.9)}
#la{width:100%;display:block;background:#15171B}
.sysv{display:grid;gap:30px;margin-top:30px}
.wires{display:flex;flex-wrap:wrap;gap:12px;padding:10px 18px 16px;font:500 12px var(--mono)}
.wires span{display:inline-flex;align-items:center;gap:6px}.wires i{width:22px;height:8px;display:inline-block;border:1px solid #0004}
#puzzle{padding:100px 0;background:#14161A;color:var(--paper);border-bottom:1px solid var(--line)}
#puzzle h2{color:var(--paper)}#puzzle .intro{color:#C9C3DD}
.pzg{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:26px;margin-top:30px}
#pz{width:100%;height:auto;display:block;border:2px solid #3a3f47;cursor:crosshair}
#pz-orbit{width:100%;height:auto;display:block;border:2px solid #3a3f47;margin-top:14px}
.pzs{font:500 13px/1.5 var(--mono)}
.pzs .big{font:700 3rem/1 var(--head);color:var(--yel)}
#pz-msg{font:500 14px/1.5 var(--mono);color:#E6E1F5;min-height:4.5em}
#pz-msg b{color:var(--yel)}
#pz-list{list-style:none;margin:10px 0;padding:0}#pz-list li{padding:5px 0;border-bottom:1px dashed #ffffff22}#pz-list b{color:var(--yel)}
.pzb{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}
#puzzle .btn{border-color:#E6E1F5;color:#E6E1F5}#puzzle .btn.solid{background:var(--yel);border-color:var(--yel);color:var(--ink)}
#puzzle .btn:disabled{opacity:.4;cursor:not-allowed}
.nowp{display:grid;grid-template-columns:repeat(3,1fr);gap:0;border:2px solid var(--ink);background:var(--panel);margin-top:26px}
.nowp .sp{border-right:1px solid var(--line)}.nowp .sp:last-child{border-right:0}
@media (max-width:1100px){.ex{grid-template-columns:1fr;height:auto}#arena-wrap{height:560px;border-right:0;border-bottom:2px solid var(--ink)}.side{max-height:460px}
 .ab3,.la,.pzg{grid-template-columns:1fr}.ab3 canvas{border-right:0}#ab-model{max-width:340px;margin:0 auto}.nowp{grid-template-columns:1fr}.nowp .sp{border-right:0;border-bottom:1px solid var(--line)}}
@media (max-width:700px){#arena-wrap{height:600px}.hero-copy{position:absolute!important;left:12px!important;right:12px!important;top:12px!important;margin:0!important;padding:14px 16px!important}.hero-copy h1{font-size:2.2rem!important}
 .hero-copy p:not(.eyebrow){font-size:.88rem}.status{display:none}.abro{grid-template-columns:repeat(2,1fr)!important}}
.full .side2{padding:26px;overflow:auto;border-right:1px solid var(--line)}
@media (max-width:1100px){#arena{position:absolute!important;height:100%!important}.hero-copy{position:absolute!important;left:16px!important;top:16px!important;margin:0!important}.full .side2{border-right:0;border-bottom:1px solid var(--line);max-height:45vh}}
#ab-model .ab3d{position:absolute;inset:0;width:100%!important;height:100%!important;cursor:grab;touch-action:none}
#ab-model.gl .abf,#ab-model.gl>img{visibility:hidden}
#ab-model{background:radial-gradient(circle at 50% 40%,#FBFAF6,#E1DED5)}
/* project page */
.pp-head{display:grid;grid-template-columns:220px minmax(0,1fr);gap:30px;padding:60px 0 30px;align-items:center}
.pp-head .card{background:#FFF7DA;border:2px solid var(--ink);box-shadow:6px 6px 0 var(--ink)}.pp-head .icon{display:block;width:100%;aspect-ratio:1}
.pp-head h1{font:900 clamp(2.4rem,5vw,4.2rem)/1 Fraunces,Georgia,serif;margin:6px 0 12px}
.pp-head .out{font-size:1.1rem;max-width:62ch;margin:0}
.facts{display:grid;grid-template-columns:repeat(4,1fr);border:2px solid var(--ink);background:var(--panel);margin:10px 0 0}
.facts div{padding:12px 16px;border-right:1px solid var(--line);font-size:.92rem}.facts div:last-child{border-right:0}
.facts dt{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mute)}.facts dd{margin:4px 0 0}
.back{display:inline-block;margin-top:26px;font:600 13px var(--mono);text-decoration:none}
@media (max-width:800px){.pp-head{grid-template-columns:1fr}.pp-head .card{max-width:200px}.facts{grid-template-columns:1fr 1fr}}
"""


def head(title, extra=''):
    v = 0   # a cache tag for the v3 scripts; home() replaces those script tags
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{title}</title>
<script type="importmap">{{"imports":{{"three":"/assets/vendor/three-0.187.0/three.module.min.js"}}}}</script>
<link rel="stylesheet" href="/assets/css/iso-kit.css"><link rel="stylesheet" href="icons.css">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Chivo+Mono:wght@500;600&display=swap" rel="stylesheet">
<style>@font-face{{font-family:Fraunces;src:url(/assets/fonts/fraunces-900-latin.woff2) format("woff2");font-weight:900;font-display:swap}}
@font-face{{font-family:Sanchez;src:url(/assets/fonts/sanchez-400-latin.woff2) format("woff2");font-weight:400;font-display:swap}}
.card .icon svg{{width:100%;height:100%;display:block}}{CSS}{EXTRA_CSS}{CSS3}</style></head><body>
<a class="vh" href="#main">Skip to content</a>""", v


def data_json():
    proj = [{k: p.get(k) for k in ('slug', 'href', 'title', 'meta', 'summary', 'outcome', 'facts', 'figure', 'image', 'result', 'ratio')} for p in P]
    for q in proj:   # OSIRIS previews as its board photo: the live KiCad viewer is 2.2 MB and flashed white, cyan, then black (design audit 5)
        if q['slug'] == 'osiris': q.update(figure=None, image='/assets/img/projects/osiris-v0-top.jpg', ratio=round(1504 / 1568, 3))
    return json.dumps({'projects': proj, 'found': FOUND, 'cubes': CUBES, 'flight': flight(), 'parts': board_parts()}).replace('</', '<\\/')


def switch(cur):
    links = [('live3', 'Live v3'), ('project-havoc2', 'HAVOC-2 page'), ('live2', 'Live v2')]
    return '<nav class="proto-switch" aria-label="Prototypes">' + ''.join(f'<a href="{k}.html"{" aria-current=page" if k == cur else ""}>{n}</a>' for k, n in links) + '</nav>'


DIALOG = """<dialog class="full" aria-labelledby="f-t"><button class="btn x" type="button" id="f-x">Close</button><div class="g"><div class="side2"><p class="mono" id="f-m"></p><h3 id="f-t"></h3><p class="r" id="f-r"></p><p id="f-o"></p><div id="f-f"></div>
<div class="acts"><a class="btn solid" id="f-h" href="#">Read the write-up</a></div></div><div class="live" id="f-l"></div></div></dialog>"""


def home3():
    h, v = head('Isaac Johan Ziebarth · Live v3')
    icons = ''.join(f'<template id="ic-{p["slug"]}">{p["icon"]}</template>' for p in P)
    cards = ''.join(f"""<li class="pcard card" data-slug="{p['slug']}">{p['icon']}<h3><button type="button" data-open="{p['slug']}">{e(p['title'])}</button></h3>
<p class="m">{e(p['meta'])}</p><p class="r">{e(p['result'])}</p><span class="pill" aria-hidden="true">Tell me more</span></li>""" for p in P)
    frames = ''.join(f'<img class="abf{" on" if d == 0 else ""}" src="/assets/img/projects/airbrakes-f{d}.webp" alt="">' for d in (0, 16, 32, 48, 64, 80))
    xp = ''.join(f'<li><div><b>{e(r)}</b><span>{e(o)}</span></div><i>{e(w)}</i></li>' for r, o, w in D['experience'])
    term = ''.join(f'<li><a href="{c["href"]}"><span>{e(c["meta"].split(" · ")[0])}</span><span>{e(c["title"].upper())}</span></a></li>' for c in D['coursework'])
    bio = ''.join(f'<p>{e(x)}</p>' for x in D['about'][:4])
    wires = [('#8B5A2B', 'BN', 'chip select'), ('#F5F4F0', 'WH', 'SCK'), ('#8E5BD6', 'VT', 'MOSI'), ('#FF7A1A', 'OG', 'MISO / UART TX'), ('#3B82F6', 'BU', 'SDA'),
             ('#FFC908', 'YE', 'SCL / UART RX'), ('#E0282E', 'RD', '+VBATT'), ('linear-gradient(90deg,#E0282E 0 60%,#FFC908 60%)', 'RDYE', '+3.3 V'), ('#1E2126', 'BK', 'ground')]
    wl = ''.join(f'<span><i style="background:{c}"></i>{k} {n}</span>' for c, k, n in wires)
    body = f"""{h}
<div class="top-bulletin" role="note"><b>Available</b>2027 graduate roles and internships · avionics and embedded systems · robotics and autonomy · guidance, navigation and control</div>
<header class="top"><a class="nm" href="#explore"><i>IJZ</i>Isaac Johan Ziebarth</a><nav aria-label="Main"><a href="#explore">Explore</a><a href="#projects">Projects</a><a href="#systems">Systems</a><a href="#puzzle">Puzzle</a><a href="#about">About</a><a href="#contact">Contact</a></nav></header>
<main id="main">
<section id="explore" aria-labelledby="me"><div class="ex"><div id="arena-wrap"><canvas id="arena" aria-label="A rover exploring an endless series of arena sectors with frontier exploration and A* path planning. Click the floor to send it somewhere; hover a find to read it."></canvas>
<div class="hero-copy" data-keep><p class="eyebrow" style="--c:var(--leaf)">01 · Explore</p><h1 id="me">Isaac Johan <span>Ziebarth</span></h1>
<p>I write software that flies, drives and finds its way. This rover runs frontier exploration with A* path planning, like Theseus V at the 2026 Australian Rover Challenge, where we placed 1st of 17. It keeps mapping new sectors for as long as you watch.</p>
<div class="acts"><a class="btn solid" href="#projects">See the projects</a><a class="btn" href="mailto:{D['email']}">Email me</a></div></div>
<div class="tip" id="tip" hidden></div>
<div class="status" data-keep><span class="mono" id="st">booting</span><span class="mono">· click the floor to set a goal</span></div></div>
<aside class="side" aria-label="Field log"><div class="hd">Latest find <span>sector <b id="sector">01</b></span></div>
<p id="rv-say" class="visually-hidden" aria-live="polite"></p><div id="latest"><p class="empty">Nothing yet. ArUco markers are my projects, coloured cubes are results, and the rest is whatever the arena throws up.</p></div>
<div class="hd">Field log <span class="counts"><span>projects <b id="n-proj">0/8</b></span><span>finds <b id="n-find">0</b></span></span></div>
<ol id="log"></ol>
<div class="ft"><span class="mono">coins <b id="coins">0</b> · score <b id="score">0</b></span><button class="btn" type="button" id="showall">Log all projects</button></div></aside></div></section>

<section id="projects" aria-labelledby="ph"><div class="wrap"><p class="eyebrow" style="--c:var(--yel)">02 · Projects</p><h2 id="ph">Projects</h2>
<p class="intro"><span class="on-hover">Hover a card and its model moves; its real figure wakes up in the panel. Click for the full file.</span><span class="on-touch">Tap a card to open its write-up.</span></p>
<div class="pj2"><ul class="pgrid">{cards}</ul>
<div class="preview2" aria-live="polite"><div class="pv" id="pv"><div class="ph">Hover a project</div></div><div class="pv-cap"><div><b id="pv-t"></b><p id="pv-s"></p></div><button class="btn" type="button" id="pv-open" hidden>Open</button></div></div></div>{C.also_html()}</div></section>

<section class="systems" id="systems" aria-labelledby="sh"><div class="wrap"><p class="eyebrow" style="--c:var(--org)">03 · Systems, running</p><h2 id="sh">Two systems you can poke</h2>
<div class="sysv"><div class="panel2"><div class="ph2"><h3>Airbrake controller, on my airbrake design</h3><span class="mono">drag the yellow target</span></div>
<p class="note">After a 2.5 s lockout past burnout, the controller predicts apogee every step and opens the brakes to land on the target; on the right is my FHC-1 airbrake module from its CAD, in the 30kAB layout C airframe from our OpenRocket model, its four flaps turning on their real hinges. Illustrative drag model, not the Hera study: there, three of my four controllers missed a 3,048 m target by 5.0 to 5.5 m RMS on 183 reachable simulated flights.</p>
<div class="ab3"><canvas id="ab" width="1100" height="760" aria-label="Airbrake controller: altitude against time with brakes shut and with the controller, deployment events marked, and a draggable target apogee"></canvas>
<figure id="ab-model"><img src="/assets/img/projects/airbrakes-body.webp" alt="My airbrake design">{frames}<figcaption>FHC-1 flaps <b id="ab-deg">0°</b> · <span id="ab-hud">600 m</span> · drag to orbit</figcaption></figure></div>
<div class="abro"><div><b id="ab-d">-</b><span>brakes open</span></div><div><b id="ab-p">-</b><span>predicted apogee</span></div><div><b id="ab-u">-</b><span>deployment</span></div><div><b id="ab-e">-</b><span>miss at apogee</span></div></div>
<label class="abctl">Target <input id="ab-t" type="range" min="2400" max="3080" value="2900" aria-label="Target apogee in metres"></label></div>
<div class="panel2"><div class="ph2"><h3>OSIRIS V0 on the logic analyser</h3><span class="mono">hover a part</span></div>
<p class="note">The buses are the real V0 netlist: the IMU on SPI1, the barometer and power monitor on I²C1, the microSD on SPI2, a UART out to a JST-PH port, and power from the XT30 through the INA228 shunt and arming key to the buck. Wire colours follow the IEC 60757 codes in the avionics wiring standard I drafted. Traffic timing is illustrative.</p>
<div class="la"><div id="la-board"><img src="/assets/img/projects/osiris-v0-top.jpg" alt="Top view of the OSIRIS V0 board" width="1504" height="1568"></div><canvas id="la" width="1300" height="900" aria-label="Logic analyser traces for each bus on OSIRIS V0"></canvas></div>
<p class="pcb-cap" id="la-cap">Parts light up green while their bus is talking. Hover a numbered part to isolate its bus.</p>
<div class="wires" aria-label="Wire colour key">{wl}</div></div></div></div></section>

<section id="puzzle" aria-labelledby="pzh"><div class="wrap"><p class="eyebrow" style="--c:var(--ind);color:#9aa0a8">04 · Puzzle</p><h2 id="pzh">Find the launch window</h2>
<p class="intro">Every Earth to Mars transfer is worked out live by my digital orrery's own Lambert solver, then hidden. Sweep the scanner across it: warm is cheap, dark is expensive. Click to launch from wherever you are and see how close you came to the optimum.</p>
<div class="pzg"><canvas id="pz" width="1200" height="820" tabindex="0" aria-label="Hidden porkchop plot: departure date across, time of flight up. Move to scan, click or press Enter to launch; arrow keys move the scanner."></canvas>
<div class="pzs"><p>Δv under the scanner, km/s</p><p class="big" id="pz-left">-</p><p id="pz-msg">Loading the solver...</p><ol id="pz-list"></ol>
<div class="pzb"><button class="btn solid" type="button" id="pz-go" disabled>Show me the best</button><button class="btn" type="button" id="pz-again">Try Venus</button></div>
<canvas id="pz-orbit" width="600" height="600" aria-label="The committed transfer, seen from above the Sun"></canvas></div></div></div></section>

<section id="about" aria-labelledby="ah"><div class="wrap"><p class="eyebrow" style="--c:var(--red)">05 · About</p><h2 id="ah">The engineer</h2>
<div class="ab2"><img src="/assets/img/profile.jpg" alt="Isaac Johan Ziebarth" width="800" height="800"><div>{bio}
<div class="nowp"><div class="sp"><span class="k">Now <span class="lampx">nominal</span></span><b>Research assistant</b><p>PX4 flight control and modelling, UQ School of EECS</p></div>
<div class="sp"><span class="k">Also now</span><b>Avionics engineer, UQ Space</b><p>Ground stations, PCBs and the Theseus VI autonomy stack</p></div>
<div class="sp"><span class="k">Next up</span><b>Graduating Nov 2027</b><p>Open to internships and graduate roles in avionics, autonomy and GNC.</p></div></div>
<div class="term"><p class="hd">&gt; QUERY COURSEWORK --ALL ... {len(D['coursework'])} RECORDS</p><ul>{term}</ul></div></div></div></div></section>
<section class="redband" aria-labelledby="xh"><div class="wrap"><p class="eyebrow">06 · Experience</p><h2 id="xh">Service record</h2><ul class="xp">{xp}</ul><p class="edu">{e(D['edu'])}</p></div></section>
<section id="contact" aria-labelledby="ch"><div class="wrap"><p class="eyebrow" style="--c:var(--leaf);justify-content:center">07 · Graduating 2027 · avionics, autonomy, GNC</p><h2 id="ch">Let's build the next one.</h2>
<div class="acts"><a class="btn solid" href="mailto:{D['email']}">Email me</a><a class="btn" href="{D['linkedin']}">LinkedIn</a><a class="btn" href="{D['github']}">GitHub</a><a class="btn" href="{D.get('printables', '')}">Printables</a><a class="btn" href="{D.get('makerworld', '')}">MakerWorld</a></div></div></section>
</main>{DIALOG}{icons}{switch('live3')}
<script type="application/json" id="data">{data_json()}</script>
<script src="live3.js?v={v}"></script><script type="module" src="puzzle.js?v={v}"></script><script type="module" src="ab3d.js?v={v}"></script><script src="/assets/js/site.js"></script></body></html>"""
    return body

# ---------------------------------------------------------------- home page, v4 (was build7.py)
CSS4 = """
#eye{position:absolute;right:14px;bottom:14px;width:340px;height:220px;z-index:4;background:linear-gradient(#F5F4F0,#E1DED5);border:2px solid var(--ink);box-shadow:5px 5px 0 var(--ink)}
.viewsw{position:absolute;right:14px;top:14px;z-index:5;display:flex;border:2px solid var(--ink);background:var(--panel)}
.viewsw button{all:unset;cursor:pointer;font:600 12px var(--mono);letter-spacing:.06em;text-transform:uppercase;padding:7px 10px}
.viewsw button[aria-pressed=true]{background:var(--ink);color:var(--paper)}.viewsw button:focus-visible{outline:3px solid var(--red)}
.snote{position:absolute;right:14px;top:56px;z-index:5;max-width:380px;margin:0;font:500 12px/1.45 var(--mono);background:var(--panel);border:2px solid var(--ink);padding:8px 10px}
#eye canvas{width:100%!important;height:100%!important;display:block}
#eye .lbl{position:absolute;left:8px;top:6px;font:600 11px var(--mono);letter-spacing:.06em;text-transform:uppercase;background:var(--panel);padding:2px 6px;border:1px solid var(--ink);z-index:2}
.sensors{position:absolute;left:22px;bottom:44px;z-index:3;display:flex;gap:12px;flex-wrap:wrap;font:500 11px var(--mono);background:color-mix(in srgb,var(--panel) 85%,transparent);padding:5px 8px;border:1px solid var(--line)}
.sensors span{display:inline-flex;align-items:center;gap:5px}.sensors i{display:inline-block;width:14px;height:8px}
.livo{display:inline-flex;align-items:center;gap:6px;font:600 12px var(--mono);cursor:pointer}
.livo input{accent-color:var(--leaf)}
#space{padding:100px 0;background:#101216;color:var(--paper);border-bottom:1px solid var(--line)}
#space h2{color:var(--paper)}#space .intro{color:#C9C3DD}
.spg{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:28px;margin-top:30px;align-items:start}
#sol{width:100%;height:auto;display:block;border:2px solid #3a3f47;background:radial-gradient(circle at 50% 50%,#1b1f2e,#0b0c10 75%)}
.spc label{display:block;font:600 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:#9aa0a8;margin:16px 0 6px}
.spc input[type=range]{width:100%;accent-color:var(--yel)}
.spc .val{font:600 15px var(--mono);color:#fff;margin:4px 0 0}
.dvm{margin-top:18px;border:2px solid #3a3f47;padding:12px 14px}
.dvm b{font:700 2.6rem/1 var(--head);color:#fff}.dvm span{font:500 12px var(--mono);color:#9aa0a8}
.dvbar{height:10px;background:#22252d;margin-top:10px}.dvbar i{display:block;height:100%;width:40%;transition:width .15s,background .15s}
#mini{width:100%;height:auto;display:block;border:2px solid #3a3f47;margin-top:16px;cursor:crosshair;image-rendering:pixelated;touch-action:none}
.mini-l{display:flex;justify-content:space-between;font:500 11px var(--mono);color:#9aa0a8;margin-top:4px}
#sp-msg{font:500 14px/1.5 var(--mono);color:#E6E1F5;min-height:4.5em;margin-top:14px}#sp-msg b{color:var(--yel)}
#space .btn{border-color:#E6E1F5;color:#E6E1F5}#space .btn.solid{background:var(--yel);border-color:var(--yel);color:var(--ink)}#space .btn:disabled{opacity:.4}
.spb{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
/* motion: one easing token; the card lift animates transform/opacity only (the hard shadow is a pseudo-element) */
:root{--ease-out:cubic-bezier(0.23,1,0.32,1)}
.pcard{transition:transform 200ms var(--ease-out)!important;box-shadow:none!important}
.pcard{isolation:isolate;background:transparent!important}
.pcard::after{content:"";position:absolute;inset:0;background:#FFF7DA;z-index:-1}
.pcard::before{content:"";position:absolute;inset:-2px;background:var(--ink);transform:translate(0,0);opacity:0;z-index:-2;transition:transform 200ms var(--ease-out),opacity 200ms var(--ease-out)}
.pcard:hover::before,.pcard:focus-within::before,.pcard.on::before{transform:translate(6px,6px);opacity:1}
.pcard.on::before{background:var(--ind)}
.dlog li,.side li,#latest{animation-timing-function:var(--ease-out)!important}
dialog.full[open]{animation:dlg-in 200ms var(--ease-out)}
dialog.full[open]::backdrop{animation:dlg-fade 200ms var(--ease-out)}
@keyframes dlg-in{from{opacity:0;transform:scale(.96)}}
@keyframes dlg-fade{from{opacity:0}}
@media (prefers-reduced-motion:reduce){
 .top-bulletin b::before{animation:none}
 .dlog li,.side li,#latest,dialog.full[open],dialog.full[open]::backdrop{animation:none!important}
 .pcard,.pcard::before{transition:none!important}.pcard:hover,.pcard:focus-within,.pcard.on{transform:none}
 .pv iframe,.pv img,#ab-model .abf{transition:none}
 html{scroll-behavior:auto}
}
@media (max-width:1100px){.spg{grid-template-columns:1fr}#eye{width:240px;height:160px}}
@media (max-width:700px){#eye{display:none}.sensors{display:none}}
"""


SPACE = """<section id="space" aria-labelledby="sph"><div class="wrap"><p class="eyebrow" style="--c:var(--ind);color:#9aa0a8">04 · Space</p><h2 id="sph">Drag the launch</h2>
<p class="intro">Pick a launch date and a flight time to Mars. Every move runs a real Lambert solve with my digital orrery's own code and redraws the transfer; the meter shows what it costs from a 200 km Earth orbit to capture at Mars. Find a cheap one and launch it.</p>
<div class="spg"><canvas id="sol" width="1100" height="1000" aria-label="Top-down view of the inner solar system with the transfer from Earth"></canvas>
<div class="spc"><label for="sp-dep">Launch date</label><input id="sp-dep" type="range" min="0" max="120" value="30"><p class="val" id="sp-dep-l">-</p>
<label for="sp-tof">Flight time</label><input id="sp-tof" type="range" min="100" max="450" step="2" value="250"><p class="val" id="sp-tof-l">-</p>
<div class="dvm"><span>Δv, km/s</span><br><b id="sp-dv">-</b><div class="dvbar"><i id="sp-bar"></i></div></div>
<canvas id="mini" width="240" height="176" aria-label="Porkchop map of every launch date and flight time; click or drag to pick"></canvas>
<div class="mini-l"><span>launch date →</span><span>↑ flight time · every transfer, from the orrery</span></div>
<div class="spb"><button class="btn solid" type="button" id="sp-go" disabled>Launch</button><button class="btn" type="button" id="sp-best">Fly the best</button><button class="btn" type="button" id="sp-dest">Go to Venus instead</button></div>
<p id="sp-msg">Loading the solver...</p></div></div></div></section>"""


def home():
    h = home3()
    def rep(a, b, n=1):
        nonlocal h
        h = C.once(h, a, b, n)
    rep('<script type="importmap">', '<script type="importmap">')
    assert '</style>' in h
    h = h.replace('</style>', CSS4 + '</style>', 1)   # into the first style block
    rep("""<p>I write software that flies, drives and finds its way. This rover runs frontier exploration with A* path planning, like Theseus V at the 2026 Australian Rover Challenge, where we placed 1st of 17. It keeps mapping new sectors for as long as you watch.</p>""",
        """<p>I write software that flies, drives and finds its way. Here is Theseus V, drawn to scale from its CAD, as it ran at the 2026 Australian Rover Challenge, where we placed 1st of 17: a Livox MID-360 maps, two 60° cameras find the markers, and A* plans round its own footprint. It keeps covering new sectors for as long as you watch.</p>""")
    rep('<div class="tip" id="tip" hidden></div>', '''<div class="tip" id="tip" hidden></div>
<div class="viewsw" data-keep role="group" aria-label="Map view"><button type="button" data-view="cloud" aria-pressed="true">Point cloud</button><button type="button" data-view="costmap" aria-pressed="false">2D costmap</button><button type="button" data-view="nav2" aria-pressed="false">Nav2</button><button type="button" id="rv-pause" aria-pressed="false">Pause</button></div>
<p class="snote" id="sensors-note" hidden>Theseus V has no 2D LiDAR. Its ground filter keeps MID-360 returns 0.08 to 1.0 m up and Nav2 plans on them, on KISS-SLAM's 15 cm occupancy grid; an earlier build sliced the cloud into a 2D scan with pointcloud_to_laserscan. <b style="color:#111">■</b> occupied · <b style="color:#A028C8">■</b> footprint · <b style="color:#28AAD2">■</b> cost · <b style="color:#E0282E">■</b> latest scan</p>
<p class="snote" id="nav2-note" hidden>How Theseus V drives with Nav2. The planner searches the costmap outward from the rover (<b style="color:#2E1499">■</b> the cells it tried, <b style="color:#C9A000">■</b> its front); a smoother rounds off its grid path (dotted) into the one it drives (red); Regulated Pure Pursuit steers for a point 0.8 m ahead on that path (<b style="color:#C9A000">●</b> in the circle), slowing near obstacles. Cost (<b style="color:#28AAD2">■</b>) falls away over the 1.0 m inflation radius. When it stops making progress, the behaviour tree backs it up 0.3 m and plans again. <b style="color:#3E9B5F">◆</b> places worth exploring.</p>
<div id="eye" data-keep aria-label="3D view of the MID-360 point cloud from behind the rover"><span class="lbl">MID-360 cloud · 3D</span></div>
<div class="sensors" aria-hidden="true"><span><i style="background:rgba(255,201,8,.5)"></i>cameras, 60° · 4 m</span><span><i style="background:#78C8FF"></i>latest LiDAR scan</span><span><i style="background:#2E1499"></i>LiDAR returns</span><span><i style="background:#c8b28a"></i>camera-coloured</span><span><i style="background:#BB0700;height:3px"></i>A* path</span></div>''')
    rep('<span class="mono">coins <b id="coins">0</b> · score <b id="score">0</b></span>', '<label class="livo"><input type="checkbox" id="livo" checked> colour from cameras</label><span class="mono">coins <b id="coins">0</b> · score <b id="score">0</b></span>')
    h = C.sub_once(r'<section id="puzzle".*?</section>', lambda _: SPACE, h, flags=re.S)
    # the header's five items, as settled in site-architecture-2026-11-19.md: Space is reached by scrolling
    rep('<nav aria-label="Main"><a href="#explore">Explore</a><a href="#projects">Projects</a><a href="#systems">Systems</a><a href="#puzzle">Puzzle</a><a href="#about">About</a><a href="#contact">Contact</a></nav>',
        '<nav aria-label="Main"><a href="#projects">Projects</a><a href="#systems">Systems</a><a href="#coursework">Coursework</a><a href="#about">About</a><a href="#contact">Contact</a></nav>')
    # coursework as its own section of cards after Projects (Isaac, 19 Nov 2026), replacing the terminal list in About
    cw = D['coursework']
    h = C.sub_once(r'<div class="term">.*?</ul></div>', '', h, flags=re.S)
    i = h.index('<section class="systems" id="systems"')
    h = h[:i] + ('<section id="coursework" aria-labelledby="cwh"><div class="wrap"><p class="eyebrow" style="--c:var(--leaf)">03 · Coursework</p>'
                 f'<h2 id="cwh">Coursework</h2><p class="intro">{len(cw)} pieces from my degree at UQ, newest first. Each says whether it was mine alone or a team effort.</p>'
                 + C.cw_cards(cw, 'vt/coursework.html') + '<p class="cwmore"><a class="btn" href="vt/coursework.html">All coursework write-ups</a></p></div></section>\n') + h[i:]
    for old, new in (('03 · Systems', '04 · Systems'), ('04 · Space', '05 · Space'), ('05 · About', '06 · About'), ('06 · Experience', '07 · Experience'), ('07 · Graduating', '08 · Graduating')):
        rep(old, new)
    rep('<span class="mono">drag the yellow target</span>', '<span class="mono">scrub along the graph · drag the yellow target</span>')
    h = C.sub_once(r'<script src="live3\.js\?v=\d+"></script><script type="module" src="puzzle\.js\?v=\d+"></script><script type="module" src="ab3d\.js\?v=\d+"></script>',
               lambda m: f'<script src="live4.js?v={V}"></script><script type="module" src="space.js?v={V}"></script><script type="module" src="ab3d.js?v={V}"></script><script type="module" src="rover3d.js?v={V}"></script>', h)
    assert 'live4.js' in h
    rep('<title>Isaac Johan Ziebarth · Live v3</title>', '<title>Isaac Johan Ziebarth · Live v4</title>')
    rep('<meta name="viewport" content="width=device-width,initial-scale=1">', '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#F5F4F0"><meta name="color-scheme" content="light">')
    rep('</style></head>', '</style><link rel="stylesheet" href="polish.css"><link rel="stylesheet" href="fonts3.css"></head>')
    # Three fonts (19 Nov, Isaac's pick): Barlow Condensed dropped; fonts3.css moves its labels to Chivo Mono caps.
    rep('family=Barlow+Condensed:wght@600;700&', '')
    rep("--head:'Barlow Condensed',Arial Narrow,sans-serif", "--head:'Chivo Mono',ui-monospace,monospace")
    h = C.sub_once(r'<nav class="proto-switch".*?</nav>', '<nav class="proto-switch" aria-label="Prototypes"><a href="live4.html" aria-current=page>Live v4</a><a href="live4-bit.html">Bit rover</a><a href="live4-ring.html">v4 archive</a><a href="archive-v3.html">v3 archive</a><a href="/.impeccable/mocks/archive-live/index.html">Old site</a><a href="project-havoc2.html">HAVOC-2 page</a></nav>', h, flags=re.S)
    return h


def js():
    s = (HERE / 'live.js').read_text()
    a, b, c, d, n = (s.index(m) for m in ('/* ---------- 1.', '/* ---------- 2.', '/* ---------- 3.', '/* ---------- 4.', '/* nav highlight */'))
    shared = C.once(s[:a], "document.getElementById('f-x').onclick = () => dlg.close();\n  dlg.addEventListener", "if (dlg) { document.getElementById('f-x').onclick = () => dlg.close();\n  dlg.addEventListener")
    shared = C.once(shared, "dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); });", "dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close(); }); }")
    flight = C.once(s[b:c], "(function flight() {\n", "(function flight() {\n    if (!document.getElementById('alt')) return;\n")
    wake = C.once(s[c:d], "'.prow'", "'.pcard'", 2)   # live.js's project rows are v4's cards
    wake = C.once(wake, 'show(r.dataset.slug), 140)', 'show(r.dataset.slug), 320)')
    wake = C.once(wake, "(function wake() {\n", "(function wake() {\n    if (!document.getElementById('pv')) return;\n")
    # the preview panel takes the shape of the figure it is showing (content.py's ratio)
    old = "t.textContent = p.title;"
    wake = C.once(wake, old, "pv.style.aspectRatio = String(p.ratio || 16 / 11); pv.style.height = ''; " + old, 1)
    # a live figure page grows taller as the panel narrows, so once it loads the panel takes its real height (same
    # origin), up to the window; a taller figure is zoomed down to fit, never scrolled inside the panel (Isaac, 19 Nov
    # 2026: no scrolling windows); a very tall one is scaled to no less than 62% and clipped
    old = "if (el.tagName === 'IFRAME') { el.addEventListener('load', () => { el.dataset.ok = 1; if (cur === slug) el.classList.add('on'); }, { once: true }); if (el.dataset.ok) el.classList.add('on'); }"
    fit = ("const fit = () => { try { const doc = el.contentDocument, d = doc.documentElement, b = doc.body, cap = Math.max(320, innerHeight - 230);"
           " el.style.transform = el.style.width = el.style.height = ''; d.style.overflow = 'hidden'; let h = Math.ceil(Math.max(d.scrollHeight, d.getBoundingClientRect().height));"
           " if (h > cap) { const k = Math.max(.62, cap / h); el.style.transformOrigin = '0 0'; el.style.transform = 'scale(' + k.toFixed(3) + ')'; el.style.width = el.style.height = (100 / k).toFixed(2) + '%'; h = cap; }"   # the frame is scaled, not its content, so pointer positions inside stay true; never below 62%, the rest is clipped
           " el.dataset.h = h; if (cur === slug) { pv.style.aspectRatio = 'auto'; pv.style.height = el.dataset.h + 'px'; } } catch (e) {} };")
    wake = C.once(wake, old, "if (el.tagName === 'IFRAME') { " + fit + " el.addEventListener('load', () => { el.dataset.ok = 1; if (cur === slug) el.classList.add('on'); fit(); setTimeout(fit, 1500); }, { once: true }); if (el.dataset.ok) { el.classList.add('on'); fit(); } }", 1)
    # the header now links a page (Coursework) as well as sections, so only '#' links are watched
    nav = C.once(s[n:], "links.forEach(a => { const s = document.querySelector(a.getAttribute('href')); if (s) io.observe(s); });",
                        "links.forEach(a => { const h = a.getAttribute('href'); const s = h.startsWith('#') && document.querySelector(h); if (s) io.observe(s); });")
    return shared + (HERE / ROVER).read_text() + '\n' + flight + wake + (HERE / 'live4-systems.js').read_text() + '\n  ' + nav

# ---------------------------------------------------------------- project pages and the coursework page (was build8.py)
E = html.escape
BY_SLUG = {p['slug']: p for p in D['projects']}
ORDER = list(BY_SLUG)   # the home page's project cards, in order (crank-arm is coursework only, so it has no card)
HOME = '../live4-vt.html'


VT_CSS = """
@view-transition { navigation: auto; }
/* Morph timing: the hero icon and title travel on the house ease-out; the rest of the page crossfades quickly. */
::view-transition-group(hero-icon), ::view-transition-group(hero-title) { animation-duration: 420ms; animation-timing-function: cubic-bezier(0.23, 1, 0.32, 1); }
::view-transition-old(root), ::view-transition-new(root) { animation-duration: 200ms; }
::view-transition-old(hero-title), ::view-transition-new(hero-title) { height: 100%; width: auto; object-fit: contain; object-position: left center; }
/* Titles differ in size and wrap, so a crossfade ghosts: drop the old snapshot and scale the new one from the card. */
::view-transition-old(hero-title) { display: none; }
::view-transition-new(hero-title) { animation: none; }
@media (prefers-reduced-motion: reduce) { ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; } }
"""


WRITEUP_CSS = """
/* the old site's components the write-ups still use (the OSIRIS board map, spec tables, hidden labels), with the
   colour and font tokens they read; v4 sets --red itself */
:root {
    --yellow: #FFC908;
    --indigo: #2E1499;
    --indigo-deep: #220E73;   
    --red-ink: #BB0600;       
    --red-dark: #9E0500;      
    --orange: #FF5102;
    --white: #FFFFFF;
    --indigo-line: rgb(46 20 153 / 0.3);

    --font-head: "Fraunces", "Georgia", serif;
    --font-body: "Sanchez", "Georgia", serif;
    --font-mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, "Liberation Mono", monospace;   

    --gutter: clamp(16px, 4vw, 48px);
    --measure: 60ch;
    --radius-pill: 999px;
}
:root { accent-color: var(--indigo); caret-color: var(--indigo); }
.visually-hidden {
    position: absolute !important;
    width: 1px; height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
}
.prose h2, .board-map { scroll-margin-top: 5.5rem; }
.fig-open { white-space: nowrap; font-weight: 400; color: inherit; }
.spec { width: 100%; max-width: var(--measure); border-collapse: collapse; font-size: 0.95rem; margin-bottom: 2rem; }
.spec th, .spec td { text-align: left; vertical-align: top; padding: 0.6rem 0.9rem 0.6rem 0; border-top: 1px solid var(--indigo-line); }
.spec tr:last-child th, .spec tr:last-child td { border-bottom: 1px solid var(--indigo-line); }
.spec th { font-size: 0.88rem; font-weight: 700; white-space: nowrap; padding-top: 0.65rem; width: 1%; }
.board-map {
    max-width: 68rem;
    margin: 0 auto 2.75rem;
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 1.25rem;
    align-items: start;
}
.bm-figure { position: relative; border-radius: 12px; overflow: hidden; background: var(--white); }
.bm-figure img { width: 100%; }
.bm-mark {
    position: absolute;
    transform: translate(-50%, -50%);
    width: 1.9rem; height: 1.9rem;
    border-radius: 50%;
    border: 2px solid var(--white);
    background: var(--indigo);
    color: var(--yellow);
    font: 700 0.85rem/1 var(--font-body);
    cursor: pointer;
    box-shadow: 0 1px 4px rgb(0 0 0 / 0.35);
    transition: transform 0.2s ease, background-color 0.2s ease;
}
.bm-mark.bm-under { background: var(--white); color: var(--indigo); border-style: dashed; border-color: var(--indigo); }
.bm-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.55rem; }
.bm-card {
    display: grid;
    grid-template-columns: auto 1fr;
    column-gap: 0.75rem;
    padding: 0.7rem 0.9rem;
    border-radius: 10px;
    background: rgb(255 255 255 / 0.45);
    border: 1.5px solid transparent;
    cursor: default;
    transition: background-color 0.2s ease, border-color 0.2s ease;
}
.bm-num {
    grid-row: span 2;
    width: 1.7rem; height: 1.7rem;
    border-radius: 50%;
    display: grid; place-items: center;
    background: var(--indigo); color: var(--yellow);
    font: 700 0.8rem/1 var(--font-body);
}
.bm-name { font-family: var(--font-head); font-weight: 900; font-variation-settings: "SOFT" 0; font-size: 1.05rem; }
.bm-detail { font-size: 0.88rem; line-height: 1.45; }
.bm-card[data-on], .bm-card:focus-visible { background: var(--orange); border-color: var(--indigo-deep); color: var(--indigo-deep); outline: none; }
.bm-mark[data-on], .bm-mark:focus-visible { transform: translate(-50%, -50%) scale(1.3); background: var(--red); color: var(--white); outline: none; }
@media (max-width: 860px) { .board-map { grid-template-columns: 1fr; } }
@media (prefers-reduced-motion: reduce) { .bm-mark, .bm-card { transition: none; } .bm-mark[data-on] { transform: translate(-50%, -50%); } }
[data-vt="icon"]{view-transition-name:hero-icon}[data-vt="title"]{view-transition-name:hero-title}
"""


PAGE_CSS = VT_CSS + """
@font-face{font-family:Fraunces;src:url(/assets/fonts/fraunces-900-latin.woff2) format("woff2");font-weight:900;font-display:swap}
@font-face{font-family:Sanchez;src:url(/assets/fonts/sanchez-400-latin.woff2) format("woff2");font-weight:400;font-display:swap}
:root{--paper:#ECEAE4;--paper2:#E1DED5;--panel:#F5F4F0;--cream:#FFF7DA;--ink:#1E2126;--mute:#5D626B;--ind:#2E1499;--red:#BB0700;--yel:#FFC908;--org:#FF5102;--leaf:#3E9B5F;
  --head:'Chivo Mono',ui-monospace,monospace;--body:Sanchez,Georgia,serif;--mono:'Chivo Mono',ui-monospace,monospace;
  --stripe:linear-gradient(90deg,var(--yel) 0 20%,var(--org) 20% 40%,var(--red) 40% 60%,var(--ind) 60% 80%,var(--leaf) 80%)}
*{box-sizing:border-box}
html{background:var(--paper);color:var(--ink);font:400 17px/1.6 var(--body)}
body{margin:0}
a{color:var(--ind)}
.vh{position:absolute;left:-9999px}.vh:focus{left:12px;top:12px;z-index:9;background:var(--yel);color:var(--ink);padding:8px 12px}
header.top{position:sticky;top:0;z-index:5;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:0 28px;height:56px;background:var(--panel);border-bottom:2px solid var(--ink)}
header.top .nm{display:flex;align-items:center;gap:12px;font:700 1.1rem var(--head);letter-spacing:.01em;text-transform:uppercase;color:var(--ink);text-decoration:none}
header.top .mk{display:grid;place-items:center;width:30px;height:30px;border:2px solid var(--ink);font:700 11px var(--mono)}
header.top nav{display:flex;gap:2px}
header.top nav a{font:600 13px var(--mono);color:var(--mute);text-decoration:none;padding:8px 10px}
header.top nav a:hover,header.top nav a[aria-current]{color:var(--ink);background:var(--paper2)}
.stripe{height:6px;background:var(--stripe)}
.wrap{max-width:1180px;margin:0 auto;padding:0 28px 80px}
.crumbs ol{list-style:none;display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 26px;padding:0;font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}
.crumbs li+li::before{content:"›";margin-right:8px}
.crumbs a{color:var(--mute);text-decoration:none}.crumbs a:hover{color:var(--ink);text-decoration:underline}
.crumbs [aria-current]{color:var(--ink)}
.panel{position:relative;background:var(--panel);border:2px solid var(--ink);box-shadow:6px 6px 0 var(--ink)}
.panel::before{content:"";position:absolute;left:-2px;right:-2px;top:-2px;height:6px;background:var(--stripe)}
.hero{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:40px;align-items:start}
.hero.solo{grid-template-columns:1fr}
.hero-ic{background:var(--cream);aspect-ratio:1;display:grid;place-items:center}
.hero-ic .icon{display:block;width:84%;aspect-ratio:1}
.hero-ic .ic-bg,.next .ic-bg{fill:#FFF7DA}   /* icons.css only fills it inside .card */
.type{font:600 13px var(--mono);color:var(--mute);margin:6px 0 10px}
h1{font:900 clamp(2.4rem,4.6vw,4rem)/.98 Fraunces,Georgia,serif;letter-spacing:-.01em;margin:0 0 14px;width:fit-content}
.res{font:600 15px var(--mono);color:var(--red);margin:0 0 16px}
.out{margin:0 0 22px;max-width:60ch}
.facts{display:grid;grid-template-columns:auto 1fr;gap:6px 18px;margin:0;padding:16px 0 0;border-top:2px solid var(--ink)}
.facts dt{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mute);padding-top:3px}
.facts dd{margin:0}
.fig{margin-top:56px}
.bar{display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:16px 20px 12px;border-bottom:2px solid var(--ink)}
.bar b{font:700 1.1rem var(--head);text-transform:uppercase;letter-spacing:0}
.bar span{font:500 12px var(--mono);color:var(--mute)}
.fig iframe,.fig img{display:block;width:100%;height:min(72svh,640px);border:0;background:#fff;object-fit:contain}
.fig .cap{font:500 13px/1.5 var(--mono);color:var(--mute);margin:0;padding:10px 16px 12px;border-top:2px solid var(--ink);max-width:none}
.wu{margin-top:40px;padding:22px 24px 26px}
.wu h2{font:900 1.8rem/1 Fraunces,Georgia,serif;margin:4px 0 14px}
.wu ol{margin:0 0 20px;padding-left:1.3em;columns:2;column-gap:40px}
.wu .toc{margin:0 0 8px;padding:12px 0 14px 1.3em;border-bottom:2px solid var(--ink)}
.wu .body{max-width:880px}
.wu .prose h2{font:900 1.6rem/1.05 Fraunces,Georgia,serif;margin:34px 0 10px}
.wu .prose p,.wu .prose li{max-width:68ch}
.wu .prose ol.refs{list-style:none;padding:0;columns:1}
.wu .prose ol.refs li{display:flex;gap:10px;margin:0 0 8px;overflow-wrap:anywhere;font-size:15px}
.wu .prose ol.refs .n{flex:none;min-width:2.2em}
.wu .prose .meta{font:600 13px var(--mono);color:var(--mute)}
.wu .figure{margin:26px 0;max-width:var(--fig-w,100%)}
.wu .figure img{display:block;max-width:100%;height:auto;border:2px solid var(--ink);background:#fff}
.wu .figure figcaption{font:500 13px/1.5 var(--mono);color:var(--mute);margin-top:8px;max-width:72ch}
.wu .figure-embed iframe{display:block;width:100%;aspect-ratio:var(--ratio,1.5);border:2px solid var(--ink);background:#fff}
.wu .figure-code pre{overflow:auto;background:var(--ink);color:#fff;padding:14px 16px;font:500 13px/1.5 var(--mono)}
.wu .embed-phone-note{display:none}
@media (max-width:700px){.wu .figure-embed[data-desktop-only] iframe{display:none}.wu .embed-phone-note{display:block}}
.cwidx{margin-top:44px}
.wu.cw .prose h2{border-top:2px solid var(--ink);padding-top:30px;margin-top:46px}.wu.cw .prose h2:first-child{border-top:0;padding-top:0;margin-top:10px}
.wu .old{margin:30px 0 0;font:500 12px var(--mono)}.wu .old a{color:var(--mute)}
.btn{display:inline-block;font:700 13px var(--head);text-transform:uppercase;letter-spacing:.04em;padding:12px 18px;border:2px solid var(--ink);background:var(--ind);color:#fff;text-decoration:none}
@media (hover:hover){.btn:hover{background:var(--ink)}}
.next{margin-top:56px}
.next a{display:flex;align-items:center;gap:20px;padding:18px 22px;text-decoration:none;color:var(--ink)}
.next .icon{width:84px;aspect-ratio:1;flex:none;background:var(--cream);border:2px solid var(--ink)}
.next small{display:block;font:600 12px var(--mono);text-transform:uppercase;letter-spacing:.08em;color:var(--mute)}
.next b{font:900 1.5rem/1.1 Fraunces,Georgia,serif}
.next a:hover{background:var(--cream)}
footer{border-top:2px solid var(--ink);padding:22px 28px;font:500 12px var(--mono);color:var(--mute);background:var(--panel)}
@media (max-width:820px){.hero{grid-template-columns:1fr;gap:24px}.hero-ic{max-width:420px}.wu ol{columns:1}header.top nav a{padding:8px 5px;font-size:11px}header.top .nm{font-size:1rem}}
@media (max-width:520px){header.top{height:auto;flex-wrap:wrap;row-gap:2px;padding:8px 14px 6px}header.top nav{width:100%;overflow-x:auto;scrollbar-width:none;margin:0 -6px}header.top nav a{white-space:nowrap;padding:10px 7px;font-size:12px}}   /* phones: the links wrap onto a second row rather than disappear */
""" + WRITEUP_CSS


NAV = [('Projects', HOME + '#projects'), ('Systems', HOME + '#systems'), ('Coursework', 'coursework.html'),
       ('About', HOME + '#about'), ('Contact', HOME + '#contact')]


ARCHIVE = '/.impeccable/mocks/archive-live'   # the old live site, unpacked from origin/main 9b79ef3 (19 Nov 2026)


# Fit the lead figure to its content; site.js fits the embedded figures and loads desktop-only frames on wide screens.
FIT_JS = """<script>
// The lead figure's frame takes its figure's whole height, and keeps taking it as the figure grows (a solver that fills in
// a table, fonts arriving), so it never shows a scrollbar of its own (Isaac, 19 Nov 2026), and shrinks to a short one so
// no blank box sits under it. Embedded figures further down are fitted by site.js. Frames stop after 40 resizes so a
// figure sized in vh units cannot chase its own frame; one still growing then gets its scrollbar back, never cut off.
document.querySelectorAll('.fig.panel iframe').forEach(f => {
  let n = 0;
  const fit = () => { try { const d = f.contentDocument, r = d.documentElement; if (!d.body) return; r.style.overflow = 'hidden';
    const bm = parseFloat(getComputedStyle(d.body).marginTop) + parseFloat(getComputedStyle(d.body).marginBottom);
    const h = Math.ceil(Math.max(d.body.scrollHeight, d.body.getBoundingClientRect().height) + bm);   // the figure's own height, up or down
    if (Math.abs(h - f.clientHeight) > 1 && h > 120) { if (n++ < 40) { f.style.height = h + 'px'; f.style.aspectRatio = 'auto'; } else r.style.overflow = ''; } } catch (e) {} };
  const hook = () => { fit(); try { const d = f.contentDocument, ro = new ResizeObserver(fit); ro.observe(d.documentElement); ro.observe(d.body); if (d.fonts) d.fonts.ready.then(fit); } catch (e) {} };
  f.addEventListener('load', hook); try { if (f.contentDocument && f.contentDocument.readyState === 'complete' && f.contentDocument.URL !== 'about:blank') hook(); } catch (e) {}
});
</script>"""


def lead_desktop_only(slug):
    """True when the live page's lead figure only loads on wide screens (a full app); the new page then keeps that
    figure, with its phone note, instead of putting it in the eager figure panel."""
    s = (C.ROOT / 'projects' / f'{slug}.html').read_text()
    m = re.search(r'<figure\b[^>]*>', s[s.index('<main'):])
    return bool(m and 'data-desktop-only' in m.group(0))


LEAD_CAP = {}   # slug -> caption of the lead figure that body_of dropped for the figure panel


def body_of(slug):
    """The live page's write-up (everything after its facts and on-page nav), for the new page: the lead figure is
    dropped (the figure panel above shows it), paths made absolute, and the scroll-reveal class removed."""
    s = (C.ROOT / 'projects' / f'{slug}.html').read_text()
    m = s[s.index('<main'):s.index('</main>')]
    i = m.find('class="on-page"')
    body = m[m.index('</nav>', i) + 6:] if i > 0 else m[m.index('</dl>') + 5:]
    # the lead figure goes when the figure panel above already shows it; a desktop-only lead (Errol's replay app) and a
    # lead that differs from the panel (the weather station's lid-off render) stay, loading lazily below the panel
    lead = re.match(r'\s*<figure\b.*?</figure>', body, re.S)
    shown = (BY_SLUG[slug].get('figure') or BY_SLUG[slug].get('image') or '').rsplit('/', 1)[-1] if slug in BY_SLUG else ''
    if lead and shown and shown in lead.group(0) and not lead_desktop_only(slug):
        body = body[lead.end():]
        cap = re.search(r'<figcaption>(.*?)</figcaption>', lead.group(0), re.S)   # the panel keeps the lead's caption
        LEAD_CAP[slug] = cap.group(1).strip().replace('../assets/', '/assets/') if cap else ''
    elif lead:
        body = body[:lead.end()].replace(' fetchpriority="high"', ' loading="lazy"') + body[lead.end():]
    body = re.sub(r'<nav class="page-nav".*?</nav>', '', body, flags=re.S)   # the new page has its own next-project panel
    body = (body.replace('../assets/', '/assets/').replace('../lichtblick/', '/lichtblick/')
            .replace('href="../index.html', f'href="{HOME}').replace(' reveal"', '"'))
    return body


def head_of(slug):
    """Title, meta line, outcome and facts straight from the live page (for pages content.py doesn't cover)."""
    s = (C.ROOT / 'projects' / f'{slug}.html').read_text()
    g = lambda pat: re.search(pat, s, re.S).group(1).strip()
    facts = re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', g(r'<dl class="facts">(.*?)</dl>'))
    return {'title': g(r'<h1>(.*?)</h1>'), 'meta': g(r'<p class="meta">(.*?)</p>'), 'outcome': g(r'<p class="outcome">(.*?)</p>'), 'facts': facts}


def coursework():
    """The coursework page isn't a project card, so content.py doesn't carry it: take its head from the live page."""
    h = head_of('coursework')
    s = (C.ROOT / 'projects' / 'coursework.html').read_text()
    secs = [re.sub(r'<[^>]+>', '', t) for t in re.findall(r'<h2 id="[^"]+">(.*?)</h2>', s)]
    strip = lambda t: html.unescape(re.sub(r'<[^>]+>', '', t))
    return {'slug': 'coursework', 'title': strip(h['title']), 'meta': strip(h['meta']), 'outcome': strip(h['outcome']), 'result': '',
            'facts': [(strip(k), strip(v)) for k, v in h['facts']], 'icon': '', 'sections': secs}


def page(slug):
    p = BY_SLUG[slug] if slug in BY_SLUG else coursework()
    i = ORDER.index(slug) if slug in ORDER else -1
    nxt = BY_SLUG[ORDER[(i + 1) % len(ORDER)]]
    if p.get('figure') and lead_desktop_only(slug):
        fig = ('', '')
    elif p.get('figure'):
        fig = (f'<iframe src="{E(p["figure"])}" title="Live figure: {E(p["title"])}" loading="lazy"></iframe>',
               p['figure'].rsplit('/', 1)[-1])
    elif p.get('image'):
        fig = (f'<img src="{E(p["image"])}" alt="{E(p["title"])}">', p['image'].rsplit('/', 1)[-1])
    else:
        fig = ('', '')
    facts = ''.join(f'<dt>{E(k)}</dt><dd>{v}</dd>' for k, v in p.get('facts', []))   # values are the live page's own markup
    cur = ' aria-current="page"'
    here = 'Coursework' if slug == 'coursework' else 'Projects'
    # the coursework page opens with a card for each piece (Isaac, 19 Nov 2026); the cards are its index
    cw_index = f'<section class="cwidx" aria-label="All coursework">{C.cw_cards(D["coursework"], lazy=False)}</section>' if slug == 'coursework' else ''
    # a side index (Isaac, 24 Nov 2026): this page's sections, then every project (or every piece of coursework), so a
    # reader can jump within the page or across to the next topic; sticky beside the write-up on wide screens, a plain
    # list above it on narrow ones
    wbody = body_of(slug)
    heads = [(i, re.sub(r'<[^>]+>', '', t)) for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', wbody, re.S)]
    here_list = ''.join(f'<li><a href="#{i}">{E(H.unescape(t))}</a></li>' for i, t in heads)
    others = ''.join(f'<li><a href="{q}.html"{" aria-current=page" if q == slug else ""}>{E(BY_SLUG[q]["title"])}</a></li>' for q in ORDER if q in BY_SLUG)
    toc = (f'<nav class="rail" aria-label="On this page"><p class="rail-h">On this page</p><ol>{here_list}</ol>'
           + ('' if slug == 'coursework' else f'<p class="rail-h">Projects</p><ol class="rail-all">{others}</ol>')
           + '</nav>') if heads else ''
    nav = ''.join(f'<a href="{h}"{cur if n == here else ""}>{n}</a>' for n, h in NAV)
    crumb = '' if slug == 'coursework' else f'<li><a href="{HOME}#projects">Projects</a></li>'   # the home page has no coursework section to link
    hero_ic = f'<div class="hero-ic panel" style="view-transition-name:hero-icon">{p["icon"]}</div>' if p['icon'] else ''
    cap = f'<p class="cap">{LEAD_CAP[slug]}</p>' if LEAD_CAP.get(slug) else ''
    fig_panel = f'<section class="fig panel" aria-label="Live figure"><div class="bar"><b>Live figure</b><span>{E(fig[1])}</span></div>{fig[0]}{cap}</section>' if fig[0] else ''
    return f"""<!doctype html>
<html lang="en-AU"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#F5F4F0">
<title>{E(p['title'])} · Isaac Johan Ziebarth (prototype)</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chivo+Mono:wght@500;600&display=swap">
<link rel="stylesheet" href="/assets/css/iso-kit.css"><link rel="stylesheet" href="../icons.css">
<style>{PAGE_CSS}</style>
<link rel="stylesheet" href="../polish.css">
{RAIL_STYLE}
</head><body>
<a class="vh" href="#main">Skip to content</a>
<header class="top"><a class="nm" href="{HOME}"><span class="mk">IJZ</span>Isaac Johan Ziebarth</a><nav aria-label="Main">{nav}</nav></header>
<div class="stripe"></div>
<main id="main" class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{HOME}">Home</a></li>{crumb}<li aria-current="page">{E(p['title'])}</li></ol></nav>
<section class="hero{'' if p['icon'] else ' solo'}" aria-labelledby="t">
  {hero_ic}
  <div class="hero-tx">
    <p class="type">{E(p['meta'])}</p>
    <h1 id="t" style="view-transition-name:hero-title">{E(p['title'])}</h1>
    <p class="res">{E(p['result'])}</p>
    <p class="out">{E(p['outcome'])}</p>
    <dl class="facts">{facts}</dl>
  </div>
</section>
{fig_panel}{cw_index}
<section class="wu panel{' cw' if slug == 'coursework' else ''}{' has-rail' if toc else ''}" aria-labelledby="wu"><h2 id="wu">The full write-up</h2>{toc}
  <div class="body">{wbody}</div>
  <p class="old"><a href="{ARCHIVE}/projects/{slug}.html">This page on the old site</a></p></section>
<nav class="next panel" aria-label="Next project"><a href="{nxt['slug']}.html" rel="next">{nxt['icon']}<span><small>Next project</small><b>{E(nxt['title'])}</b></span></a></nav>
</main>
{FIT_JS}{RAIL_CSS}
<footer>Prototype page for the real build: the template from the 19 Nov architecture plan. © Isaac Johan Ziebarth. All rights reserved.</footer>
</body></html>
"""


RAIL_STYLE = """<style>
.rail{font:400 14px/1.45 Sanchez,Georgia,serif;margin:0 0 18px}.rail-h{font-weight:600;color:var(--mute);margin:0 0 6px;font-size:14px}
.rail ol{list-style:none;margin:0 0 16px;padding:0;display:grid;gap:2px}.rail a{display:block;padding:5px 8px;color:var(--ink);text-decoration:none;border-left:2px solid transparent}
.rail a:hover{background:var(--paper2,#E1DED5)}.rail a[aria-current]{border-left-color:var(--ink);font-weight:600;background:transparent}
.rail-all a[aria-current=page]{color:var(--ind,#2E1499)}
@media (min-width:1100px){.wu.has-rail{display:grid;grid-template-columns:230px minmax(0,1fr);column-gap:36px}.wu.has-rail>h2{grid-column:1/-1}.wu.has-rail>.old{grid-column:2}
.rail{position:sticky;top:76px;align-self:start;max-height:calc(100svh - 96px);overflow:auto;margin:0}}
@media (max-width:1099px){.rail-all,.rail-h+.rail-all{display:none}.rail ol{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}}
</style>"""


RAIL_CSS = """<script>
(function(){const links=[...document.querySelectorAll('.rail ol:first-of-type a[href^="#"]')];if(!links.length||!('IntersectionObserver' in window))return;
const by=new Map(links.map(a=>[a.getAttribute('href').slice(1),a]));let cur=null;
const io=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){const a=by.get(e.target.id);if(a&&a!==cur){if(cur)cur.removeAttribute('aria-current');a.setAttribute('aria-current','true');cur=a;}}});},{rootMargin:'-15% 0px -70% 0px'});
by.forEach((a,id)=>{const h=document.getElementById(id);if(h)io.observe(h);});})();
</script>"""


HOME_JS = """
<script>
/* Card-to-page view transitions (prototype). Card titles are real links to vt/<slug>.html; the dialog stays for the
   side panel's Open button only. Names go on the clicked card just for the transition, since each name must be unique. */
(() => {
  const slugOf = u => { try { return (new URL(u, location.href).pathname.match(/\\/vt\\/([\\w-]+)\\.html$/) || [])[1]; } catch (e) { return null; } };
  const name = (slug, on) => { const c = document.querySelector(`.pcard[data-slug="${slug}"]`); if (!c) return null;
    c.querySelector('.icon').style.viewTransitionName = on ? 'hero-icon' : ''; c.querySelector('h3').style.viewTransitionName = on ? 'hero-title' : ''; return c; };
  // The live script opens the dialog for any [data-open] click; let card links navigate instead.
  document.addEventListener('click', e => { if (e.target.closest('a[data-open]')) e.stopPropagation(); }, true);
  addEventListener('pageswap', e => { if (!e.viewTransition) return; const s = slugOf(e.activation && e.activation.entry.url); if (!s) return;
    name(s, true); e.viewTransition.finished.finally(() => name(s, false)); });
  addEventListener('pagereveal', e => { if (!e.viewTransition) return; const f = navigation.activation && navigation.activation.from; const s = f && slugOf(f.url); if (!s) return;
    name(s, true); e.viewTransition.finished.finally(() => name(s, false)); });
})();
</script>
"""


HOME_CSS = """<style>""" + VT_CSS + """
.pcard h3 a{all:unset;cursor:pointer}
.pcard h3 a::after{content:"";position:absolute;inset:0}
.pcard:has(h3 a:focus-visible){outline:2px solid var(--ink);outline-offset:4px}
.pcard h3 a:focus-visible{outline:0!important}
</style>"""


def main():
    out = HERE / 'vt'
    out.mkdir(exist_ok=True)
    for slug in ORDER + ['coursework']:
        (out / f'{slug}.html').write_text(page(slug))
    s = (HERE / 'live4-bit.html').read_text()   # the home page main() wrote
    n = 0
    def link(m):
        nonlocal n; n += 1
        return f'<h3><a href="vt/{m.group(1)}.html" data-open="{m.group(1)}">{m.group(2)}</a></h3>'
    s = re.sub(r'<h3><button type="button" data-open="([\w-]+)">(.*?)</button></h3>', link, s)
    s = s.replace('</head>', HOME_CSS + '</head>', 1).replace('</body>', HOME_JS + '</body>', 1)
    s = s.replace('<title>', '<title>VT · ', 1)
    (HERE / 'live4-vt.html').write_text(s)
    print(f'{len(ORDER)} project pages and coursework in vt/, live4-vt.html with {n} card links')

if __name__ == '__main__':
    make_bit()
    (HERE / 'live4-bit.js').write_text(js())
    V = int((HERE / 'live4-bit.js').stat().st_mtime)
    h = C.once(home(), 'live4.js?v=', 'live4-bit.js?v=')
    # the bit rover: same autonomy, v3's size and look, so not 'to scale'
    h = C.once(h, 'Here is Theseus V, drawn to scale from its CAD, as it ran at', 'Here is a pocket-sized Theseus V running the autonomy it ran at')
    assert 'to scale' not in h.split('<h1', 1)[-1].split('</section>', 1)[0], 'the bit rover hero still claims it is drawn to scale'
    h = C.once(h, '<title>Isaac Johan Ziebarth · Live v4</title>', '<title>Isaac Johan Ziebarth · Live v4, bit rover</title>')
    (HERE / 'live4-bit.html').write_text(h)
    main()
