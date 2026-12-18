# 開發進度

最後更新：2026-12-18　｜　截止日：2026-12-18（原為 12-16）

每日工作紀錄請看 `WORKLOG.md`。

## 階段總覽

| 階段 | 內容                                         | 狀態      | 存檔      |
| ---- | -------------------------------------------- | --------- | --------- |
| 1    | PDF/TXT 解析、個資遮罩、單元測試             | ✅ 完成   | `b48ccca` |
| 2    | AI 審查流程（LangGraph + ChromaDB + Gemini） | ✅ 完成   | `6ea5aa5` |
| 3    | API（FastAPI）                               | ✅ 完成   | `9e86fe6` |
| 4    | 網頁介面（React + Vanilla CSS）              | ✅ 完成   | `4b920f0` |
| 5    | 部署到 Azure（後端用 Dockerfile）、README 完稿 | ✅ 完成   | `bc8bb12` |

目前自動測試：後端 132 個、前端 27 個全部通過（使用假的 AI，不需金鑰、不花錢）。

## 下一步

- [ ] Claude 額度約 $2.2（單次審查約 $0.05，自動儲值關閉，與 Claude Code 共用；2026-12-18 螢幕截圖為 $2.28），展示前保留幾次
- [x] Phase 5：政策檔與範例合約搬到 `backend/data/`、新增 `backend/requirements.txt`
- [x] Phase 5：Azure 帳號、`az` 已安裝並登入；Resource Group `rg-contract-copilot`、Environment `cae-contract-copilot` 已建立
- [x] Phase 5：後端已部署到 Azure Container Apps：`https://ca-contract-api.delightfuldesert-e5986048.canadacentral.azurecontainerapps.io`（`/api/health` 回 200；映像 `ca-contract-api:v1`、Registry `caf95883ed4facr`、managed identity `id-contract-api`、min 0 / max 1）
- [x] Phase 5：後端 `LLM_API_KEY`（Container App secret `llm-api-key`）、`LLM_BASE_URL`、`LLM_MODEL` 已設定；新版本 `ca-contract-api--0000001` 啟動後 `/api/health` 回 200（冷啟動約 22 秒）。尚未實際跑一次 analyze，要等前端建好後整條流程一起測
- [x] Phase 5：免 Dockerfile 的原始碼建置失敗（buildpacks 只試 .NET、ACR Tasks 被免費訂閱擋住），改走 Dockerfile 備案：`backend/Dockerfile`、`.dockerignore` 已建立並 push（commit `7838b65`），映像用 `linux/amd64` 在本機建置後推到 Registry `caf95883ed4facr`；Docker 只有部署者的 Mac 需要
- [x] Phase 5：GitHub 對 Azure CLI 的 OAuth 授權已撤銷（使用者回報）；已用 `af8bc46` 的 push 確認前端自動部署仍正常
- [x] Phase 5：前端 Static Web App 已建立：`https://white-rock-08fc2830f.6.azurestaticapps.net`（Free、eastus2；workflow 由 Azure 產生）；後端 `CORS_ORIGINS` 已設為此網址並驗證
- [x] Phase 5：workflow 已加 `VITE_API_BASE_URL`，已 push（`5b915ab`），線上 bundle 已含後端網址
- [x] Phase 5：第一次在雲端 analyze 失敗，原因是 `tokenizers` 1.0.0 移除了 ChromaDB 用的 `enable_truncation`；已在 `requirements.txt`、`pyproject.toml` 限制 `tokenizers>=0.23,<1`，映像 `v2` 已推到 Registry 並部署（**程式碼修改尚未 commit**）
- [x] Phase 5：雲端整條流程已通過（使用者回報分析成功；金鑰在雲端可用、無 CORS 問題）
- [x] Phase 5：`tokenizers` 限制已 commit 並 push（`d070fa4`）
- [x] Phase 5：額度保護 A 已完成：專用 workspace `contract-review-copilot`（每月上限 $2.00）＋專用金鑰（30 天到期），已寫入 Azure secret 並重啟；本機 `.env` 也是這支金鑰。金鑰到期（約 2027-01-17）後分析會回 401，需重建並更新本機與 Azure
- [x] Phase 5：舊金鑰已在 Console 停用（disable）；停用後在雲端網址跑一次分析成功（使用者回報），證明雲端用的是新金鑰
- [ ] Phase 5：在 Console 的 Usage 確認花費記在 workspace `contract-review-copilot`；觀察一兩天沒問題後，把已停用的舊金鑰刪除
- [x] Phase 5：額度用完 modal ＋ 分類錯誤訊息已 commit（`af8bc46`）並部署（後端映像 `v3`、版本 `ca-contract-api--0000004`；前端新版已上線）。判斷「額度用完」的規則**沒有用真實錯誤驗證**（Console 上限欄位只收整數，無法低成本觸發）：第一次真的遇到時看後端 log 的 `LLM request failed: kind=... status=... type=... code=...`，必要時修正 `backend/app/llm/client.py` 的 `_looks_like_quota_error`
- [x] Phase 5：額度保護 B（每日 10 次、加拿大東部時間）已 commit（`bc8bb12`）並部署（映像 `v4`、版本 `ca-contract-api--0000005`、`DAILY_ANALYSIS_LIMIT=10`）。計數在記憶體，縮到零或重啟會歸零，只是粗略保護；沒有在雲端實際跑滿 10 次驗證
- [x] Phase 5：線上最終檢查（載入範例、風險卡片、核准、刪除、不支援的檔案）使用者回報全部完成（2026-12-18；未逐項回報看到的畫面）
- [x] 公開網址：使用者決定放在 README（Live demo 段落已寫，**尚未 commit**）。想收回時把 Container App 的 `DAILY_ANALYSIS_LIMIT` 設成 `0` 可擋掉全部分析；但 README 在 GitHub 上留過的網址收不回
- [ ] 收尾：Console 的 Usage 確認花費記在 `contract-review-copilot`；一兩天後刪除已停用的舊金鑰；專案結束後刪除 `rg-contract-copilot`
- [ ] 選配：後端自動部署（GitHub Actions：建映像 → 推 Registry → 更新 Container App）為選配，手動部署已可用
- [x] Phase 5：README 完稿（部署架構 Mermaid 圖、手動部署步驟、設定方式、縮到零的限制、額度與金鑰到期行為）；CLAUDE.md、SPEC.md 的「No Docker」改成實際做法（已 commit，`bc8bb12`）。README 沒放線上網址，因為每次分析都會花使用者的額度；要不要公開網址由使用者決定

### 時程建議

- 12/15：Phase 4 手動測試與核對 Claude 審查品質（已完成）；12/16 可提前開始 Phase 5
- 12/17：Phase 5（Docker、部署、README）；時間不夠就先保住本機展示
- 12/18：截止日，只留緩衝與最後檢查

## 怎麼執行

在 `backend/` 資料夾：

```bash
.venv/bin/pytest                      # 跑測試
.venv/bin/python -m scripts.run_demo  # 用真實 Gemini 審查範例合約
.venv/bin/uvicorn app.main:app --reload  # 啟動 API（文件在 /docs）
```

前端在 `frontend/` 資料夾（先啟動上面的 API）：

```bash
npm run dev   # http://localhost:5173（要用 localhost，CORS 只允許這個）
npm test      # 跑測試
npm run build # 型別檢查與建置
```

金鑰放在 `backend/.env`（不會進 git）。專案用 Python 3.12，系統的 3.15 裝不了 ChromaDB 需要的套件。

## 重要決定

| 決定                                                 | 原因                                                             |
| ---------------------------------------------------- | ---------------------------------------------------------------- |
| 個資遮罩在進 AI 流程之前完成                         | 避免原文被流程狀態保存                                           |
| 模型用 Gemini（透過 OpenAI SDK）                     | 有免費層；免費層內容會被 Google 用於改進產品，**只能用虛構資料** |
| 刪除審查時一併通知後端（`DELETE /api/contracts/{thread_id}`），失敗不擋住畫面 | 合約內容不必留在後端記憶體；後端重啟本來就會清空，所以刪除可重複執行、失敗可忽略 |
| 前後端都部署到 Azure（Static Web Apps + Container Apps），用 GitHub Actions 從 repo 部署，**不用 Docker** | 面試官只要瀏覽器就能開；後端先試「從原始碼建置」，失敗才補 Dockerfile（本機已有 Docker Desktop 可驗證）。待確認：Static Web Apps 與映像倉庫的費用、原始碼建置能否成功 |
| 刪除一律先跳確認視窗（Cancel / Delete），不分審查狀態；漢堡選單的垃圾桶 icon 與失敗卡片的「Remove from list」共用 `App` 裡的同一個視窗 | 使用者要求；避免誤刪，兩個入口行為一致。分析中的項目沒有刪除 icon |
| 供應商只由 `backend/.env` 的三個 `LLM_` 變數決定，程式裡沒有預設值 | 避免 `.env` 與 `config.py` 寫的不一致；缺少時呼叫模型才回 503，健康檢查不受影響 |
| 直接用 OpenAI SDK，不經 LangChain 呼叫模型           | 少一層相容風險                                                   |
| 用 `interrupt()` 做人工核准，不用 `interrupt_before` | 官方文件把後者歸在除錯用途                                       |
| PyMuPDF 維持 2.x（`>=2.2,<3`）                       | 已測試通過，不再花時間降版                                       |
| 嚴重度、頁碼、引文真偽由程式判定                     | 不讓 AI 自由決定                                                 |
| AI 必須對每條政策回覆判定                            | 漏查的政策才偵測得到                                             |
| 視合約為「加拿大國內廠商合約」                       | 讓政策 1.2（幣別與稅）適用；這是假設                             |
| router 和 controller 分開                            | 和個人風格指南的分層一致                                         |
| API 回應一律 `{"data"}` / `{"error":{"message"}}`    | 和個人風格指南一致；SPEC.md 已同步                               |
| 上傳上限 10 MiB                                      | 超過回 413                                                       |
| PDF 解析加鎖                                         | PyMuPDF 不支援多執行緒                                           |
| 前端用原生 `fetch`，不裝 router 與狀態管理套件       | 只有一個畫面、兩個請求                                           |
| 核准區放在右欄內，不用彈出視窗                       | 可以邊看風險邊改信                                               |
| 樣式用 CSS Modules                                   | 依 CLAUDE.md 與個人風格指南；SPEC.md 已同步                      |
| 用漢堡選單列出本次審查，主畫面一次只顯示一份     | 避免新舊結果混淆，又不遺失編輯中的內容                           |
| 審查清單只存在記憶體，重新整理即清空             | 合約內容不寫進瀏覽器                                             |
| 風險色只用在邊框與底色，文字用深色                   | 指定的中、低風險文字色在淺底上對比不足                           |

## 最近一次真實試跑（2026-12-10，單次結果）

範例合約的 7 條政策全部找到問題，共 9 項風險（1.2、4.1 各兩項）。AI 輸出每次可能不同。

2026-12-13 透過 API 再跑一次：9 項風險、無需人工確認項目，分析耗時約 58 秒，核准與重複核准（409）皆正確。

2026-12-15 改用 Claude（`claude-sonnet-5-5`，單次結果）：同樣 7 條政策全部找到問題、9 項風險（1.2、4.1 各兩項，缺漏類 3 項），分析約 22 秒，信件把年費寫成「$120,000 CAD」並提醒需確認金額。

## 已知問題與限制

- AI **建議的新條款沒有經過驗證**。試跑時曾把年費金額 $120,000 寫丟，必須人工檢查。
- 個資遮罩用 regex，**不會**遮人名、地址、`name [at] domain` 這類寫法。
- 缺漏類風險無法用引文驗證。
- 不支援掃描檔（沒有 OCR）。
- Gemini 免費層每個模型每天 20 次請求（2026-12-13 實測回應），一次審查用 3 次，約 6 次審查就用完；部署與面試展示前要處理。
- 審查狀態存在記憶體，重啟後消失；部署時只能跑單一程序／副本。
- PyMuPDF 為 AGPL／商業雙授權，面試時可能被問到。

測試檔放置規則：所有專案放在 `sample_docs/testing/`（全域 `CLAUDE.md`）。

前後端串接與設定說明：`INTEGRATION.md`（本機筆記，不進 git）。`.gitignore` 的這項修改尚未 commit。
