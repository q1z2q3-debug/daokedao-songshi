#!/usr/bin/env python3
"""重跑页面并逐课回填音频。

build_songshi.py 重生成页面时会清掉内嵌音频，因此凡是改页面（样式/拼音/插图）
之后都必须跑一遍本脚本，把已有 mp3 的课全部重新 embed + verify，否则线上会出现
「页面在、播放条消失」的回归。

用法：
    python3 scripts/embed_all.py            # 先 build 再全量 embed
    python3 scripts/embed_all.py --no-build # 只 embed（页面刚 build 过时用）
"""
import importlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import song_audio as s  # noqa: E402

DATA_MODULES = ["data_001_012", "data_013_024", "data_025_044", "data_045_064"]


def all_lessons():
    out = []
    for m in DATA_MODULES:
        out += importlib.import_module(m).LESSONS
    return out


def main():
    if "--no-build" not in sys.argv:
        subprocess.run(
            [sys.executable, os.path.join(ROOT, "scripts", "build_songshi.py")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    os.chdir(ROOT)
    done, missing = [], []
    for lesson in all_lessons():
        code = "%03d" % lesson["no"]
        title = lesson["title"]
        mp3 = os.path.join(ROOT, "音频", f"第{code}课-{title}-朗诵.mp3")
        if os.path.exists(mp3):
            s.embed(code, title)
            done.append(code)
        else:
            missing.append(code)
    print(f"内嵌 {len(done)} 课：{done[0]}–{done[-1]}")
    if missing:
        print("尚无音轨：" + " ".join(missing))


if __name__ == "__main__":
    main()
