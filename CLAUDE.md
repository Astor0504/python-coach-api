# python 教學站

## 部署
- **正式網址（Vercel）**: https://python.coachxue.com（舊網址 python-coach-api.vercel.app 首頁會轉址）
- **Netlify 舊跳板**：2026-12-11 已棄用（`whimsical-panda-485091`，回 404 屬預期，不修、不重建）
- **GitHub**: Astor0504/python-coach-api

## 環境變數（Vercel Production）
- `GROQ_API_KEY`：AI 教練用 Groq **免費方案**（不綁信用卡）。Astor 2026-12-15 要求網站不得呼叫付費 AI，**不要改回 Anthropic 或其他付費 API**；模型與長度限制在 `api/_ai.js`。沒設金鑰時回 503
- `AZURE_KEY`、`AZURE_REGION=eastasia`

## 注意事項
- 共用跟 Excel / ISTQB 同一套 `api/*` 架構（chat / tts / voices / health / _cors / _rateLimit）
- **絕對不要把 API key 放前端**
- 前端走 `<meta name="api-base">` → `/api/*`
- TTS epoch guard 保留
- 曾短暫部署在 Render（`python-coach-api.onrender.com`），已遷移到 Vercel；遇到舊連結改成 Vercel 版

## 2026-07-12 之後的架構事實
- `api/_rateLimit.js`：每 IP 60 RPM（`RATE_LIMIT_RPM` env 可調），套用 chat/tts/voices
- CORS（`api/_cors.js`）：同源永遠放行；白名單外 Origin 回 403；`ALLOWED_ORIGINS` 空/未設時不擋
- SYSTEM_PROMPT 的章節條列由 `CHAPTERS` 陣列動態生成——**加章節只改 CHAPTERS 一處**
- TTS 有前端 Cache API 快取（`tts-v1`，上限 80 條）；formatMessage 整段先 escape 再套 markdown，改渲染邏輯時保持這個順序
- `og-image.png`（1200×630）與 `robots.txt` 在根目錄；OG meta 已含 og:image/og:url/canonical

## 靜態課文（2026-12-15，`seo` 分支）
- `lessons/*.html` 是產生的，**不要手改**。課文改 `scripts/lessons/chNN.json`，再依序跑：`python3 scripts/build_lessons.py`、（工作站根目錄）`python3 tools/site_pages.py`、`python3 tools/seo_apply.py python`
- 英文版：`scripts/lessons-en/chNN.json` → `en/lessons/*.html`、`en/index.html`，同一支產生器；中英 slug 必須相同（hreflang 靠它配對）。網域取自 `index.html` 的 canonical
- 樣式 `lessons.css`、互動 `lessons.js`（選擇題、複製、標記完成、目錄進度）；不呼叫後端
- 進度 `localStorage.py_done`＝完成的章節編號陣列（0–18），首頁 `index.html` 和 `lessons.js` 讀寫同一份；兩邊都是寫入前先重讀，格式不可改
- `CHAPTERS` 的 `title`、`slug` 要跟 JSON 一致，不一致產生器會停下來
- 範例的執行結果驗證：`tools/doudou-sites/check.py`（在隔離環境實跑 `run: true` 的程式）

## 內容風格
- 目標讀者：程式零基礎、想學 python 做自動化
- 避免一上來就講 class / OOP；先講自動化腳本、檔案處理、資料整理
