# 润泽说 道可道之宋诗 · 蒙学读本

六十四课，一课一首。四段编次：启蒙村居（001–024）、山水行旅（025–044）、四时节令（045–057）、理趣咏物（058–064）。

- 在线阅读：https://q1z2q3-debug.github.io/daokedao-songshi/
- 体例：`docs/base.css`（骨架）＋ `docs/theme.css`（版式层，与唐诗卷同一份）
- 装配：`python3 scripts/build_songshi.py`（读 `scripts/data_*.py`，出 100 页级静态站）
- 课页三层：拼音声调线谱＋田字格（`scripts/pinyin_tone_score.py`）／儿童版（这首诗在说什么、做三件事、认三个字）／家长版（为什么这一首、结构、作者详解、四问）

本卷只收宋诗（含宋词数首），不含补遗唐音。

配图：008–030 已供 19 幅（1328×1776），其中 030 起为沙箱内分层代码作画，见 `book/配图准则.md` 与 `scripts/scenepaint.py`；其余课仍待供。

## 安卓离线包

- 当前版：`daokedao-songshi-v0.7.2.apk`（35.7 MB，`versionCode 72`），见 `docs/dl/`，直链 https://q1z2q3-debug.github.io/daokedao-songshi/dl/daokedao-songshi-v0.7.2.apk
- 历次包在 `docs/dl/` 只增不删，清单与哈希见 `docs/dl/README.md` 与 `SHA256SUMS.txt`
- 出包工程 `dist/apk-songshi/`（aapt2 → javac → d8 → zipalign → apksigner 手工链，不进库）、`scripts/build_apk_assets.py`、`.github/workflows/apk.yml`
- 六十四课整本离线：零权限、断网可读、宋体内置，64 条朗诵音轨与 64 幅主图全在包内
