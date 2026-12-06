# -*- coding: utf-8 -*-
"""宋诗卷音轨装配：报题 + 逐句跟读 + 连读 → 底乐 → mp3；吟唱降调后配乐。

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


def split2(path):
    """一段两小句 → 两个 AudioSegment。"""
    a = AudioSegment.from_wav(path)
    chunks = silence.split_on_silence(a, min_silence_len=240, silence_thresh=-40, keep_silence=80)
    chunks = [c for c in chunks if len(c) > 300]
    if len(chunks) == 2:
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


def lesson_clauses(code):
    """从 data_*.py 取本课分句，用来定每句的目标时长（0.85 秒/字）。"""
    import importlib
    no = int(code)
    lo = ((no - 1) // 12) * 12 + 1
    m = importlib.import_module("data_%03d_%03d" % (lo, lo + 11))
    for l in m.LESSONS:
        if l["no"] == no:
            out = []
            for line in l["lines"]:
                out += [c for c in re.findall(r"[^，。？！；]+[，。？！；]?", line) if c.strip()]
            return out
    raise KeyError(code)


def build(code, title, bgm_read, bgm_chant):
    intro = os.path.join(AUD, f"第{code}课-报题.wav")
    ra, rb = (os.path.join(AUD, f"第{code}课-跟读-{x}.wav") for x in "ab")
    cat = os.path.join(AUD, f"第{code}课-吟唱-原.wav")
    if not (os.path.exists(ra) and os.path.exists(rb)) and os.path.exists(
            os.path.join(AUD, f"第{code}课-跟读-原.wav")):
        ra, rb = (os.path.join(AUD, f"第{code}课-跟读-原.wav"), None)
    ca, cb = (os.path.join(AUD, f"第{code}课-吟唱-{x}.wav") for x in "ab")
    need = [intro, ra, ca, cb] if rb is None else [intro, ra, rb, ca, cb]
    for f in need:
        assert os.path.exists(f), f"缺 {f}"

    # ---------- 跟读：每句按字数定目标时长（0.85 秒/字），偏快就拉慢 ----------
    want = [max(len(c.strip("，。？！；")) * 0.55, 3.0) for c in lesson_clauses(code)]
    sents = []
    if rb is None:
        chunks = split_clauses4(ra)
    else:
        chunks = []
        for p in (ra, rb):
            chunks += split2(p)
    for k, s in enumerate(chunks):
        w_ = os.path.join(AUD, f"_r{code}{k}.wav")
        (level(s)).export(w_, format="wav")
        tgt = want[k] if k < len(want) else 6.0
        s2 = AudioSegment.from_wav(fit_len(w_, tgt))
        sents.append(level(s2) + gap(0.12))
        os.remove(w_)
    i = level(AudioSegment.from_wav(intro))
    head = gap(0.2) + i + gap(0.9) + i + gap(1.2)
    body, cont = None, None
    for s in sents:
        body = s if body is None else body + gap(2.2) + s
        cont = s if cont is None else cont + gap(0.5) + s
    whole = head + body + gap(1.2) + cont + gap(2.6)
    v = os.path.join(AUD, f"_v{code}.wav")
    whole.export(v, format="wav")
    m = os.path.join(AUD, f"_m{code}.wav")
    pa.mix(v, os.path.join(AUD, f"底乐-{bgm_read}.wav"), m)
    w = os.path.join(AUD, f"_n{code}.wav")
    pa.norm(m, w)
    read_mp3 = os.path.join(AUD, f"第{code}课-{title}-跟读.mp3")
    to_mp3(w, read_mp3)

    # ---------- 吟唱：两段各自降到同一基频再拼 ----------
    segs = []
    for k, p in enumerate((ca, cb)):
        p = fit_len(p, 15.4)
        raw_f0 = pa.f0(p)
        shifted = os.path.join(AUD, f"_s{code}{k}.wav")
        r = pitch_to(p, shifted, raw_f0)
        sf0 = pa.f0(shifted)
        assert 105 <= sf0 <= 126, f"吟唱段{k} 降到 {sf0:.1f}Hz，越界"
        segs.append(level(AudioSegment.from_wav(shifted)) + gap(0.3))
        print(f"       吟唱段{k} 源 {raw_f0:.1f}Hz ×{r:.3f} → {sf0:.1f}Hz")
    chant = gap(0.4) + segs[0] + gap(2.0) + segs[1] + gap(2.8)
    cw = os.path.join(AUD, f"_c{code}.wav")
    chant.export(cw, format="wav")
    cm = os.path.join(AUD, f"_cm{code}.wav")
    pa.mix(cw, os.path.join(AUD, f"底乐-{bgm_chant}.wav"), cm)
    cn = os.path.join(AUD, f"_cn{code}.wav")
    pa.norm(cm, cn)
    chant_mp3 = os.path.join(AUD, f"第{code}课-{title}-吟唱.mp3")
    to_mp3(cn, chant_mp3)

    f0 = pa.f0(cw)
    assert 100 <= f0 <= 130, f"吟唱基频越界 {f0:.1f}Hz"
    for f in (v, m, w, cw, cm, cn, os.path.join(AUD, f"_s{code}0.wav"),
              os.path.join(AUD, f"_s{code}1.wav")):
        if os.path.exists(f):
            os.remove(f)
    print(f"{code} {title}  跟读 {pa.dur(read_mp3):.1f}s 吟唱 {pa.dur(chant_mp3):.1f}s "
          f"f0 {f0:.1f}Hz")
    return read_mp3, chant_mp3


def embed(code, title):
    page = os.path.join(DOCS, f"lesson{code}.html")
    pa.embed(page, os.path.join(AUD, f"第{code}课-{title}-跟读.mp3"),
             os.path.join(AUD, f"第{code}课-{title}-吟唱.mp3"))
    pa.verify(page)


if __name__ == "__main__":
    print("use run_batch.py")