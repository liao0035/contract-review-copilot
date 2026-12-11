# 開發進度

最後更新：2026-12-10　｜　截止日：2026-12-16

## 階段總覽

| 階段 | 內容 | 狀態 | 存檔 |
|---|---|---|---|
| 1 | PDF/TXT 解析、個資遮罩、單元測試 | ✅ 完成 | `b48ccca` |
| 2 | AI 審查流程（LangGraph + ChromaDB + Gemini） | ✅ 完成 | `6ea5aa5` |
| 3 | API（FastAPI） | ⬜ 下一步 | |
| 4 | 網頁介面（React + Vanilla CSS） | ⬜ 未開始 | |
| 5 | Docker、部署、README 完稿 | ⬜ 未開始 | |

目前自動測試：90 個全部通過（使用假的 AI，不需金鑰、不花錢）。

## 下一步

- [ ] Phase 3：`GET /api/health`、`POST /api/contracts/analyze`（含 `?use_demo=true`）、`POST /api/contracts/{thread_id}/approve`
- [ ] Phase 3：限制上傳檔案大小；把解析錯誤和 AI 錯誤轉成清楚的回應
- [ ] Phase 4：核准畫面提醒「請檢查 AI 建議的新條款」
- [ ] Phase 4：顯示「需人工確認」清單；缺漏條款標示「合約未載明」
- [ ] Phase 5：安裝 Docker（本機目前沒有）

## 怎麼執行

在 `backend/` 資料夾：

```bash
.venv/bin/pytest                      # 跑測試
.venv/bin/python -m scripts.run_demo  # 用真實 Gemini 審查範例合約
```

金鑰放在 `backend/.env`（不會進 git）。專案用 Python 3.12，系統的 3.15 裝不了 ChromaDB 需要的套件。

## 重要決定

| 決定 | 原因 |
|---|---|
| 個資遮罩在進 AI 流程之前完成 | 避免原文被流程狀態保存 |
| 模型用 Gemini（透過 OpenAI SDK） | 有免費層；免費層內容會被 Google 用於改進產品，**只能用虛構資料** |
| 直接用 OpenAI SDK，不經 LangChain 呼叫模型 | 少一層相容風險 |
| 用 `interrupt()` 做人工核准，不用 `interrupt_before` | 官方文件把後者歸在除錯用途 |
| PyMuPDF 維持 2.x（`>=2.2,<3`） | 已測試通過，不再花時間降版 |
| 嚴重度、頁碼、引文真偽由程式判定 | 不讓 AI 自由決定 |
| AI 必須對每條政策回覆判定 | 漏查的政策才偵測得到 |
| 視合約為「加拿大國內廠商合約」 | 讓政策 1.2（幣別與稅）適用；這是假設 |

## 最近一次真實試跑（2026-12-10，單次結果）

範例合約的 7 條政策全部找到問題，共 9 項風險（1.2、4.1 各兩項）。AI 輸出每次可能不同。

## 已知問題與限制

- AI **建議的新條款沒有經過驗證**。試跑時曾把年費金額 $120,000 寫丟，必須人工檢查。
- 個資遮罩用 regex，**不會**遮人名、地址、`name [at] domain` 這類寫法。
- 缺漏類風險無法用引文驗證。
- 不支援掃描檔（沒有 OCR）。
- 審查狀態存在記憶體，重啟後消失。
- PyMuPDF 為 AGPL／商業雙授權，面試時可能被問到。
