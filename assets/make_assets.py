#!/usr/bin/env python3
"""Generates the isometric 3D SVG graphics used in the README (pure standard library).
Run:  python make_assets.py   (writes banner.svg, attack-chain.svg, evidence-map.svg next to this file)"""
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
SANS = "'Segoe UI','Helvetica Neue',Arial,sans-serif"
MONO = "Consolas,'SFMono-Regular','Courier New',monospace"
C30, S30 = math.cos(math.radians(30)), 0.5


def shade(hex_color, f):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if f >= 1:
        r, g, b = (int(c + (255 - c) * (f - 1)) for c in (r, g, b))
    else:
        r, g, b = (int(c * f) for c in (r, g, b))
    return '#%02x%02x%02x' % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


class Iso:
    def __init__(self, s, ox, oy):
        self.s, self.ox, self.oy = s, ox, oy

    def p(self, x, y, z=0):
        return (self.ox + (x - y) * C30 * self.s, self.oy + (x + y) * S30 * self.s - z * self.s)

    def poly(self, pts, fill, opacity=1.0, stroke=None, sw=1.0, dash=None):
        pp = ' '.join('%.1f,%.1f' % self.p(*q) for q in pts)
        st = ' stroke="%s" stroke-width="%s"' % (stroke, sw) if stroke else ''
        da = ' stroke-dasharray="%s"' % dash if dash else ''
        return '<polygon points="%s" fill="%s" fill-opacity="%s"%s%s/>' % (pp, fill, opacity, st, da)

    def box(self, x, y, z, w, d, h, color, opacity=1.0, edge=None, dash=None):
        ec = edge or shade(color, 1.45)
        out = []
        out.append(self.poly([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)],
                             shade(color, 0.78), opacity, ec, 1, dash))
        out.append(self.poly([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)],
                             shade(color, 0.55), opacity, ec, 1, dash))
        out.append(self.poly([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)],
                             shade(color, 1.12), opacity, ec, 1, dash))
        return '\n'.join(out)

    def line(self, a, b, stroke, sw=1.5, dash=None, opacity=1.0):
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        da = ' stroke-dasharray="%s"' % dash if dash else ''
        return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s" stroke-opacity="%s"%s/>' % (
            x1, y1, x2, y2, stroke, sw, opacity, da)

    def arrow(self, a, b, marker='arr', lift=2.2):
        """Curved dashed arrow between two 3D points."""
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - lift * self.s * 1.4
        return ('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="3" '
                'stroke-dasharray="9 7" marker-end="url(#%s)"/>' % (x1, y1, mx, my, x2, y2, {'arr': '#f43f5e', 'arrc': '#22d3ee', 'arrg': '#fbbf24'}[marker], marker))


def text(x, y, s, size=14, fill='#e5e7eb', weight='normal', anchor='start', family=SANS, opacity=1.0, spacing=0):
    sp = ' letter-spacing="%s"' % spacing if spacing else ''
    return '<text x="%.1f" y="%.1f" font-family="%s" font-size="%s" font-weight="%s" fill="%s" fill-opacity="%s" text-anchor="%s"%s>%s</text>' % (
        x, y, family, size, weight, fill, opacity, anchor, sp, s)


def pill(x, y, w, h, label, fill, tc='#0b1020', size=12):
    return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"/>' % (x, y, w, h, h / 2, fill)
            + text(x + w / 2, y + h / 2 + size * 0.35, label, size, tc, 'bold', 'middle', MONO))


def defs(bg1, bg2, glow):
    return ('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
            '<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="%s" stop-opacity="0.35"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
            '<marker id="arr" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#f43f5e"/></marker>'
            '<marker id="arrc" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#22d3ee"/></marker>'
            '<marker id="arrg" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#fbbf24"/></marker></defs>'
            % (bg1, bg2, glow, glow))


def floor_grid(iso, x0, x1, y0, y1, step, color='#a78bfa', opacity=0.10):
    out = []
    x = x0
    while x <= x1 + 1e-9:
        out.append(iso.line((x, y0, 0), (x, y1, 0), color, 1, None, opacity)); x += step
    y = y0
    while y <= y1 + 1e-9:
        out.append(iso.line((x0, y, 0), (x1, y, 0), color, 1, None, opacity)); y += step
    return '\n'.join(out)


def svg(w, h, body, extra_defs=''):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">\n%s\n'
            '<rect width="%d" height="%d" rx="18" fill="url(#bg)"/>\n%s\n</svg>\n' % (w, h, w, h, extra_defs, w, h, body))


def label(iso, x, y, z, name, sub, col, dy=0, anchor='middle', dx=0):
    lx, ly = iso.p(x, y, z)
    return (text(lx + dx, ly - 24 + dy, name, 14, col, 'bold', anchor, MONO)
            + (text(lx + dx, ly - 8 + dy, sub, 11, '#e0e7ff', 'normal', anchor, MONO) if sub else ''))



# ---------------------------------------------------------------- helpers
def callout(iso, pt, to, name, sub, col, anchor='middle'):
    """Label placed at screen position `to`, joined to the 3D point `pt` by a thin leader line."""
    px, py = iso.p(*pt)
    lx, ly = to
    ty = ly + 6 if ly < py else ly - 20
    out = ['<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity="0.55" stroke-width="1" stroke-dasharray="2 4"/>' % (
        px, py, lx, ty + (14 if ly < py else 6), col)]
    out.append(text(lx, ly, name, 14, col, 'bold', anchor, MONO))
    if sub:
        out.append(text(lx, ly + 16, sub, 11, '#e0e7ff', 'normal', anchor, MONO))
    return '\n'.join(out)


# ---------------------------------------------------------------- banner
def banner():
    W, H = 1200, 420
    iso = Iso(34, 800, 135)
    b = []
    b.append('<ellipse cx="800" cy="260" rx="340" ry="170" fill="url(#glow)"/>')
    b.append(floor_grid(iso, -2, 10.5, -2, 8, 1))
    layers = ['#4c1d95', '#6d28d9', '#7c3aed', '#8b5cf6', '#a78bfa']
    for i, c in enumerate(layers):
        z = i * 0.55
        b.append(iso.box(0, 0, z, 8, 5.5, 0.38, c, 0.9))
        for k in range(1, 6):
            yy = k * 5.5 / 6
            b.append(iso.line((0.4, yy, z + 0.38), (7.6, yy, z + 0.38), '#ffffff', 0.8, None, 0.25))
    zt = 4 * 0.55 + 0.38
    mal = (5.2, 3.6)
    cubes = [(0.9, 0.9, '#22d3ee'), (3.0, 2.2, '#22d3ee'), (5.6, 0.6, '#34d399'), (mal[0], mal[1], '#f43f5e')]
    for (x, y, c) in sorted(cubes, key=lambda t: t[0] + t[1]):
        b.append(iso.box(x, y, zt, 1.1, 1.1, 1.1, c, 1.0))
    dests = [(8.4, -1.0, zt + 2.8, 'mojobiden.com'), (9.4, 3.2, zt + 0.9, 'paymenthacks.com')]
    for (x, y, z, name) in dests:
        b.append(iso.arrow((mal[0] + 0.55, mal[1] + 0.55, zt + 1.1), (x, y + 0.6, z + 0.6), 'arr', 1.4))
        b.append(iso.box(x, y, z, 1.2, 1.2, 1.2, '#f43f5e', 0.16, '#f43f5e', '5 4'))
        lx, ly = iso.p(x + 0.6, y + 0.6, z + 1.2)
        b.append(text(lx + 20, ly - 10, name, 13, '#fda4af', 'bold', 'end', MONO))
    b.append(text(60, 100, 'DUNKLE MATERIE', 58, '#a78bfa', '800', 'start', SANS, 1, 3))
    b.append(text(60, 158, 'RANSOMWARE INVESTIGATION', 34, '#f8fafc', '800', 'start', SANS, 1, 1))
    b.append(text(62, 205, 'A fake explorer.exe, two C2 domains and a wallpaper:', 20, '#cbd5e1'))
    b.append(text(62, 232, 'ProcDOT and WinDump trace it to BlackMatter.', 20, '#cbd5e1'))
    b.append(pill(60, 276, 118, 30, 'PROCDOT', '#a78bfa'))
    b.append(pill(190, 276, 118, 30, 'PROCMON', '#22d3ee'))
    b.append(pill(320, 276, 118, 30, 'WINDUMP', '#fbbf24'))
    b.append(pill(450, 276, 140, 30, 'C2 DOMAINS', '#34d399'))
    b.append(pill(60, 320, 170, 30, 'BLACKMATTER', '#f43f5e', '#ffffff'))
    b.append(text(60, 392, 'exploitcartel', 15, '#64748b', 'bold', 'start', MONO))
    return svg(W, H, '\n'.join(b), defs('#0b0a1a', '#1a1238', '#8b5cf6'))


# ---------------------------------------------------------------- attack chain
def attack_chain():
    W, H = 1000, 640
    iso = Iso(36, 400, 215)
    b = []
    b.append('<ellipse cx="500" cy="400" rx="450" ry="210" fill="url(#glow)"/>')
    b.append(text(40, 50, 'WHAT exploreer.exe DID ON THE SALES MACHINE', 22, '#f8fafc', '800', 'start', SANS, 1, 1))
    b.append(text(40, 76, 'one process in a Temp folder: two C2 domains, a ransom wallpaper and a mounted drive', 15, '#94a3b8'))
    b.append(iso.box(0, 0, 0, 8, 6, 0.5, '#6d28d9', 0.92))
    for k in range(1, 8):
        yy = k * 6 / 8
        b.append(iso.line((0.4, yy, 0.5), (7.6, yy, 0.5), '#ffffff', 0.8, None, 0.2))
    real, mal, wall, drive = (0.6, 4.0), (3.4, 2.4), (3.0, 0.4), (6.0, 4.4)
    items = [(real, 1.0, 1.0, '#34d399'), (mal, 1.3, 1.5, '#f43f5e'), (wall, 1.0, 1.0, '#fbbf24'), (drive, 1.0, 1.0, '#22d3ee')]
    for (pos, w, h, c) in sorted(items, key=lambda t: t[0][0] + t[0][1]):
        b.append(iso.box(pos[0], pos[1], 0.5, w, w, h, c, 1.0))
    # Cisco Umbrella wall and C2 cubes
    b.append(iso.box(8.6, 0.6, 0.5, 0.4, 3.2, 2.2, '#38bdf8', 0.45, '#7dd3fc'))
    c2a, c2b = (11.0, -1.6, 3.6), (11.0, 2.2, 1.0)
    for (x, y, z) in (c2a, c2b):
        b.append(iso.arrow((mal[0] + 0.65, mal[1] + 0.65, 2.1), (x, y + 0.6, z + 0.6), 'arr', 1.5))
        b.append(iso.box(x, y, z, 1.2, 1.2, 1.2, '#f43f5e', 0.16, '#f43f5e', '5 4'))
    b.append(iso.arrow((mal[0] + 0.65, mal[1] + 1.3, 1.6), (wall[0] + 0.5, wall[1] + 0.5, 1.7), 'arrg', 1.0))
    b.append(iso.arrow((mal[0] + 1.3, mal[1] + 0.9, 1.4), (drive[0] + 0.2, drive[1] + 0.5, 1.6), 'arrc', 0.9))
    # callouts
    b.append(callout(iso, (real[0] + .5, real[1] + .5, 1.5), (60, 190), 'explorer.exe', 'the real one, PID 6876', '#34d399', 'start'))
    b.append(callout(iso, (mal[0] + .65, mal[1] + .65, 2.0), (60, 330), 'exploreer.exe', 'PIDs 8644 and 7128, in Temp', '#fb7185', 'start'))
    b.append(callout(iso, (wall[0] + .5, wall[1] + .5, 1.5), (330, 135), 'ley9kpi9r.bmp', 'wallpaper, c:\\programdata', '#fbbf24', 'start'))
    b.append(callout(iso, (drive[0] + .5, drive[1] + .5, 0.5), (400, 560), 'drive Z:', 'HKLM\\SYSTEM\\MountedDevices\\DosDevices\\Z:', '#22d3ee', 'middle'))
    ux, uy = iso.p(8.8, 2.2, 2.7)
    b.append(callout(iso, (8.8, 2.2, 2.7), (700, 470), 'Cisco Umbrella', 'answers for the blocked domains', '#7dd3fc', 'middle'))
    for (x, y, z), nm, ip, ypos in ((c2a, 'mojobiden.com', '146.112.61.108', 150), (c2b, 'paymenthacks.com', '206.188.197.206', 330)):
        px, py = iso.p(x + .6, y + .6, z + 1.2)
        b.append(text(960, ypos, nm, 14, '#fda4af', 'bold', 'end', MONO))
        b.append(text(960, ypos + 16, ip, 11, '#e0e7ff', 'normal', 'end', MONO))
    b.append(text(500, 618, 'POST /?gAAyj3aK=... with base64 looking parameters leaves the host, then the wallpaper changes', 13, '#fda4af', 'normal', 'middle', MONO))
    return svg(W, H, '\n'.join(b), defs('#0b0a1a', '#1a1238', '#8b5cf6'))


# ---------------------------------------------------------------- evidence map
def evidence_map():
    W, H = 1000, 600
    iso = Iso(36, 434, 240)
    b = []
    b.append('<ellipse cx="500" cy="380" rx="450" ry="200" fill="url(#glow)"/>')
    b.append(text(40, 50, 'TWO EVIDENCE FILES, TWO TOOLS, ONE VERDICT', 22, '#f8fafc', '800', 'start', SANS, 1, 1))
    b.append(text(40, 76, 'Logfile.CSV answers who and where, traffic.pcap answers what left the host', 15, '#94a3b8'))
    b.append(iso.box(-0.2, 4.8, 0, 6.4, 4.6, 0.4, '#0e7490', 0.92))
    b.append(iso.box(6.4, -0.6, 0, 6.4, 4.6, 0.4, '#b45309', 0.92))
    left = [(0.5, 8.5), (2.2, 6.8), (3.9, 5.1)]
    right = [(7.2, 2.9), (8.9, 1.2), (10.6, -0.5)]
    for (x, y) in left:
        b.append(iso.box(x, y, 0.4, 0.9, 0.9, 0.9, '#22d3ee', 1.0))
    for (x, y) in right:
        b.append(iso.box(x, y, 0.4, 0.9, 0.9, 0.9, '#fbbf24', 1.0))
    nl = [('PIDs, path', '8644 7128'), ('C2, IPs', '2 domains'), ('Registry', 'Wall, Z:')]
    nr = [('User-agent', 'Firefox/89.0'), ('POST', 'base64'), ('Server', 'Umbrella')]
    for (x, y), (n, s) in zip(left, nl):
        px, py = iso.p(x + .45, y + .45, 1.3)
        b.append(text(px, py - 30, n, 13, '#67e8f9', 'bold', 'middle', MONO))
        b.append(text(px, py - 14, s, 11, '#e0e7ff', 'normal', 'middle', MONO))
    for (x, y), (n, s) in zip(right, nr):
        px, py = iso.p(x + .45, y + .45, 1.3)
        b.append(text(px, py - 30, n, 13, '#fde68a', 'bold', 'middle', MONO))
        b.append(text(px, py - 14, s, 11, '#e0e7ff', 'normal', 'middle', MONO))
    lx, ly = iso.p(3.0, 9.4, 0.4)
    b.append(text(lx, ly + 20, 'PROCDOT + PROCMON (Logfile.CSV)', 14, '#67e8f9', 'bold', 'middle', MONO))
    rx, ry = iso.p(9.6, 4.0, 0.4)
    b.append(text(rx, ry + 20, 'WINDUMP (traffic.pcap)', 14, '#fde68a', 'bold', 'middle', MONO))
    # verdict cube
    vx, vy, vz = 3.3, 1.5, 4.6
    b.append(iso.box(vx, vy, vz, 1.3, 1.3, 1.3, '#f43f5e', 1.0))
    cx, cy = iso.p(vx + .65, vy + .65, vz + 1.3)
    b.append(text(cx, cy - 30, 'BLACKMATTER', 20, '#fb7185', '800', 'middle', SANS, 1, 2))
    b.append(text(cx, cy - 10, 'both C2 domains match public reports', 12, '#e0e7ff', 'normal', 'middle', MONO))
    b.append(iso.arrow((2.65, 7.25, 1.3), (vx + .3, vy + 1.3, vz + .3), 'arr', 0.8))
    b.append(iso.arrow((9.35, 1.65, 1.3), (vx + 1.1, vy + .6, vz + .3), 'arr', 0.8))
    b.append(text(500, 582, 'Neither tool is enough alone: ProcDOT cannot show HTTP headers, WinDump cannot show the process', 13, '#c4b5fd', 'normal', 'middle', MONO))
    return svg(W, H, '\n'.join(b), defs('#0b0a1a', '#1a1238', '#8b5cf6'))


if __name__ == '__main__':
    for name, fn in (('banner.svg', banner), ('attack-chain.svg', attack_chain), ('evidence-map.svg', evidence_map)):
        with open(os.path.join(HERE, name), 'w', encoding='utf-8') as f:
            f.write(fn())
        print('wrote', name)
