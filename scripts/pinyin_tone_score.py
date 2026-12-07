# -*- coding: utf-8 -*-
"""
润泽说 道可道之宋诗 · 蒙学读本
「拼音声调线谱」生成器：五线＝五度高低的标尺（不是乐谱），
每条红线是一个字的声调走向；线长＝音长（平声长、仄声短）。
下面接拼音与田字格，三层同列。

用法：
    from pinyin_tone_score import build
    build("春晓","〇〇一",[[("春","chūn",1),...]], "图/xx.svg")
"""
import os

W = 1000
ROW_H = 340
TOP = 150
GX0, GX1 = 86, 961
SLOT = (GX1 - GX0) / 5.0
LV_H = 20          # 相邻两度之间距

CN = '"Noto Serif CJK SC","Songti SC",serif'
PYF = '"Noto Serif","DejaVu Serif",serif'
INK = "#1f2328"
RED = "#9b2d20"
GREY = "#a89e8c"

# 五度标记法调值：x 为横向比例，y 为五度值（1 低 ~ 5 高）
TONE = {
    1: [(0.0, 5), (1.0, 5)],
    2: [(0.0, 3), (1.0, 5)],
    3: [(0.0, 2), (0.42, 1), (1.0, 4)],
    4: [(0.0, 5), (1.0, 1)],
    0: [(0.0, 3), (1.0, 3)],
}
PING = (1, 2)      # 平声：长
LEN_PING, LEN_ZE = 96, 72


def _t(x, y, s, size, fill=INK, anchor="middle", ls=2, font=CN):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-family=\'{font}\' letter-spacing="{ls}">{s}</text>')


_MARK = {
    "a": "āáǎà", "o": "ōóǒò", "e": "ēéěè",
    "i": "īíǐì", "u": "ūúǔù", "v": "ǖǘǚǜ",
}


def marked(py, tone):
    """给无调拼音补上声调符号（lv4 → lǜ）。轻声不加符号。"""
    if not tone:
        return py.replace("v", "ü")
    s = py.replace("v", "ü").replace("u:", "ü")
    if tone < 1 or tone > 4:
        return s
    idx = -1
    if "a" in s:
        idx = s.index("a")
    elif "e" in s:
        idx = s.index("e")
    elif "ou" in s:
        idx = s.index("o")
    else:
        for i in range(len(s) - 1, -1, -1):
            if s[i] in "aeiouü":
                idx = i
                break
    if idx < 0:
        return s
    ch = s[idx]
    rep = _MARK["v" if ch == "ü" else ch][tone - 1]
    return s[:idx] + rep + s[idx + 1:]


def build(title, lesson, phrases, out, bg="#f7f4ec", embed=False, hint="红 线 是 声 调 的 走 向 ： 高 处 起 声 ， 低 处 落 声 ； 线 长 音 长 ， 平 声 长 、 仄 声 短"):
    n = len(phrases)
    top = 64 if embed else TOP
    H = top + ROW_H * n + 400
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         f'role="img" aria-label="{title} 拼音声调线谱 田字格">',
         ]
    if bg:
        o.append(f'<rect width="{W}" height="{H}" fill="{bg}"/>')

    if not embed:
        o.append(_t(W / 2, 68, "　".join(title), 42, ls=16))
        o.append(_t(W / 2, 102, "拼 音 声 调 线 谱 · 田 字 格", 18, "#5b5f66", ls=3))
        o.append(_t(W / 2, 128, hint, 15, "#5b5f66", ls=0))
        o.append(f'<line x1="70" y1="142" x2="{W-70}" y2="142" stroke="#b9b0a0" stroke-width="1"/>')
    else:
        o.append(_t(W / 2, 30, hint, 15, "#5b5f66", ls=0))
        o.append(f'<line x1="70" y1="44" x2="{W-70}" y2="44" stroke="#b9b0a0" stroke-width="1"/>')

    for r, row in enumerate(phrases):
        base = top + r * ROW_H
        gt = base + 26           # 五度 5（最高）
        gb = gt + 4 * LV_H       # 五度 1（最低）
        for i in range(5):
            y = gt + i * LV_H
            o.append(f'<line x1="{GX0}" y1="{y}" x2="{GX1}" y2="{y}" stroke="{GREY}" stroke-width="1"/>')
            o.append(_t(GX0 - 14, y + 6, str(5 - i), 14, "#8b8377", "middle", 0, PYF))
        # 左右竖线
        o.append(f'<line x1="{GX0}" y1="{gt}" x2="{GX0}" y2="{gb}" stroke="{GREY}" stroke-width="1.2"/>')
        o.append(f'<line x1="{GX1}" y1="{gt}" x2="{GX1}" y2="{gb}" stroke="{GREY}" stroke-width="1.2"/>')

        span = len(row)
        slot = (GX1 - GX0) / float(max(span, 5))
        off = (GX1 - GX0 - slot * span) / 2.0
        box = min(128.0, slot * 0.92)
        for i, (ch, py, tone) in enumerate(row):
            cx = GX0 + off + slot * i + slot / 2
            ln = LEN_PING if tone in PING else LEN_ZE
            x0 = cx - ln / 2
            pts = [(x0 + t * ln, gb - (v - 1) * LV_H) for t, v in TONE[tone]]
            d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f} " + " ".join(f"L {x:.1f} {y:.1f}" for x, y in pts[1:])
            o.append(f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="3.4" '
                     f'stroke-linecap="round" stroke-linejoin="round"/>')
            for x, y in (pts[0], pts[-1]):
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{RED}"/>')
            # 拼音
            o.append(f'<text x="{cx}" y="{base+148}" font-size="21" fill="#4a4f57" '
                     f'text-anchor="middle" font-family=\'{PYF}\'>{marked(py, tone)}</text>')
            # 田字格
            bx, by = cx - box / 2, base + 166
            o.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{box:.1f}" height="{box:.1f}" fill="none" stroke="#c4baa6" stroke-width="1.2"/>')
            o.append(f'<line x1="{cx}" y1="{by+3:.1f}" x2="{cx}" y2="{by+box-3:.1f}" stroke="#cfc6b4" stroke-width="1" stroke-dasharray="6 5"/>')
            o.append(f'<line x1="{bx+3:.1f}" y1="{by+box/2:.1f}" x2="{bx+box-3:.1f}" y2="{by+box/2:.1f}" stroke="#cfc6b4" stroke-width="1" stroke-dasharray="6 5"/>')
            o.append(_t(cx, by + box * 0.76, ch, min(76.0, box * 0.6), ls=0))

    # 图例：2×2
    ly = top + ROW_H * n + 26
    o.append(f'<line x1="70" y1="{ly}" x2="{W-70}" y2="{ly}" stroke="#c9c0ae" stroke-width="1"/>')
    o.append(_t(86, ly + 34, "四 声 的 走 向", 22, "#5b5f66", "start", 1))
    items = [(1, "一声 ˉ 高平", "春 风 花 知 声", 86, ly + 82),
             (2, "二声 ˊ 上扬", "眠 闻 来 啼 觉", 506, ly + 82),
             (3, "三声 ˇ 先降后升", "晓 鸟 雨 少", 86, ly + 162),
             (4, "四声 ˋ 直落", "不 处 夜 落", 506, ly + 162)]
    for tn, lab, eg, bx, ct in items:
        cb = ct + 4 * 11
        pts = [(bx + t * 60, cb - (v - 1) * 11) for t, v in TONE[tn]]
        d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f} " + " ".join(f"L {x:.1f} {y:.1f}" for x, y in pts[1:])
        o.append(f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
        o.append(_t(bx + 84, ct + 20, lab, 21, INK, "start", 0))
        o.append(_t(bx + 84, ct + 46, eg, 18, "#8b8377", "start", 1))

    o.append(_t(86, ly + 236, "平 声 （一 声 、 二 声） 线 长 ， 可 以 拖 ； 仄 声 （三 声 、 四 声） 线 短 ， 收 得 住 。",
                19, "#5b5f66", "start", 0))
    o.append(_t(86, ly + 268, "吟 时 一 字 一 顿 ， 句 末 换 气 ； 先 照 红 线 念 三 遍 ， 再 合 书 念 。",
                19, "#5b5f66", "start", 0))

    o.append(f'<line x1="70" y1="{H-58}" x2="{W-70}" y2="{H-58}" stroke="#b9b0a0" stroke-width="1"/>')
    o.append(_t(70, H - 28, f"润 泽 说 · 道 可 道 之 宋 诗 · 第 {lesson} 课 · {title}", 15, "#5b5f66", "start", 1))
    o.append(_t(W - 70, H - 28, "拼 音 声 调 线 谱 · 五 度 标 记 法", 15, "#5b5f66", "end", 1))
    o.append('</svg>')

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(o))
    return out


if __name__ == "__main__":
    ph = [
        [("春", "chūn", 1), ("眠", "mián", 2), ("不", "bù", 4), ("觉", "jué", 2), ("晓", "xiǎo", 3)],
        [("处", "chù", 4), ("处", "chù", 4), ("闻", "wén", 2), ("啼", "tí", 2), ("鸟", "niǎo", 3)],
        [("夜", "yè", 4), ("来", "lái", 2), ("风", "fēng", 1), ("雨", "yǔ", 3), ("声", "shēng", 1)],
        [("花", "huā", 1), ("落", "luò", 4), ("知", "zhī", 1), ("多", "duō", 1), ("少", "shǎo", 3)],
    ]
    print(build("春晓", "〇〇一", ph, "图/春晓-声调线谱.svg"))