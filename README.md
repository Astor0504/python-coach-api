# Python 自動化學習實驗室（PY / TRACE）

給程式零基礎、想用 Python 做自動化的學習者的互動學習網站，內建 AI 學習教練與中文語音朗讀。

**線上網址：** https://python.coachxue.com

## 畫面截圖

| 首頁 | 課程頁 | AI 學習教練 |
| :-: | :-: | :-: |
| <img src="docs/screenshots/01-home.webp" alt="Python 學習實驗室首頁" width="260"> | <img src="docs/screenshots/02-lesson.webp" alt="Python 學習實驗室課程頁" width="260"> | <img src="docs/screenshots/03-ai-coach.webp" alt="Python 學習實驗室AI 學習教練" width="260"> |

## 主要功能

- **19 個章節：** 主線 16 章，從變數、條件判斷、容器、迴圈、函式、裝飾器、物件導向，到模組、錯誤處理與測試、專案實作；另有 Git、檔案讀寫、Type Hints 三個補充章節。
- **AI 學習教練：** 依目前章節回答問題，教練的章節知識由同一份章節清單自動產生，新增章節只要改一處。
- **語音朗讀：** 用 Azure Speech 的台灣中文語音朗讀教練回覆，前端會快取最近的語音，減少重複請求。
- **學習輔助：** 程式碼區塊語法標示、一鍵複製、章節完成進度。

## 使用技術

- **前端：** HTML、CSS、JavaScript（單頁）
- **後端：** Node.js，部署為 Vercel Serverless Functions（/api/chat、/api/tts、/api/voices、/api/health）
- **AI：** Groq 免費方案（主模型 openai/gpt-oss-120b，失敗時改用 gpt-oss-20b）
- **語音：** Azure Speech
- **部署：** Vercel

## 資訊安全設計

- 所有金鑰只放在後端環境變數，前端程式不含任何金鑰。
- 每個 IP 每分鐘 60 次的請求上限，並有 CORS 白名單與語音白名單。
- 模型和回覆長度由後端決定，不接受前端指定。

## 我負責的部分

個人獨立專案，搭配 AI 程式助理開發：課程內容規劃與編排、網站開發、AI 教練與語音功能串接、部署與維運。

## 本機執行

需要 Node.js 18 以上。
1.  複製環境變數範本：cp .env.example .env
2.  在 .env 填入 AZURE_KEY、GROQ_API_KEY
3.  啟動：node server.js
4.  開啟 http://localhost:5174

## 環境變數

- **GROQ_API_KEY：** AI 教練必填（Groq 免費方案金鑰）
- **AZURE_KEY：** 語音朗讀必填
- **AZURE_REGION：** 預設 eastasia
- **ALLOWED_ORIGINS：** 正式環境的 CORS 白名單
- **RATE_LIMIT_RPM：** 每個 IP 每分鐘請求數，預設 60
- **PORT：** 預設 5174
