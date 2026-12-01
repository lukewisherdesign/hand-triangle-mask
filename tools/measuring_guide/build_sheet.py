"""Builds the measuring-guide sheet (HTML + SVG) from the renders and the projected guide points.

Step 1: blender -b viewer/hand_mask_face_fit.blend --python tools/measuring_guide/render_guide.py -- <work_dir> viewer/fit_viewer_panel.py
Step 2: python tools/measuring_guide/build_sheet.py <work_dir>
Step 3: open <work_dir>/sheet.html in a browser at 2400 x 1600 and save a screenshot, for example
        msedge --headless=new --window-size=2400,1600 --screenshot=<work_dir>/sheet.png file:///<work_dir>/sheet.html
Then strip the PNG's text chunks and copy it to assets/diagrams/face-measurement-guide.png.
"""
import base64
import json
import sys
from pathlib import Path

G = Path(sys.argv[1])
data = json.loads((G / 'guide_points.json').read_text())
V = data['values_mm']

COL = {1: '#1d64d8', 2: '#7c3aed', 3: '#0f9d58', 4: '#c58a00', 5: '#d6336c',
       6: '#e8590c', 7: '#0b7d77', 8: '#b4183d', 9: '#5b8c00', 10: '#0a84c6'}

M = [  # n, sidebar name, anatomical term, how, direction, value key, view, fit-critical
    (1, 'Cheekbones', 'Bizygomatic breadth · zygion to zygion',
     'Widest point of the cheekbones, straight across, just in front of the ears.', 'Across', 'Cheekbone_width_mm', 'Front', False),
    (2, 'Temple width', 'Bitemporal breadth at brow level',
     'Between the flat sides of the forehead, level with the eyebrows.', 'Across', 'Temple_width_mm', 'Front', False),
    (3, 'Eye socket', 'Lateral orbital rim breadth',
     'Outer bony edge of one eye socket to the other, level with the eye corners. Feel for bone, not the eye corners.', 'Across', 'Eye_socket_width_mm', 'Front', True),
    (4, 'Face height', 'Glabella to menton',
     'From the brow between the eyebrows straight down to the bottom of the chin.', 'Vertical', 'Face_height_mm', 'Front', False),
    (5, 'Nose projection', 'Pronasale to alar–cheek plane',
     'Straight edge across the cheeks beside the base of the nose; measure forward to the nose tip.', 'Front–back', 'Nose_projection_mm', 'Detail', True),
    (6, 'Head width', 'Maximum head breadth · euryon to euryon',
     'Widest part of the head, just above the ears.', 'Across', 'Head_width_mm', 'Front', False),
    (7, 'Head depth', 'Maximum head length · glabella to opisthocranion',
     'From the brow between the eyebrows straight back to the furthest point of the back of the head.', 'Front–back', 'Head_depth_mm', 'Profile', False),
    (8, 'Bridge depth', 'Pronasale to nasion, front–back',
     'Caliper body on the nose tip, pointing straight back; depth rod to the deepest point of the bridge.', 'Front–back', 'Nose_bridge_depth_mm', 'Detail', True),
    (9, 'Socket setback', 'Glabella to lateral orbital rim, front–back',
     'Straight edge level across the brow; measure straight back to the outer bony edge of the eye socket.', 'Front–back', 'Socket_setback_mm', 'Detail', True),
    (10, 'Brow to tip', 'Glabella to pronasale, vertical',
     'Vertical drop from the brow between the eyebrows to the level of the nose tip — not along the nose.', 'Vertical', 'Brow_to_nose_tip_mm', 'Detail', True),
]


def img64(name):
    return 'data:image/png;base64,' + base64.b64encode((G / name).read_bytes()).decode()


def mid(p, a, b):
    return [(p[a][0] + p[b][0]) / 2, (p[a][1] + p[b][1]) / 2]


class Fig:
    def __init__(self, view, crop, height_css):
        self.v = data['views'][view]
        self.p = dict(self.v['points'])
        for k in ('NOSE_CHEEK', 'EYE'):
            self.p[k] = mid(self.p, k + '_L', k + '_R')
        self.crop = crop                     # x, y, w, h in render pixels
        self.k = crop[3] / height_css        # render px per css px
        self.parts, self.dots = [], []
        self.view = view

    def u(self, css):                        # css px -> render px
        return css * self.k

    def ext(self, a, b):
        self.parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="ext"/>' % (*a, *b))

    def dim(self, n, a, b, badge_at=0.5, badge_off=(0, 0)):
        c = COL[n]
        self.parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" class="halo"/>' % (*a, *b))
        self.parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" class="dim" '
                          'marker-start="url(#a%d)" marker-end="url(#a%d)"/>' % (*a, *b, c, n, n))
        bx = a[0] + (b[0] - a[0]) * badge_at + self.u(badge_off[0])
        by = a[1] + (b[1] - a[1]) * badge_at + self.u(badge_off[1])
        r = self.u(17)
        self.parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#fff" stroke-width="%.1f"/>'
                          % (bx, by, r, c, self.u(2.5)))
        self.parts.append('<text x="%.1f" y="%.1f" class="badge" font-size="%.1f">%d</text>'
                          % (bx, by + self.u(6.5), self.u(18), n))

    def dot(self, key, label=None, dx=10, dy=-10, anchor='start'):
        x, y = self.p[key]
        self.dots.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#1b2430" stroke-width="%.1f"/>'
                         % (x, y, self.u(5.5), self.u(2.2)))
        if label:
            self.dots.append('<text x="%.1f" y="%.1f" class="lm" font-size="%.1f" text-anchor="%s">%s</text>'
                             % (x + self.u(dx), y + self.u(dy), self.u(14), anchor, label))

    def svg(self, extra=''):
        x, y, w, h = self.crop
        markers = ''.join(
            '<marker id="a%d" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="%.1f" markerHeight="%.1f" '
            'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 z" fill="%s"/></marker>'
            % (n, self.u(13), self.u(13), c) for n, c in COL.items())
        style = ('.ext{stroke:#5b6675;stroke-width:%.2f;stroke-dasharray:%.1f %.1f;opacity:.75}'
                 '.halo{stroke:#fff;stroke-width:%.2f;opacity:.85;stroke-linecap:round}'
                 '.dim{stroke-width:%.2f;stroke-linecap:butt}'
                 '.badge{fill:#fff;font-weight:700;text-anchor:middle;font-family:"Segoe UI",Arial,sans-serif}'
                 '.lm{fill:#1b2430;font-family:"Segoe UI",Arial,sans-serif;font-style:italic;paint-order:stroke;'
                 'stroke:#fff;stroke-width:%.1f;stroke-linejoin:round}'
                 % (self.u(1.4), self.u(5), self.u(4), self.u(6.5), self.u(2.6), self.u(4)))
        return ('<svg viewBox="%.0f %.0f %.0f %.0f" xmlns="http://www.w3.org/2000/svg"><defs>%s<style>%s</style></defs>'
                '<image href="%s" x="0" y="0" width="%d" height="%d"/>%s%s%s</svg>'
                % (x, y, w, h, markers, style, img64('head_%s.png' % self.view), *self.v['size'],
                   extra, ''.join(self.parts), ''.join(self.dots)))


# ---- front view
F = Fig('front', (170, 150, 1160, 1390), 760)
p = F.p
top = 205
F.ext(p['HEAD_R'], (p['HEAD_R'][0], top - 20)); F.ext(p['HEAD_L'], (p['HEAD_L'][0], top - 20))
F.dim(6, (p['HEAD_R'][0], top), (p['HEAD_L'][0], top))
t_y = 560
F.ext(p['TEMPLE_R'], (p['TEMPLE_R'][0], t_y - 18)); F.ext(p['TEMPLE_L'], (p['TEMPLE_L'][0], t_y - 18))
F.dim(2, (p['TEMPLE_R'][0], t_y), (p['TEMPLE_L'][0], t_y))
F.dim(3, p['EYE_R'], p['EYE_L'], badge_at=0.5, badge_off=(0, 0))
F.dim(1, p['CHEEK_R'], p['CHEEK_L'], badge_at=0.5)
fx = 245
F.ext(p['BROW'], (fx - 18, p['BROW'][1])); F.ext(p['CHIN'], (fx - 18, p['CHIN'][1]))
F.dim(4, (fx, p['BROW'][1]), (fx, p['CHIN'][1]))
for k in ('HEAD_L', 'HEAD_R', 'TEMPLE_L', 'TEMPLE_R', 'EYE_L', 'EYE_R', 'CHEEK_L', 'CHEEK_R', 'BROW', 'CHIN'):
    F.dot(k)
F.dot('BROW', 'glabella', 14, -12)
F.dot('CHIN', 'menton', 14, 22)
front_svg = F.svg()

# ---- profile view
S = Fig('side', (110, 110, 1210, 1360), 760)
p = S.p
dy = 170
S.ext(p['BROW'], (p['BROW'][0], dy - 18)); S.ext(p['HEAD_BACK'], (p['HEAD_BACK'][0], dy - 18))
S.dim(7, (p['BROW'][0], dy), (p['HEAD_BACK'][0], dy))
S.dot('BROW', 'glabella', -12, -12, 'end')
S.dot('HEAD_BACK', 'opisthocranion', -12, 26, 'end')
# outline of the detail picture
C = data['views']['close']
ratio = S.v['px_per_mm'] / C['px_per_mm']
ref_s, ref_c = S.p['BROW'], C['points']['BROW']
cx0, cy0, cw, ch = 100, 60, 1050, 1100
bx = ref_s[0] + (cx0 - ref_c[0]) * ratio
by = ref_s[1] + (cy0 - ref_c[1]) * ratio
box = ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="#1b2430" stroke-width="%.1f" '
       'stroke-dasharray="%.1f %.1f" rx="%.1f"/><text x="%.1f" y="%.1f" class="lm" font-size="%.1f" '
       'text-anchor="end">detail</text>'
       % (bx, by, cw * ratio, ch * ratio, S.u(1.6), S.u(7), S.u(5), S.u(6),
          bx + cw * ratio - S.u(8), by + ch * ratio + S.u(22), S.u(15)))
side_svg = S.svg(box)

# ---- detail view
D = Fig('close', (cx0, cy0, cw, ch), 760)
p = D.p
y8, y9 = 105, 215
D.ext(p['NOSE_TIP'], (p['NOSE_TIP'][0], y8 - 16)); D.ext(p['NASION'], (p['NASION'][0], y8 - 16))
D.dim(8, (p['NOSE_TIP'][0], y8), (p['NASION'][0], y8))
D.ext(p['BROW'], (p['BROW'][0], y9 - 16)); D.ext(p['EYE'], (p['EYE'][0], y9 - 16))
D.dim(9, (p['BROW'][0], y9), (p['EYE'][0], y9))
x10 = 190
D.ext(p['BROW'], (x10 - 16, p['BROW'][1])); D.ext(p['NOSE_TIP'], (x10 - 16, p['NOSE_TIP'][1]))
D.dim(10, (x10, p['BROW'][1]), (x10, p['NOSE_TIP'][1]))
y5 = 1095
D.ext(p['NOSE_TIP'], (p['NOSE_TIP'][0], y5 + 16)); D.ext(p['NOSE_CHEEK'], (p['NOSE_CHEEK'][0], y5 + 16))
D.dim(5, (p['NOSE_TIP'][0], y5), (p['NOSE_CHEEK'][0], y5))
D.dot('BROW', 'glabella', 14, -14)
D.dot('NASION', 'nasion', 16, 8)
D.dot('EYE', 'lateral orbital rim', 16, 6)
D.dot('NOSE_TIP', 'pronasale', -14, -14, 'end')
D.dot('NOSE_CHEEK', 'alar–cheek plane', 16, 6)
detail_svg = D.svg()


def card(n, name, term, how, direction, key, view, critical):
    tag = '<span class="tag">Fit-critical</span>' if critical else ''
    return ('<div class="card" style="--c:%s"><div class="num">%d</div><div class="body">'
            '<div class="row"><h3>%s</h3>%s</div><div class="term">%s</div><p>%s</p>'
            '<div class="meta"><span>%s</span><span>%s view</span><span>Generic head <b>%.1f mm</b></span></div>'
            '</div></div>' % (COL[n], n, name, tag, term, how, direction, view, V[key]))


cards = ''.join(card(*m) for m in M)

html = '''<!doctype html><html><head><meta charset="utf-8"><title>Face measurement guide</title><style>
*{box-sizing:border-box;margin:0;padding:0}
body{width:2400px;height:1600px;background:#f4f6f9;font-family:"Segoe UI",Arial,sans-serif;color:#1b2430}
.page{padding:42px 52px 0}
header{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid #1b2430;padding-bottom:18px}
h1{font-size:50px;font-weight:700;letter-spacing:-.5px}
.sub{font-size:22px;color:#4a5568;margin-top:6px}
.hdr-r{text-align:right;font-size:17px;color:#4a5568;line-height:1.5}
.hdr-r b{color:#1b2430}
.figs{display:flex;gap:26px;margin-top:26px}
.fig{flex:1;display:flex;flex-direction:column;align-items:center;background:#fff;border:1px solid #d9dee6;border-radius:14px;padding:16px 16px 12px;box-shadow:0 2px 10px rgba(20,30,50,.06)}
.fig svg{height:760px;display:block}
.cap{width:100%;display:flex;justify-content:space-between;font-size:17px;margin-top:8px;color:#4a5568}
.cap b{color:#1b2430;font-size:19px}
.cards{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-top:24px}
.card{display:flex;gap:14px;background:#fff;border:1px solid #d9dee6;border-left:7px solid var(--c);border-radius:12px;padding:14px 16px;min-height:188px}
.num{flex:none;width:44px;height:44px;border-radius:50%;background:var(--c);color:#fff;font-weight:700;font-size:23px;display:flex;align-items:center;justify-content:center}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
h3{font-size:22px;font-weight:700}
.tag{font-size:12.5px;font-weight:700;text-transform:uppercase;letter-spacing:.6px;color:#8a1c1c;background:#fde8e8;border-radius:20px;padding:3px 9px;white-space:nowrap}
.term{font-size:15px;font-style:italic;color:#4a5568;margin-top:1px}
.card p{font-size:16px;line-height:1.38;margin-top:7px}
.meta{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:8px;font-size:14px;color:#4a5568}
.meta b{color:#1b2430}
footer{display:grid;grid-template-columns:1.25fr 1.1fr 1fr;gap:30px;margin-top:22px;font-size:16px;line-height:1.45;color:#2d3748}
footer h4{font-size:15px;text-transform:uppercase;letter-spacing:1px;color:#1b2430;margin-bottom:4px}
.fine{font-size:14px;color:#5a6575}
</style></head><body><div class="page">
<header><div><h1>Face Measurement Guide for 3D Mask Fitting</h1>
<div class="sub">The ten measurements the Hand Triangle Mask model uses to fit its head to yours &middot; straight-line distances in millimetres</div></div>
<div class="hdr-r">Orthographic renders of the model&rsquo;s generic adult head<br>Lines run between the model&rsquo;s own guide points<br><b>Take each measurement twice and average</b></div></header>
<div class="figs">
<div class="fig">__FRONT__<div class="cap"><b>A &nbsp;Front view</b><span>widths 1, 2, 3, 6 &middot; height 4</span></div></div>
<div class="fig">__SIDE__<div class="cap"><b>B &nbsp;Right side view</b><span>head depth 7</span></div></div>
<div class="fig">__DETAIL__<div class="cap"><b>C &nbsp;Detail: nose and eye socket</b><span>depths 5, 8, 9 &middot; drop 10</span></div></div>
</div>
<div class="cards">__CARDS__</div>
<footer>
<div><h4>You will need</h4>Calipers that open to at least 160&nbsp;mm, with a depth rod &middot; a short steel rule as a straight edge &middot; a mirror or a helper.
<div class="fine" style="margin-top:6px">Width and height lines are measured across; depth lines (5, 7, 8, 9) straight back into the head, never along the skin.</div></div>
<div><h4>For honest numbers</h4>Keep the head level and the face relaxed. Touch the skin without pressing. If two readings differ by more than about 5&nbsp;mm, take a third. <b>Fit-critical</b> measurements shape the surface the mask rests on: take the most care over these.</div>
<div><h4>About this sheet</h4><div class="fine">Generic-head values are the model&rsquo;s starting numbers, not targets. For fitting a costume mask; not a medical device. Hand Triangle Mask &middot; CC&nbsp;BY-NC&nbsp;4.0 &middot; Luke Wisher. Fan-made, inspired by Angine de Poitrine; not affiliated.</div></div>
</footer></div></body></html>'''
html = (html.replace('__FRONT__', front_svg).replace('__SIDE__', side_svg)
        .replace('__DETAIL__', detail_svg).replace('__CARDS__', cards))
(G / 'sheet.html').write_text(html, encoding='utf-8')
print('sheet.html written', len(html) // 1024, 'KB')
