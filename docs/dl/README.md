# 下载目录

本目录存本卷历次安卓安装包，**只增不删**：新版上线后旧版照旧留着，便于比对与回退。

| 版本 | 文件 | 体积 | SHA-256（前 12 位） | 日期 | 状态 |
|---|---|---|---|---|---|
| 0.7.3 | daokedao-songshi-v0.7.3.apk | 35.7 MB | 6c056ae9ac2e | 2026-12-07 | 当前版 |
| 0.7.2 | daokedao-songshi-v0.7.2.apk | 35.7 MB | 929326db4444 | 2026-12-07 | 作废，勿装 |

**0.7.2 作废原因**：MainActivity 里 `Color.parseColor("__PAPER__")` 的模板占位符没被替换，启动瞬间抛 `IllegalArgumentException`，装上即闪退。0.7.3 已把该处改为 `#F7F4EE`，dex 内已核无 `__PAPER__`。

校验值全表见同目录 `SHA256SUMS.txt`（`sha256sum *.apk > SHA256SUMS.txt` 重算）。
当前版同时发布在各仓 GitHub Release（`releases/tag/apk-v<版本>`），总站 `docs/apk/` 只挂当前版。
