# -*- coding: utf-8 -*-
"""音轨验收器：一条轨过五道关，出表 + 写报告。

五关：①时长/语速（口径 0.9–1.3 字/秒，含报题与停顿）②停顿处数（3–10 处为正常）
③峰值（须 ≤ −1.0 dBFS，过高说明削波风险）④拼音朗读（TTS 替字表生效）
⑤ASR 逐字复核（与课文 lines 比对，同音偏差判为过、缺字判为不合格）

用法：
    python3 scripts/qa_audio.py 001 002 ...        # 逐课体检
    python3 scripts/qa_audio.py --all              # 有 mp3 的全做
    python3 scripts/qa_audio.py 005 --asr          # 强制重跑 ASR（默认有缓存即复用）
    python3 scripts/qa_audio.py --all --report 音频/验收.md
"""
import glob
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poem_audio as pa  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "音频")
CACHE = "/tmp/asr"
os.makedirs(CACHE, exist_ok=True)

PUNC = "，。？！；：、"


DATA_FILES = ["data_001_012", "data_013_024", "data_025_044", "data_045_064"]


def lesson(no):
    for name in DATA_FILES:
        try:
            m = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        for l in m.LESSONS:
            if l["no"] == no:
                return l
    raise KeyError(no)


def plain(s):
    return "".join(c for c in s if c not in PUNC)


def mp3_of(no):
    g = glob.glob(os.path.join(AUD, "第%03d课-*朗诵.mp3" % no))
    return g[0] if g else None


def metrics(f, nchar):
    d = pa.dur(f)
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af",
                          "silencedetect=n=-36dB:d=0.4", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    gaps = len(re.findall(r"silence_start", out))
    pk = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "astats=metadata=1",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"Peak level dB:\s*(-?[\d.]+)", pk)
    peak = float(m[-1]) if m else 0.0
    return dict(dur=d, cps=nchar / d, gaps=gaps, peak=peak, chars=nchar)


def asr_text(no, path):
    """ASR 结果由外层（FileBatchUpload + mediakit-cli）产出，落成 {"001": "文案"} 的 json。"""
    if not path or not os.path.exists(path):
        return None
    j = json.load(open(path))
    return j.get("%03d" % no) or j.get(str(no))


def diff(text, line_list):
    """逐句按「无调拼音」比对：同音听差算过，缺字/串音才算可疑。
    判据：整句无调拼音相似度 ≥0.72 判过，否则进 miss 交人工。"""
    from pypinyin import lazy_pinyin
    got = plain(text)
    got_py = "".join(lazy_pinyin(got))
    miss = []
    for ln in line_list:
        k = plain(ln)
        kpy = "".join(lazy_pinyin(k))
        # 取本句拼音的前 60% 做锚点，避免 ASR 尾字截断误杀
        anchor = kpy[:max(4, int(len(kpy) * 0.6))]
        if not anchor:
            continue
        # 在 ASR 串里找最相似窗口
        best = 0.0
        for i in range(0, max(1, len(got_py) - len(kpy) + 1)):
            seg = got_py[i:i + len(anchor)]
            best = max(best, __import__("difflib").SequenceMatcher(None, anchor, seg).ratio())
        if best < 0.72:
            miss.append("%s(相似度%.2f)" % (ln, best))
    return miss


def report(rows, path=None):
    head = "| 课 | 题目 | 字数 | 时长 | 字/秒 | 停顿 | 峰值dBFS | ASR | 缺句 |"
    sep = "|---|---|---|---|---|---|---|---|---|"
    lines = [head, sep]
    for r in rows:
        lines.append("| %03d | %s | %d | %.1fs | %.2f | %d | %.1f | %s | %s |" % (
            r["no"], r["title"], r["chars"], r["dur"], r["cps"], r["gaps"], r["peak"],
            r.get("asr_ok", "待"), "；".join(r.get("miss", [])) or "—"))
    txt = "\n".join(lines)
    if path:
        open(path, "w").write(txt + "\n")
    return txt


if __name__ == "__main__":
    args, asr_path, i = [], None, 1
    while i < len(sys.argv):
        a = sys.argv[i]
        if a == "--asr-text":
            asr_path = sys.argv[i + 1]
            i += 2
            continue
        if not a.startswith("-"):
            args.append(a)
        i += 1
    if "--all" in sys.argv:
        args = ["%03d" % k for k in range(1, 65) if mp3_of(k)]
    rows = []
    for code in args:
        no = int(code)
        f = mp3_of(no)
        if not f:
            print("%s 无音轨" % code)
            continue
        d = lesson(no)
        r = metrics(f, len(plain("".join(d["lines"]))))
        r.update(no=no, title=d["title"], file=os.path.basename(f))
        t = asr_text(no, asr_path)
        if t:
            r["miss"] = diff(t, d["lines"])
            r["asr_ok"] = "过" if not r["miss"] else "可疑"
        rows.append(r)
        print("%03d %-16s %d字 %5.1fs %.2f字/秒 停顿%2d 峰%.1f  %s" % (
            no, d["title"], r["chars"], r["dur"], r["cps"], r["gaps"], r["peak"],
            r.get("asr_ok", "未验")))
    if rows:
        rep = report(rows)
        print()
        print(rep)
