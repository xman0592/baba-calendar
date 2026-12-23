# 爸爸行事历

给爸爸做的手机行事历（PWA）：**四象限优先 + 到点提醒**，科学安排时间与事务。

- 手机网页，微信/浏览器打开链接即可用；可添加到手机桌面，断网也能打开
- 数据存在手机本地 localStorage（键名 `baba-calendar-v1`），不上传
- 支持导出/导入 JSON 备份

## 功能

- **日历**：月视图看哪天有事（小圆点按象限上色），点日期看当日清单
- **四象限**：重要且紧急（红）/ 重要不紧急（绿·核心区）/ 紧急不重要（黄）/ 都不紧急（灰），顶部自动给科学提示
- **事务**：标题、日期、时间（可不填）、象限、备注；打勾完成；点开可改/删
- **过期未完成**：看「今天」时顶部提示，一键「挪到今天」
- **提醒**：
  - App 内：到点弹系统通知 + 响铃震动（网页开着或在后台时）
  - 加入手机日历：生成带 VALARM 的 .ics，关掉网页也准时响（最稳）
- **备份**：设置里导出 / 导入 JSON

## 目录

```
baba-calendar/
├─ index.html           应用本体（全部逻辑和样式都在这里）
├─ manifest.webmanifest PWA 配置
├─ sw.js                离线缓存
├─ version.json         版本号（更新时改这里）
├─ icons/               桌面图标
├─ 使用说明.md
└─ README.md
```

## 本地预览

```powershell
cd C:\Windows\system32\ccbots\baba-calendar
python -m http.server 8766
```

浏览器打开 http://127.0.0.1:8766

## 部署到 GitHub Pages

仓库：`xman0592/baba-calendar`，线上地址 https://xman0592.github.io/baba-calendar/

1. 改 `index.html`
2. 改 `version.json` 里的 `version`
3. 改 `sw.js` 里的 `CACHE = 'baba-calendar-vX.Y.Z'`
4. `git commit && git push`，Pages 自动重建

手机端联网重新打开即拿到新版；本地数据不受影响。

## 测试

`_test_app.py`（核心流程：增删改、完成、象限、过期、备份、ics）、`_test_remind.py`（到点提醒链路）。
先本地起 `python -m http.server 8765 --bind 127.0.0.1`，再 `python _test_app.py`。
