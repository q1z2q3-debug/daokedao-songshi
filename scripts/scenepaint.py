# -*- coding: utf-8 -*-
"""scenepaint —— 分层代码作画引擎（Pillow）。

用途：1328×1776 竖幅蒙学配图，从远到近逐层落笔；不依赖网络与生图模型，
跑完即得真 PNG（可用 file / PIL 校验）。

分层顺序（勿乱）：
  天色 → 天象（月/星/云）→ 远山 → 水面 → 岸线 → 岸上物（树/屋/篱/草）
  → 舟车与人 → 灯火与倒影 → 题款

约定：一律用 (rgb, alpha) 填充，alpha=255 为不透明；
      d.line 的 fill 接受 4 元组；img.putpixel 只接受不透明色，
      故纵向渐变用「每行画一次 hline」的写法（见 vgrad）。
"""
from PIL import Image, ImageDraw, ImageFont
import math, random

W, H = 1328, 1776

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/wenquanyi/wqy-microhei/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
]


def font(size):
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def canvas(bg=(10, 14, 22)):
    img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img, "RGBA")


def hline(d, y, x1, x2, col):
    d.line([(x1, y), (x2, y)], fill=col)


def vgrad(img, d, stops):
    """纵向渐变。stops=[(t, (r,g,b)), ...]，t 自 0 到 1。"""
    stops = sorted(stops, key=lambda s: s[0])
    for y in range(H):
        t = y / (H - 1)
        lo = stops[0]
        hi = stops[-1]
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                lo, hi = stops[i], stops[i + 1]
                break
        span = (hi[0] - lo[0]) or 1
        k = (t - lo[0]) / span
        c = tuple(int(lo[1][j] + (hi[1][j] - lo[1][j]) * k) for j in range(3))
        hline(d, y, 0, W, c + (255,))


def moon(d, cx, cy, r, halo=6, warm=(244, 238, 210)):
    for i in range(halo, 0, -1):
        rr = r + i * 16
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=warm + (10,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=warm + (235,))
    d.ellipse([cx - r + 26, cy - r + 8, cx + r - 18, cy + r - 30], fill=(226, 219, 188, 90))


def stars(d, ymax=620, n=60, seed=1, avoid=None):
    random.seed(seed)
    for _ in range(n):
        sx, sy = random.randint(0, W), random.randint(0, ymax)
        if avoid:
            ax, ay, ar = avoid
            if abs(sx - ax) < ar and abs(sy - ay) < ar:
                continue
        s = random.choice([1, 1, 2])
        d.ellipse([sx, sy, sx + s, sy + s], fill=(244, 240, 220, random.randint(60, 170)))


def clouds(d, cx, rows):
    """横云：rows=[(y, halfspan), ...]"""
    for cy, span in rows:
        d.ellipse([cx - span, cy - 26, cx + span, cy + 26], fill=(180, 180, 190, 22))


def ridges(d, horizon, bands):
    """远山。bands=[(peak_y_base, (r,g,b), 起伏幅度), ...] 由远及近。"""
    for base, col, amp in bands:
        pts = [(0, horizon)]
        x = 0
        step = 160
        while x <= W:
            pts.append((x, base + random.randint(-amp, amp)))
            x += step
        pts.append((W, horizon))
        d.polygon(pts, fill=col + (255,))


def water(d, horizon, deep=(14, 26, 38), band=(120, 150, 175, 12), ripple=(150, 175, 195, 40),
          seed=2):
    d.rectangle([0, horizon, W, H], fill=deep + (255,))
    for y in range(horizon, H, 7):
        hline(d, y, 0, W, band)
    random.seed(seed)
    for y in range(horizon + 40, H, 23):
        for x in range(0, W, 47):
            if random.random() < 0.55:
                hline(d, y, x, x + random.randint(14, 34), ripple)


def light_path(d, cx, horizon, color=(238, 232, 205), n=120, width0=18, grow=1.4, alpha0=70, step=6):
    """月光/灯光在水面拉出的竖条光路。"""
    for i in range(n):
        y = horizon + i * step
        if y > H:
            break
        half = width0 + i * grow
        a = max(0, int(alpha0 * (1 - i / (n + 10))))
        hline(d, y, cx - half, cx + half, color + (a,))


def glow(d, cx, cy, r0, layers=7, color=(255, 198, 100), a0=9, a_step=3, grow=20):
    for i in range(layers, 0, -1):
        rr = r0 + i * grow
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (a0 + i * a_step,))


def leaf(d, cx, cy, s, col, pts=10):
    poly = []
    for k in range(pts):
        a = -math.pi / 2 + k * math.pi / (pts / 2)
        rr = s if k % 2 == 0 else s * 0.45
        poly.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(poly, fill=col)


def tree(d, bx, by, trunk=(48, 38, 32), widths=(26,), boughs=(), leaf_cols=(), seed=3,
         per_node=16, spread=52, size=(9, 17), fallen=0, fallen_box=None):
    """树：主干 (bx,by) 生根，boughs=[(x1,y1,x2,y2,width), ...] 枝条。"""
    random.seed(seed)
    for w, (x2, y2) in zip(widths, [(bx + 18, by - 340)]):
        d.line([(bx, by), (x2, y2)], fill=trunk + (255,), width=w)
    for x1, y1, x2, y2, w in boughs:
        d.line([(x1, y1), (x2, y2)], fill=trunk + (255,), width=w)
    nodes = [(x2, y2) for _, _, x2, y2, _ in boughs] or [(bx, by - 340)]
    for (nx, ny) in nodes:
        for _ in range(per_node):
            lx = nx + random.randint(-spread, spread)
            ly = ny + random.randint(-spread + 8, spread - 8)
            leaf(d, lx, ly, random.randint(*size), random.choice(leaf_cols))
    if fallen and fallen_box:
        x1, x2, y1, y2 = fallen_box
        for _ in range(fallen):
            leaf(d, random.randint(x1, x2), random.randint(y1, y2),
                 random.randint(7, 12), random.choice(leaf_cols))


def boat(d, bx, by, hull=(58, 40, 30), lip=(84, 58, 38), canopy=(40, 44, 40),
         person=None, pole=False, shadow=True):
    d.polygon([(bx - 150, by), (bx + 170, by), (bx + 120, by + 44), (bx - 110, by + 44)], fill=hull + (255,))
    d.polygon([(bx - 150, by), (bx + 170, by), (bx + 150, by + 10), (bx - 140, by + 10)], fill=lip + (255,))
    d.polygon([(bx - 40, by), (bx - 6, by - 84), (bx + 86, by - 84), (bx + 112, by)], fill=canopy + (255,))
    for i in range(5):
        x0 = bx - 30 + i * 32
        d.line([(x0, by), (x0 + 24, by - 84)], fill=(22, 26, 24, 255), width=3)
    d.polygon([(bx - 6, by - 84), (bx + 86, by - 84), (bx + 86, by - 78), (bx - 6, by - 78)],
              fill=(70, 66, 50, 255))
    if person:
        px, py = person
        d.ellipse([px - 13, py - 46, px + 11, py - 20], fill=(200, 168, 130, 255))
        d.polygon([(px - 26, py), (px - 20, py - 44), (px + 14, py - 44), (px + 24, py)], fill=(38, 46, 62, 255))
        d.polygon([(px - 26, py), (px - 28, py + 12), (px + 26, py + 12), (px + 24, py)], fill=(28, 34, 48, 255))
    if pole:
        d.line([(bx + 120, by - 70), (bx + 40, by + 140)], fill=(120, 92, 58, 255), width=5)
    if shadow:
        d.polygon([(bx - 150, by + 58), (bx + 170, by + 58), (bx + 130, by + 150), (bx - 120, by + 150)],
                  fill=(6, 12, 20, 140))


def hut(d, fx, fy, roof=(96, 74, 44), wall=(26, 22, 22), lamp=None):
    d.polygon([(fx - 96, fy + 56), (fx - 60, fy - 16), (fx + 96, fy - 16), (fx + 132, fy + 56)],
              fill=(46, 38, 32, 255))
    d.polygon([(fx - 108, fy + 58), (fx - 60, fy - 20), (fx + 96, fy - 20), (fx + 146, fy + 58)], fill=roof + (255,))
    for i in range(9):
        x0 = fx - 104 + i * 28
        d.line([(x0, fy + 58), (x0 + 22, fy - 20)], fill=(72, 56, 34, 255), width=2)
    d.polygon([(fx - 42, fy + 58), (fx - 42, fy + 16), (fx + 34, fy + 16), (fx + 34, fy + 58)], fill=wall + (255,))
    if lamp:
        d.rectangle([fx - 34, fy + 22, fx + 22, fy + 54], fill=(236, 168, 66, 255))
        d.rectangle([fx - 28, fy + 26, fx + 16, fy + 50], fill=(255, 214, 120, 255))
        glow(d, fx - 6, fy + 38, 34, layers=7, a0=9, a_step=2, grow=20)


def fence(d, x1, x2, ytop, ybot, col=(108, 84, 50), gap=26, rails=(978, 1000)):
    for x in range(x1, x2 + 1, gap):
        d.line([(x, ybot), (x - 4, ytop)], fill=col + (255,), width=5)
    for ry in rails:
        d.line([(x1, ry), (x2, ry)], fill=(96, 74, 46, 255), width=4)


def grass(d, x1, x2, ybase, slope=0.22, col=(96, 80, 46, 200), step=17):
    for x in range(x1, x2, step):
        gy = int(ybase + x * slope)
        d.line([(x, gy), (x - 6, gy - 26), (x + 2, gy - 44)], fill=col)
        d.line([(x, gy), (x + 8, gy - 20)], fill=(80, 68, 40, 200))


def lantern(d, lx, ly, warm=(255, 206, 110)):
    d.rectangle([lx - 9, ly - 16, lx + 9, ly + 10], fill=(60, 44, 28, 255))
    d.ellipse([lx - 6, ly - 12, lx + 6, ly + 4], fill=warm + (255,))
    glow(d, lx, ly - 6, 22, layers=6, color=(255, 198, 100), a0=8, a_step=3, grow=17)


def caption(d, title, author, lines, note=None,
            title_xy=(92, 152), ink=(236, 228, 206), sub=(206, 196, 172),
            rule=(206, 170, 96)):
    """题款：诗题散排、作者、金线、四句诗、右下小注。"""
    f1, f2, f3 = font(52), font(34), font(30)
    d.text(title_xy, " ".join(title), font=f1, fill=ink + (240,))
    d.text((title_xy[0] + 4, title_xy[1] + 70), author, font=f3, fill=sub + (225,))
    ly = title_xy[1] + 124
    d.line([(title_xy[0] + 4, ly), (title_xy[0] + 158, ly)], fill=rule + (200,), width=3)
    for i, line in enumerate(lines):
        d.text((title_xy[0] + 4, ly + 24 + i * 48), line, font=f2, fill=ink + (225,))
    if note:
        d.text((1100, 1640), note, font=f3, fill=(190, 182, 164, 190))


def save(img, path):
    img.save(path)
    return path
