# 安卓包出包检查（宋诗卷）

按顺序走，每一步都有 FAIL 的可能，别跳。

## 一、模板占位符（本轮闪退的根因）

出包前必须扫一遍全工程占位符，一个不许留：

```bash
grep -rn "__[A-Z][A-Z_]*__" dist/apk-<slug>/app/src/main/java dist/apk-<slug>/app/src/main/res dist/apk-<slug>/app/src/main/AndroidManifest.xml
```

- `MainActivity.java` 的 `Color.parseColor("__PAPER__")` 曾原样编进 dex，`onCreate` 里先于 WebView 执行，非法颜色串直接抛 `IllegalArgumentException` → 点开即闪退。正确值是纸色 `#F7F4EE`。
- 包内自查：`unzip -p <apk> classes.dex | strings | grep -E "F7F4EE|__PAPER__"`，须见前者、不见后者。
- Manifest 的 `__APP_NAME__` 要替成书名；`package` 属性留空（`build_apk.sh` 会补）。

## 二、顺序

1. 改 `apk-config.json` 的 `version_code`（主×1000+次，0.7.3 → 73）与 `version_name`
2. `python3 scripts/build_apk_assets.py songshi`
3. `cd dist/apk-songshi && bash build_apk.sh`
4. 用 `runze-release` 重签 `build/aligned.apk` → `dist/daokedao-songshi-v<ver>.apk`
5. **出包之后再 build 页面**：首页下载块按 `VERSION` 找包，包不在 `dist` 里时块为空
6. `python3 scripts/embed_all.py`（重出 64 页并回填音轨）
7. 包进 `docs/dl/`、重算 `SHA256SUMS.txt`、更新 `docs/dl/README.md` 台账
8. Release `apk-v<ver>` 上传资产；总站 `docs/apk/`、`APK_BOOKS`、二维码、校验表四处同更
9. `apk_audit.py` 过七门

## 三、验收五门（缺一不算完）

清单 `aapt2 dump badging`（package / versionCode / label / launchable）；签名 `apksigner verify -v` 三项 true + `zipalign -c -v 4`；断链（解包 `assets/` 逐页 href/src 全 exists，须 0）；字体（`assets/fonts/*.woff2` 在、页面有 `@font-face`）；体积权限（`assets/lesson*.html` 等于课数、《Manifest》无 `<uses-permission>`）。

## 四、作废包不销毁

坏包留在 `docs/dl/`，台账标「作废，勿装」并写原因；总站入口只指向当前版。新版同包名同证书，可直接覆盖升级。
