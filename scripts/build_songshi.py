# -*- coding: utf-8 -*-
"""《润泽说 道可道之宋诗》课页装配器。

数据：scripts/data_*.py，每个模块暴露 LESSONS = [dict, ...]。
产物：docs/lessonNNN.html、docs/index.html、docs/fig/线谱-NNN.svg（同时内联进页面）。

体例与《道可道之唐诗》一致：base.css 是骨架，theme.css 是版式层。
"""
import os, re, glob, importlib.util, json
from pypinyin import lazy_pinyin, Style

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
sys_path = os.path.join(ROOT, "scripts")
import sys
sys.path.insert(0, sys_path)
from pinyin_tone_score import build as build_score  # noqa

BOOK = "润泽说 道可道之宋诗 · 蒙学"
CN = "〇一二三四五六七八九"


def cn_num(n, width=3):
    s = "".join(CN[int(c)] for c in str(n))
    return "〇" * (width - len(s)) + s


def load_lessons():
    out = []
    for f in sorted(glob.glob(os.path.join(sys_path, "data_*.py"))):
        spec = importlib.util.spec_from_file_location(os.path.basename(f)[:-3], f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        out.extend(m.LESSONS)
    out.sort(key=lambda d: d["no"])
    return out


def clauses_of(lines):
    """按句读切成「一句一谱」：一行不超七字，谱面才不挤。"""
    out = []
    for line in lines:
        for c in re.findall(r"[^，。？！；]+[，。？！；]?", line):
            c = c.strip()
            if c:
                out.append(c)
    return out


# 多音字校订：键为（课号, 字），值为（拼音, 调号）。每课只改第一次出现。
PYFIX = {
    (1, "宿"): ("sù", 4),
    (8, "亡"): ("wú", 2),
    (8, "剥"): ("bāo", 1),
    (11, "还"): ("huán", 2),
    (12, "闼"): ("tà", 4),
    (13, "陂"): ("bēi", 1),
    (14, "楝"): ("liàn", 4),
    (19, "散"): ("sǎn", 3),
    (22, "着"): ("zháo", 2),
    (23, "稚"): ("zhì", 4),
    (25, "豚"): ("tún", 2),
    (27, "箨"): ("tuò", 4),
    (29, "聿"): ("yù", 4),
    (30, "挑"): ("tiǎo", 3),
    (34, "见"): ("xiàn", 4),
    (35, "校"): ("jiào", 4),
    (38, "为"): ("wèi", 4),
    (43, "崦"): ("yān", 1),
    (43, "饷"): ("xiǎng", 3),
    (44, "袅"): ("niǎo", 3),
    (46, "簌"): ("sù", 4),
    (46, "缲"): ("qiāo", 1),
    (47, "纤"): ("xiān", 1),
    (49, "阙"): ("què", 4),
    (49, "胜"): ("shēng", 1),
    (49, "绮"): ("qǐ", 3),
    (50, "看"): ("kān", 1),
    (56, "降"): ("xiáng", 2),
    (62, "折"): ("zhé", 2),
    (63, "那"): ("nǎ", 3),
    (64, "啭"): ("zhuàn", 4),
    (64, "蔷"): ("qiáng", 2),
    (1, "处"): ("chù", 4),
    (3, "中"): ("zhōng", 1),
    (4, "长"): ("cháng", 2),
    (5, "长"): ("cháng", 2),
    (11, "重"): ("chóng", 2),
    (12, "长"): ("cháng", 2),
    (35, "长"): ("cháng", 2),
    (37, "重"): ("chóng", 2),
    (46, "长"): ("cháng", 2),
    (48, "长"): ("cháng", 2),
    (49, "长"): ("cháng", 2),
    (50, "长"): ("cháng", 2),
}


def _plain(py):
    """PYFIX 里的拼音可能带调号，统一还原成不带调的字母（ü 记作 v）。"""
    import unicodedata
    out = []
    for ch in py:
        if ch == "ü":
            out.append("v")
            continue
        d = unicodedata.normalize("NFD", ch)
        out.append(d[0])
    return "".join(out)


def phrases_of(lines, no=None):
    """把诗句切成「一行一谱」的字块，带拼音与调号。"""
    rows = []
    for line in lines:
        # 去掉标点，但保留「，。？！」作为断句的停顿（不占格）
        text = re.sub(r"[，。？！、；：“”‘’《》（）·]", "", line)
        py = lazy_pinyin(text, style=Style.TONE3, neutral_tone_with_five=False)
        row = []
        for ch, p in zip(text, py):
            tone = 0
            m = re.search(r"([1-5])$", p)
            if m:
                tone = int(m.group(1))
                tone = 0 if tone == 5 else tone
                p = p[: -1]
            fix = PYFIX.get((no, ch))
            if fix:
                p, tone = _plain(fix[0]), fix[1]
            row.append((ch, p, tone))
        # 「无处」的处读 chù
        for i in range(1, len(row)):
            if row[i][0] == "处" and row[i - 1][0] == "无":
                row[i] = ("处", "chu", 4)
        # 一、不 的变调：后字四声则读二声（一径 yí jìng、不入 bú rù）
        for i, (ch, p, tone) in enumerate(row[:-1]):
            nxt = row[i + 1][2]
            if ch == "一" and tone == 1 and nxt == 4:
                row[i] = (ch, "yi", 2)
            elif ch == "不" and tone == 4 and nxt == 4:
                row[i] = (ch, "bu", 2)
        rows.append(row)
    return rows


HEAD = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="base.css">
<link rel="stylesheet" href="theme.css">
<style>.poem{{line-height:2.05}}.poem div{{margin:3px 0}}
/* 自绘朗诵播放条：不依赖原生控件，手机 WebView 里也点得动 */
.audwrap{{display:flex;align-items:center;gap:14px;height:46px;padding:0 16px;border-radius:23px;
background:#f2f1ee;border:1px solid #e3ddd0}}
.audbtn{{flex:0 0 30px;width:30px;height:30px;border:0;border-radius:15px;background:#a6362c;
display:flex;align-items:center;justify-content:center;padding:0;cursor:pointer;-webkit-tap-highlight-color:transparent}}
.audbtn svg{{width:12px;height:12px;fill:#fdfaf4;display:block}}
.audbtn:active{{transform:scale(.94)}}
.audbar{{position:relative;flex:1 1 auto;height:4px;border-radius:2px;background:#ddd6c7;cursor:pointer}}
.audbar i{{position:absolute;left:0;top:0;bottom:0;width:0;border-radius:2px;background:#a6362c}}
.audbar::after{{content:"";position:absolute;left:0;right:0;top:-10px;bottom:-10px}}
.audtime{{flex:0 0 auto;font:13px/1 -apple-system,"PingFang SC",sans-serif;color:#6b6459;
font-variant-numeric:tabular-nums}}
.audiorow audio{{display:none}}
</style>
</head>"""

TABS = """<div class="tabs">
  <button data-v="kid" class="on">儿童版</button>
  <button data-v="parent">家长版</button>
  <button data-v="both">对读</button>
  <button data-v="print" onclick="window.print()">打印</button>
</div>"""

JS = """<script>
(function(){
  var b=document.body;
  document.querySelectorAll('.tabs button').forEach(function(btn){
    btn.addEventListener('click',function(){
      var v=btn.dataset.v; if(v==='print') return;
      b.className='v-'+v;
      document.querySelectorAll('.tabs button').forEach(function(x){x.classList.remove('on')});
      btn.classList.add('on');
      window.scrollTo({top:0,behavior:'smooth'});
    });
  });

  // 自绘播放条
  var pad=function(n){return n<10?'0'+n:''+n};
  var mmss=function(t){if(!isFinite(t)||t<0)t=0;return Math.floor(t/60)+':'+pad(Math.floor(t%60))};
  document.querySelectorAll('.audiorow').forEach(function(row){
    var a=row.querySelector('audio'), btn=row.querySelector('.audbtn'),
        bar=row.querySelector('.audbar'), fill=row.querySelector('.audbar i'),
        time=row.querySelector('.audtime'), icon=btn.querySelector('svg');
    var PLAY='<path d="M2 1.2v9.6L10.4 6z"/>', PAUSE='<path d="M1.6 1.2h3.1v9.6H1.6zM7.3 1.2h3.1v9.6H7.3z"/>';
    var setIcon=function(p){icon.innerHTML=p};
    var refresh=function(){
      if(a.duration&&isFinite(a.duration)) time.textContent=mmss(a.currentTime)+' / '+mmss(a.duration);
      fill.style.width=(a.duration? (a.currentTime/a.duration*100):0)+'%';
    };
    btn.addEventListener('click',function(e){
      e.preventDefault();
      document.querySelectorAll('audio').forEach(function(x){if(x!==a){x.pause()}});
      if(a.paused){a.play().catch(function(){time.textContent='点播放'})}else{a.pause()}
    });
    a.addEventListener('play',function(){setIcon(PAUSE)});
    a.addEventListener('pause',function(){setIcon(PLAY)});
    a.addEventListener('ended',function(){setIcon(PLAY);a.currentTime=0;refresh()});
    a.addEventListener('timeupdate',refresh);
    a.addEventListener('loadedmetadata',function(){refresh()});
    bar.addEventListener('click',function(e){
      if(!a.duration) return;
      var r=bar.getBoundingClientRect();
      a.currentTime=(e.clientX-r.left)/r.width*a.duration;
      refresh();
    });
  });
})();
</script>"""


def lesson_page(d, svg):
    no = d["no"]
    tag_html = "".join(f'<span class="tag">{t}</span>' for t in d["tags"])
    poem_lines = "".join(f'<div>{c}</div>' for c in clauses_of(d["lines"]))
    what = "\n".join(f"  <p>{p}</p>" for p in d["kid"]["what"])
    steps = "\n".join(f'    <li><b>{a}</b>{b}</li>' for a, b in d["kid"]["steps"])
    zis = "\n".join(
        f'    <div class="zibox"><span class="z">{c}</span><span class="s">{s}</span></div>'
        for c, s in d["kid"]["zi"])
    why = "\n".join(f"  <p>{p}</p>" for p in d["par"]["why"])
    struct = "\n".join(
        f'  <tr><td class="k">{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in d["par"]["struct"])
    zuo = "\n".join(f"  <p>{p}</p>" for p in d["par"]["zuozhe"])
    qs = "\n".join(f"  <li>{q}<span class=\"ans\">要点：{a}</span></li>" for q, a in d["par"]["questions"])
    hero = ""
    _p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img", f"lesson{no:03d}.jpg")
    if os.path.exists(_p):
        hero = (f'<figure class="hero"><img src="img/lesson{no:03d}.jpg" alt="{d["title"]}" loading="lazy">'
                f'<figcaption>图 · {d["title"]}　（{d["author"]}）</figcaption></figure>\n')
    tili = ""
    if d["par"].get("note"):
        tili = (f'  <h2>给家长的一句</h2>\n  <div class="gloss">{d["par"]["note"]}</div>')

    import glob as _glob
    has_audio = bool(_glob.glob(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "音频", f"第{no:03d}课-*-朗诵.mp3")))
    audio_block = ("""  <div class="audiorow"><div class="audlab">朗 诵 · 报题起头，一句一顿，一气读下来</div>
    <div class="audwrap">
      <button class="audbtn" type="button" aria-label="播放"><svg viewBox="0 0 12 12"><path d="M2 1.2v9.6L10.4 6z"/></svg></button>
      <div class="audbar"><i></i></div>
      <span class="audtime">--:--</span>
    </div>
    <audio preload="metadata"></audio></div>
""" if has_audio else "")

    return f"""{HEAD.format(title=f'第{no:03d}课 {d["title"]} · 儿童版／家长版 · 润泽说 道可道之宋诗',
                        desc=f'{d["title"]}，{d["author"]}。儿童版拼音声调线谱与田字格，家长版讲义与作者详解。')}
<body class="v-kid"><div class="page">

<div class="top"><span>{BOOK}</span><span>第{cn_num(no)}课</span></div>
<h1 style="font-size:min(33px, calc(320px / {max(len(d["title"]),3)}));letter-spacing:{'0.06em' if len(d['title'])>8 else '0.14em'}">{("　" if len(d["title"])<=3 else "").join(d["title"])}</h1>
<div class="byline">宋 · {d["author"]}　｜　{d["genre"]}</div>
<div class="tags">{tag_html}</div>

{TABS}

<div class="wrap2">

<!-- ================= 儿童版 ================= -->
<section class="v-kid kid">
  <div class="kk">儿 童 版</div>
  <div class="poem">{poem_lines}</div>
{hero}
  <div class="scorebox">
{svg}
  </div>
{audio_block}
  <h2>这首诗在说什么</h2>
{what}
  <h2>现在做三件事</h2>
  <ul class="steps">
{steps}
  </ul>
  <h2>认三个字</h2>
  <div class="zirow">
{zis}
  </div>
</section>

<!-- ================= 家长版 ================= -->
<section class="v-parent par">
  <div class="pp">家 长 版 · 讲 义</div>
  <h2>为什么第{d["no_cn"]}首是它</h2>
{why}
  <h2>结构</h2>
  <table>
    <thead><tr><th>句</th><th>写什么</th><th>怎么用</th></tr></thead>
    <tbody>
{struct}
    </tbody>
  </table>
  <h2>作者详解</h2>
{zuo}
  <h2>四问与答案要点</h2>
  <ol>
{qs}
  </ol>
{tili}
</section>

</div>

<footer><span>{BOOK} · 第{no:03d}课</span><span>一课一首 · 儿童版与家长版对读</span></footer>
</div>
{JS}
</body></html>
"""


def build_lesson(d):
    phrases = phrases_of(clauses_of(d["lines"]), d["no"])
    svgpath = os.path.join(DOCS, "fig", f'线谱-{d["no"]:03d}.svg')
    build_score(d["title"], f'{d["no"]:03d}', phrases, svgpath, embed=True)
    s = open(svgpath, encoding="utf-8").read()
    s = re.sub(r"^<\?xml[^>]*\?>\s*", "", s).replace("<svg ", '<svg class="tonefig" ', 1)
    open(os.path.join(DOCS, f'lesson{d["no"]:03d}.html'), "w", encoding="utf-8").write(lesson_page(d, s))
    return svgpath



def apk_block():
    """首页安卓包下载块：包存在才出，灌 APK 资产时按标记剥除。"""
    import hashlib
    ver = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
    apk = os.path.join(ROOT, "dist", f"daokedao-songshi-v{ver}.apk")
    if not os.path.exists(apk):
        return ""
    size = os.path.getsize(apk)
    sha = hashlib.sha256(open(apk, "rb").read()).hexdigest()[:12]
    return (f"""<!-- apk-dl:start -->
<h2>安卓离线包</h2>
<p class="small">六十四课整本装进手机：断网可读、零权限、宋体内置，六十四条朗诵音轨与六十四幅主图全在包内，不必联网。<br>
<a href="dl/daokedao-songshi-v{ver}.apk">daokedao-songshi-v{ver}.apk</a>（{size//1048576} MB）· 校验值见 <a href="dl/SHA256SUMS.txt">SHA256SUMS.txt</a>（SHA-256 {sha}…）。</p>
<!-- apk-dl:end -->""")


def index_page(lessons):
    secs = {}
    for d in lessons:
        secs.setdefault(d["sec"], []).append(d)
    blocks = []
    for sec, items in secs.items():
        cards = "\n".join(
            f'    <a class="card" href="lesson{d["no"]:03d}.html" data-band="{d["band_key"]}">'
            f'<span class="n">{d["no"]:03d}</span><span class="t">{d["title"]}</span>'
            f'<span class="d">{d["author"]} · {d["genre"]}</span></a>'
            for d in items)
        blocks.append(f'  <div class="sec">\n  <h2>{sec}（<span class="cnt">{len(items)}</span> 首）</h2>\n'
                      f'  <div class="lessons">\n{cards}\n  </div>\n  </div>')
    body = "\n".join(blocks)
    total = len(lessons)
    APK = apk_block()
    html = f"""{HEAD.format(title="润泽说 道可道之宋诗 · 蒙学读本", desc="九十九课之宋诗部分：一课一首，拼音声调线谱、田字格、家长版讲义与作者详解。")}
<body><div class="page">
<div class="top"><span>{BOOK}</span><span>宋诗六十四课 · 全</span></div>
<h1>宋　诗</h1>
<div class="sub">润 泽 说 · 道 可 道 · 蒙 学 读 本</div>

<div class="lead">
<p>宋人把日子写成了诗：村口的一条篱笆、池塘里的一片小荷、雪夜里的一枝梅。这一卷从宋诗里挑六十四首，按「启蒙村居、山水行旅、四时节令、理趣咏物」四段编次，一课一首，只收孩子念一遍就能看见画面的。</p>
<p>每课三层：一张拼音声调线谱（五条横线是五度高低，红线是字调走向，线长音长），接拼音与田字格，读、唱、写共用一条视线；儿童版说这首诗在说什么、做三件事、认三个字；家长版讲这一首为什么在这里、结构怎么搭、作者是谁、四问怎么答。</p>
</div>

<div class="meta chips">
  <span class="chip-label">按年龄看</span>
  <button class="chip on" data-band="all">全部 · {total} 首</button>
  <button class="chip" data-band="chu">初段 3–6 岁</button>
  <button class="chip" data-band="zhong">中段 6–8 岁</button>
  <button class="chip" data-band="gao">高段 8–11 岁</button>
</div>
<style>@media(max-width:560px){{.page thead{{display:none}}.page table td:first-child{{white-space:normal}}}}</style>
<p class="small" id="filterNote"></p>

{APK}

{body}

<h2>怎么用这一卷</h2>
<table>
  <tr><th>次序</th><th>做什么</th><th>要点</th></tr>
  <tr><td class="k">一</td><td>先听三遍</td><td>不看字，只听调；平声拖长，仄声收住。</td></tr>
  <tr><td class="k">二</td><td>照线谱念</td><td>手指点着一格一格走，一字一顿，句末换气。</td></tr>
  <tr><td class="k">三</td><td>描三个字</td><td>只描三个，描完就停，留一点没描完的想头。</td></tr>
  <tr><td class="k">四</td><td>问四句</td><td>家长版四问，孩子答不上来就换一句问。</td></tr>
</table>

<footer><span>{BOOK}</span><span>全卷六十四课 · 完</span></footer>
</div>
<script>
(function(){{
  var cards=[].slice.call(document.querySelectorAll('a.card'));
  var note=document.getElementById('filterNote');
  function apply(band){{
    var n=0;
    cards.forEach(function(c){{
      var ok = band==='all' || c.dataset.band===band;
      c.style.display = ok?'':'none';
      if(ok) n++;
    }});
    note.textContent = band==='all' ? '' : ('以下 '+n+' 首');
    document.querySelectorAll('.sec').forEach(function(sec){{
      var vis=[].slice.call(sec.querySelectorAll('a.card')).filter(function(c){{return c.style.display!=='none'}}).length;
      var cnt=sec.querySelector('.cnt'); if(cnt) cnt.textContent=vis;
      sec.style.display = vis? '' : 'none';
    }});
  }}
  document.querySelectorAll('button.chip').forEach(function(b){{
    b.addEventListener('click',function(){{
      document.querySelectorAll('button.chip').forEach(function(x){{x.classList.remove('on')}});
      b.classList.add('on'); apply(b.dataset.band);
      if(b.dataset.band!=='all') document.querySelector('.lessons').scrollIntoView({{behavior:'smooth',block:'start'}});
    }});
  }});
  var h=location.hash.replace('#','');
  if(h){{var m={{chu:'chu',zhong:'zhong',gao:'gao'}}[h]; if(m){{var btn=document.querySelector('button.chip[data-band="'+m+'"]'); if(btn) btn.click();}}}}
}})();
</script>
</body></html>
"""
    open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8").write(html)


def main():
    lessons = load_lessons()
    for d in lessons:
        d["no_cn"] = f'{d["no"]:03d}'
        if "band_key" not in d:
            d["band_key"] = "chu" if d.get("band", "").startswith("初") else (
                "zhong" if d.get("band", "").startswith("中") else "gao")
        build_lesson(d)
        print("ok", d["no"], d["title"])
    index_page(lessons)
    print("index:", len(lessons), "课")


if __name__ == "__main__":
    main()