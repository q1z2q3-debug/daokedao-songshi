# -*- coding: utf-8 -*-
"""宋诗卷音轨装配：报题一遍 + 全诗朗诵 → 底乐 → mp3。一条轨，一课一件。

TTS 替字（页面照原诗，只改喂给 TTS 的文本；详见 daokedao-poem-audio 技能）：
    蛱 jiá → 颊     （005「惟有蜻蜓蛱蝶飞」原读 jià）
    亡 wú  → 无     （008「最喜小儿亡赖」原读 wáng）
验收：python3 scripts/qa_audio.py --all --asr-text /tmp/asr/asr_text.json

输入（音频/ 目录，每课五条，全部来自 TTS）：
    第NNN课-报题.wav         「诗名，宋，作者」
    第NNN课-跟读-a.wav / -b.wav   两句一段朗读（整首一次合成易被审核拦）
    第NNN课-吟唱-a.wav / -b.wav   两句一段琴歌（同上）

用法：python3 scripts/song_audio.py 001 002 ...
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pydub import AudioSegment, silence  # noqa: E402
import poem_audio as pa  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "音频")
DOCS = os.path.join(ROOT, "docs")
TARGET_F0 = 115.0


def gap(sec):
    return AudioSegment.silent(duration=int(sec * 1000))


def level(s, target=-20.0):
    return s.apply_gain(target - s.dBFS) if len(s) else s


def split2(path, n=2):
    """一段 n 小句 → n 个 AudioSegment。"""
    a = AudioSegment.from_wav(path)
    chunks = silence.split_on_silence(a, min_silence_len=240, silence_thresh=-40, keep_silence=80)
    chunks = [c for c in chunks if len(c) > 300]
    if len(chunks) == n:
        return chunks
    while len(chunks) > n:
        gaps = [len(chunks[i + 1]) for i in range(len(chunks) - 1)]
        i = gaps.index(min(gaps))
        chunks[i:i + 2] = [chunks[i] + chunks[i + 1]]
    while len(chunks) < n and chunks:
        i = max(range(len(chunks)), key=lambda k: len(chunks[k]))
        h = len(chunks[i]) // 2
        chunks[i:i + 1] = [chunks[i][:h], chunks[i][h:]]
    if len(chunks) == n:
        return chunks
    if len(chunks) > 2:
        mid = len(a) // 2
        acc, cut = 0, mid
        for c in chunks:
            acc += len(c)
            if abs(acc - mid) < abs(cut - mid):
                cut = acc
        return [a[:cut], a[cut:]]
    return [a[:len(a) // 2], a[len(a) // 2:]]


def split_clauses4(path, n=4):
    """整首一次合成 → n 个句子；块数不够时按最长块二分补齐。"""
    a = AudioSegment.from_wav(path)
    chunks = silence.split_on_silence(a, min_silence_len=280, silence_thresh=-40, keep_silence=80)
    chunks = [c for c in chunks if len(c) > 300]
    while len(chunks) > n:
        gaps = [len(chunks[i + 1]) for i in range(len(chunks) - 1)]
        i = gaps.index(min(gaps))
        chunks[i:i + 2] = [chunks[i] + chunks[i + 1]]
    while len(chunks) < n:
        i = max(range(len(chunks)), key=lambda k: len(chunks[k]))
        h = len(chunks[i]) // 2
        chunks[i:i + 1] = [chunks[i][:h], chunks[i][h:]]
    return chunks


def fit_len(wav, target, max_slow=1.55):
    """把一段拉到目标时长（保音高）。最慢只放 1.55 倍，再慢就听出拖影。"""
    d = pa.dur(wav)
    target = min(target, d * max_slow)
    if d >= target * 0.97:
        return wav
    f = d / target
    out = wav.replace(".wav", "-fit.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af",
                    f"rubberband=tempo={f:.3f}:formant=preserved:pitchq=quality", out],
                   check=True)
    return out


def pitch_to(src, dst, f0):
    r = TARGET_F0 / f0
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
                    f"rubberband=pitch={r:.4f}:formant=preserved", dst], check=True)
    return r


def to_mp3(wav, mp3):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "44100",
                    "-ac", "1", "-b:a", "64k", mp3], check=True)


DATA_FILES = ["data_001_012", "data_013_024", "data_025_044", "data_045_064"]


def lesson_clauses(code):
    """从 data_*.py 取本课分句，用来定每句的目标时长（0.52 秒/字）。"""
    import importlib
    no = int(code)
    for name in DATA_FILES:
        try:
            m = importlib.import_module(name)
        except ModuleNotFoundError:
            continue
        for l in m.LESSONS:
            if l["no"] == no:
                out = []
                for line in l["lines"]:
                    out += [c for c in re.findall(r"[^，。？！；]+[，。？！；]?", line) if c.strip()]
                return out
    raise KeyError(code)


def build(code, title, bgm):
    intro = os.path.join(AUD, f"第{code}课-报题.wav")
    ra, rb = (os.path.join(AUD, f"第{code}课-跟读-{x}.wav") for x in "ab")
    if not (os.path.exists(ra) and os.path.exists(rb)) and os.path.exists(
            os.path.join(AUD, f"第{code}课-跟读-原.wav")):
        ra, rb = (os.path.join(AUD, f"第{code}课-跟读-原.wav"), None)
    need = [intro, ra] if rb is None else [intro, ra, rb]
    for f in need:
        assert os.path.exists(f), f"缺 {f}"

    # ---------- 朗诵：一句一句，句间 0.8 秒，只念一遍 ----------
    want = [max(len(c.strip("，。？！；")) * 0.52, 2.8) for c in lesson_clauses(code)]
    if rb is None:
        chunks = split_clauses4(ra)
    else:
        ncl = len(lesson_clauses(code))
        chunks = []
        for p in (ra, rb):
            chunks += split2(p, max(1, ncl // 2))
    sents = []
    for k, s in enumerate(chunks):
        w_ = os.path.join(AUD, f"_r{code}{k}.wav")
        level(s).export(w_, format="wav")
        tgt = want[k] if k < len(want) else 5.5
        s2 = AudioSegment.from_wav(fit_len(w_, tgt))
        sents.append(level(s2) + gap(0.1))
        os.remove(w_)

    i = level(AudioSegment.from_wav(intro))
    whole = gap(0.3) + i + gap(1.0)
    for k, seg in enumerate(sents):
        whole += seg + (gap(0.8) if k < len(sents) - 1 else gap(2.8))

    v = os.path.join(AUD, f"_v{code}.wav")
    whole.export(v, format="wav")
    m = os.path.join(AUD, f"_m{code}.wav")
    pa.mix(v, os.path.join(AUD, f"底乐-{bgm}.wav"), m)
    w = os.path.join(AUD, f"_n{code}.wav")
    pa.norm(m, w)
    mp3 = os.path.join(AUD, f"第{code}课-{title}-朗诵.mp3")
    to_mp3(w, mp3)
    for f in (v, m, w):
        if os.path.exists(f):
            os.remove(f)
    print(f"{code} {title}  朗诵 {pa.dur(mp3):.1f}s  {os.path.getsize(mp3)//1024} KB  {bgm}")
    return mp3


def embed(code, title):
    page = os.path.join(DOCS, f"lesson{code}.html")
    pa.embed(page, os.path.join(AUD, f"第{code}课-{title}-朗诵.mp3"))
    pa.verify(page)


if __name__ == "__main__":
    print("python3 -c \"import sys;sys.path.insert(0,'scripts');import song_audio as s;s.build('001','题名','竹笛远山')\"")
