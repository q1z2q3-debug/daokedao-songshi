# -*- coding: utf-8 -*-
"""蒙学诗的「吟诵/跟读」音频流水线（润泽说 道可道之唐诗专用）。

一条命令走完六步：取回 TTS → 拼报题 → 归一 → 配底乐 → 内嵌进页面 → 校验。

子命令
------
fetch  <url> <out.wav>                     把 TTS 返回的 aka 链接落成 44.1k 单声道 wav
stitch <intro.wav> <poem.wav> <out.wav>     报题 + 0.9s 静音 + 正文，电平先配平
mix    <voice.wav> <bgm.wav> <out.wav>      加底乐（底乐 = 人声 1/9），限峰 -1.4 dB
norm   <in.wav> <out.wav> [--rms 2700]      统一响度，限峰 0.89
embed  <page.html> <a.mp3> [b.mp3]         按顺序把音轨 base64 内嵌进 <audio>（1 或 2 条）
verify <page.html>                          解出内嵌音频，ffprobe 复核可解码与时长

铁律（踩过的坑，别再踩）
------------------------
1. alimiter 必须写 level=false，否则它把峰值拉回 0 dB → 削波，听着「乱码」。
2. 报题单独合成再拼，别写进整段长文本，否则易触发合成审核。
3. 手机端页面播放音频**必须内嵌 base64**：GitHub Pages 这类静态站经代理后
   不返回 206/Range，移动端播放器会「点了没反应」。
4. 改页面文案绝不用全局字符串替换，会连带改掉 src 里的文件名 → 404。
5. 每次改完音频，必过 embed + verify，宁可报错不要静音交付。
"""
import base64, os, struct, subprocess, sys, wave


# ---------- 基础 ----------
def sh(a, **kw):
    return subprocess.run(a, check=True, capture_output=True, text=True, **kw)


def dur(f):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "csv=p=0", f]).stdout.strip())


def rms_peak(f):
    w = wave.open(f)
    d = w.readframes(w.getnframes())
    raw = struct.unpack("<%dh" % (len(d) // 2), d)
    rms = (sum(x * x for x in raw) / max(len(raw), 1)) ** 0.5
    peak = max((abs(x) for x in raw), default=0) / 32768.0
    return rms, peak


def db(p):
    import math
    return 20 * math.log10(max(p, 1e-9))


# ---------- 步骤 ----------
def fetch(url, out):
    import urllib.request
    raw = "/tmp/_poem_tts_raw"
    open(raw, "wb").write(urllib.request.urlopen(url, timeout=60).read())
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-ar", "44100", "-ac", "1", out])
    print(f"fetch  {out}  {dur(out):.1f}s")


def stitch(intro, poem, out, gap=0.9):
    gi = rms_peak(poem)[0] / max(rms_peak(intro)[0], 1)
    fc = (f"[0:a]volume={gi:.3f},apad=pad_dur={gap}[i];[1:a]volume=1.0[p];"
          f"[i][p]concat=n=2:v=0:a=1[a]")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", intro, "-i", poem,
        "-filter_complex", fc, "-map", "[a]", "-ar", "44100", "-ac", "1", out])
    print(f"stitch {out}  {dur(out):.1f}s")


def mix(voice, bgm, out, target=3000, ratio=9):
    r, _ = rms_peak(voice)
    gain = target / max(r, 1)
    total = round(dur(voice) + 4.5, 2)
    gb = gain / ratio
    fc = (f"[0:a]aresample=44100,volume={gain:.3f},adelay=1500|1500,apad=pad_dur=3.2[v];"
          f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{total},volume={gb:.3f},"
          f"afade=t=in:st=0:d=2,afade=t=out:st={round(total-4,2)}:d=4[m];"
          f"[v][m]amix=inputs=2:duration=longest:normalize=0,atrim=0:{total},"
          f"alimiter=limit=0.85:level=false[a]")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", voice, "-i", bgm,
        "-filter_complex", fc, "-map", "[a]", "-ac", "2", "-ar", "44100", out])
    _, p = rms_peak(out)
    assert p <= 0.86, f"削波：{out} peak {db(p):.1f} dB"
    print(f"mix    {out}  rms {rms_peak(out)[0]:.0f}  peak {db(p):.1f} dB")


def norm(src, out, target=2700):
    r, p = rms_peak(src)
    g = min(target / max(r, 1), 0.86 / max(p, 1e-6))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
        f"volume={g:.3f},alimiter=limit=0.89:level=false", out])
    r2, p2 = rms_peak(out)
    print(f"norm   {out}  rms {r2:.0f}  peak {db(p2):.1f} dB")


def f0(path):
    """粗测基频中位数（Hz），用来守嗓音门槛：吟诵须落在 100–128 Hz。"""
    import numpy as np
    w = wave.open(path); sr = w.getframerate()
    d = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
    hop = int(sr * 0.05); vals = []
    for i in range(0, len(d) - hop * 2, hop):
        x = d[i:i + hop]
        if (x ** 2).mean() ** 0.5 < 500:
            continue
        x = x - x.mean()
        ac = np.correlate(x, x, "full")[len(x) - 1:]
        lo, hi = int(sr / 400), int(sr / 70)
        if hi >= len(ac):
            continue
        p = int(ac[lo:hi].argmax()) + lo
        if ac[p] > 0.3 * ac[0]:
            vals.append(sr / p)
    return float(np.median(vals)) if vals else 0.0


def voicemark(path, lo=100, hi=128):
    v = f0(path)
    ok = lo <= v <= hi
    print(f"voicemark {path}  f0 {v:.1f} Hz  " + ("OK" if ok else f"!! 越界（须 {lo}–{hi}）"))
    return ok


def stretch(src, out, target):
    """把语音拉到指定总时长（保音高），用于吟诵定腔。"""
    d = dur(src); f = d / float(target)
    af = ["atempo=%.3f" % max(f, 0.5)]
    rem = f / max(f, 0.5)
    if abs(rem - 1) > 0.01:
        af.append("atempo=%.3f" % rem)
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", ",".join(af), out])
    print(f"stretch {out}  {d:.1f}s -> {dur(out):.1f}s")


def embed(page, *mp3s):
    import re
    s = open(page, encoding="utf-8").read()
    buf = [base64.b64encode(open(f, "rb").read()).decode() for f in mp3s]
    k = 0

    def rep(m):
        nonlocal k
        b = buf[k]; k += 1
        return ('<audio controls preload="metadata" '
                'src="data:audio/mpeg;base64,%s"></audio>' % b)

    s = re.sub(r'<audio[^>]*></audio>', rep, s)
    assert k == len(buf), f"页面里只有 {k} 个 <audio>，给了 {len(buf)} 条音轨"
    open(page, "w", encoding="utf-8").write(s)
    print(f"embed  {page}  {os.path.getsize(page)/1024:.0f} KB")


def verify(page):
    import re
    s = open(page, encoding="utf-8").read()
    blobs = re.findall(r'src="data:audio/mpeg;base64,([^"]+)"', s)
    assert len(blobs) >= 1, "页面里没有内嵌音轨"
    for i, b in enumerate(blobs, 1):
        data = base64.b64decode(b)
        assert data[:3] == b"ID3" or data[:2] == b"\xff\xfb", "不是有效 mp3"
        p = f"/tmp/_verify{i}.mp3"
        open(p, "wb").write(data)
        _, pk = 0, None
        print(f"verify track{i}  {dur(p):.1f}s  {len(data)/1024:.0f} KB")
    print("verify OK")


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    c, a = sys.argv[1], sys.argv[2:]
    if c == "fetch":  fetch(a[0], a[1])
    elif c == "stitch": stitch(a[0], a[1], a[2])
    elif c == "mix":  mix(a[0], a[1], a[2])
    elif c == "norm": norm(a[0], a[1])
    elif c == "stretch": stretch(a[0], a[1], float(a[2]))
    elif c == "voicemark":
        ok = voicemark(a[0]) if len(a) == 1 else voicemark(a[0], float(a[1]), float(a[2]))
        sys.exit(0 if ok else 1)
    elif c == "embed": embed(*a)
    elif c == "verify": verify(a[0])
    else: print(__doc__); sys.exit(2)


if __name__ == "__main__":
    main()