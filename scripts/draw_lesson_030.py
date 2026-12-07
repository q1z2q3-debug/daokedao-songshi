# -*- coding: utf-8 -*-
"""示例：030 夜书所见 · 叶绍翁 · 深秋客舟（用 scenepaint 引擎复写）。

跑法：python3 demo_030.py /tmp/030.png
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenepaint as sp

img, d = sp.canvas()
sp.vgrad(img, d, [(0.0, (12, 24, 46)), (0.52, (44, 48, 62)), (0.58, (60, 54, 62)), (1.0, (14, 26, 38))])
sp.stars(d, ymax=620, n=60, seed=30, avoid=(960, 300, 150))
sp.moon(d, 960, 300, 92)
sp.clouds(d, 960, [(420, 330), (470, 240), (520, 400)])

horizon = 1010
sp.ridges(d, horizon, [(880, (22, 30, 40), 46), (950, (16, 22, 31), 22)])
sp.water(d, horizon, seed=30)
sp.light_path(d, 960, horizon, n=120, alpha0=70)

# 左岸梧桐（深秋，叶半落）
sp.tree(d, 150, 1240, widths=(26,),
        boughs=[(168, 980, 272, 906, 14), (160, 1050, 74, 986, 12), (150, 1240, 236, 1272, 16)],
        leaf_cols=[(176, 118, 46, 235), (150, 96, 38, 235), (120, 74, 32, 230), (196, 140, 54, 220)],
        seed=30, per_node=16, fallen=22, fallen_box=(90, 410, 1000, 1420))
d.polygon([(0, 1180), (210, 1240), (420, 1300), (520, 1380), (0, sp.H)], fill=(30, 30, 34, 255))
d.polygon([(0, 1240), (300, 1330), (520, 1410), (0, sp.H)], fill=(24, 24, 28, 255))
sp.grass(d, 20, 480, 1260)

sp.boat(d, 560, 1420, person=(578, 1404), pole=True)

# 对岸茅檐与一灯（儿童不出现，只留灯）
sp.hut(d, 1010, 960, lamp=True)
sp.fence(d, 1130, sp.W + 40, 958, 1016, rails=(978, 1000))
sp.lantern(d, 1178, 984)
sp.light_path(d, 1178, horizon, color=(246, 192, 96), n=70, width0=10, grow=1.1, alpha0=64, step=7)

sp.caption(d, "夜书所见", "〔宋〕叶绍翁",
           ["萧萧梧叶送寒声，", "江上秋风动客情。", "知有儿童挑促织，", "夜深篱落一灯明。"],
           note="深秋 · 江上客舟")

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/030.png"
sp.save(img, out)
print("ok", out, img.size)
