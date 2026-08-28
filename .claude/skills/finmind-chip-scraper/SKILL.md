---
name: finmind-chip-scraper
description: 抓取台股個股「最近一個月」的籌碼變化資料——融資融券餘額增減、券商分點進出(買賣超排行)、三大法人買賣超,並整理成一份文字報告與 CSV。資料來源是 FinMind 開放 API,用同一套介面涵蓋三種資料,尤其是分點進出(各券商分點對單一股票的每日買賣)目前沒有其他免費、結構化的官方替代來源。當使用者輸入股票代號要求查詢「籌碼變化」「融資融券」「分點進出」「券商買賣超」「大戶進出」,或提到 FinMind 時,務必使用此 skill,即使沒有明講「爬蟲」兩個字也一樣。若使用者要的是「三大法人買賣超、持股分級(大戶vs散戶)」這類已有 goodinfo-chip-scraper skill 涵蓋的資料且不需要分點進出,可以改用那個 skill;兩者可以互補使用。
---

# 台股近一個月籌碼變化(融資融券 + 分點進出)

抓取指定股票代號「近一個月」(可調整)的融資融券餘額變化、券商分點進出排行、
三大法人買賣超,產生一份聚焦「這段期間籌碼往哪裡集中」的報告。

## 資料來源

全部透過 [FinMind](https://finmind.github.io/) 開放 API
(`https://api.finmindtrade.com/api/v4/data`)抓取:

| 資料 | FinMind dataset | 說明 |
|---|---|---|
| 融資融券 | `TaiwanStockMarginPurchaseShortSale` | 融資/融券買賣與餘額 |
| 分點進出 | `TaiwanStockTradingDailyReport` | 每個券商分點對這支股票的每日買賣股數 |
| 三大法人買賣超 | `TaiwanStockInstitutionalInvestorsBuySell` | 外資/投信/自營商買賣超 |

選用 FinMind 而非直接刻官方 TWSE 端點,是因為**分點進出資料沒有已知的免費官方
開放 API**(TWSE/TDCC 都不提供),FinMind 是少數有清楚文件、結構化提供這項資料
的免費來源,而且三項資料可以用同一套 `dataset` + `data_id` + `start_date` +
`end_date` 規則呼叫,程式碼比分別接三種官方格式簡單。

所有 dataset 名稱、欄位、參數細節都記錄在
`references/finmind_datasets.md`,遇到抓取失敗或欄位對不上時務必先查這份文件。

## 使用前必讀

1. **這個 skill 撰寫時,沙盒環境沒有對外網路可以實際呼叫 FinMind API 驗證**,
   dataset 名稱與欄位是透過搜尋官方文件與社群文章整理出來的,可信度不低但
   未經即時測試。**第一次使用務必加 `debug = TRUE`**,確認每個 dataset 真的
   有抓到資料、欄位名稱吻合,而不是空結果或錯誤。若欄位對不上,先打開瀏覽器
   到 `https://finmind.github.io/tutor/TaiwanMarket/Chip/` 對照最新文件。
2. `TaiwanStockTradingDailyReport`(分點進出)資料量大,一次查詢一整個月的
   區間是否穩定回傳完整資料尚未驗證。`fetch_broker_branch()` 會先嘗試整段
   區間一次查詢,若拿到的交易日數明顯不足才自動改成逐日查詢再合併,兩種情況
   在 `debug = TRUE` 時都會印出訊息,方便確認實際發生了哪一種。
3. 未帶 token 時 FinMind 額度是 300 次/小時,註冊帳號(`finmindtrade.com`)
   拿到 token 後可提升到 600 次/小時。可以把 token 存進環境變數
   `FINMIND_TOKEN`,或每次呼叫時用 `token = "xxx"` 傳入。抓「近一個月」單一
   股票的三項資料,即使分點進出整段查詢失敗要逐日 fallback(約 20 次呼叫),
   總呼叫數仍遠低於免費額度。
4. 分點進出的解讀提醒:**同一個券商分點代碼可能是很多不同客戶下單的合併結果**,
   不代表背後一定是特定主力或法人,建議搭配三大法人買賣超、融資融券變化,以及
   股價走勢一起判斷,不要單獨依賴分點排名做交易決策。

## 執行方式

```r
source("scripts/fetch_monthly_chip.R")

# 第一次使用: 開 debug, 確認三個 dataset(尤其分點進出)真的有抓到資料
result <- generate_monthly_chip_report("2330", months_back = 1, debug = TRUE)

# 確認沒問題後可以關掉 debug
result <- generate_monthly_chip_report("6668", months_back = 1)

# 有 FinMind token 可以帶進去(或先用 Sys.setenv(FINMIND_TOKEN = "xxx"))
result <- generate_monthly_chip_report("2330", months_back = 1, token = "xxx")
```

`generate_monthly_chip_report(stock_id, months_back = 1, out_dir = "output", token = NULL, top_n = 10, debug = FALSE)`
會:

1. 抓取近 `months_back` 個月(預設 1 個月)的融資融券、分點進出、三大法人買賣超
2. 把各項原始資料存成 CSV 到 `output/{股票代號}_*.csv`
3. 把分點進出彙總成「近一個月各分點累計買超/賣超排行」(`{股票代號}_branch_flow_summary.csv`),包含買進股數、賣出股數、買賣超股數/張數、進出天數、淨買超天數
4. 產生一份文字報告存到 `output/{股票代號}_monthly_chip_report.txt`,並印在 console,內容涵蓋:
   - 融資餘額、券餘額在區間頭尾的變化方向與幅度
   - 三大法人(外資/投信/自營商)在區間內的買賣超加總
   - 分點進出買超/賣超前 `top_n`(預設 10)名分點,附上各分點的進出天數與淨買超天數,方便判斷是「單日大單」還是「連續多日累積」

## 如果抓取失敗時該怎麼辦

見 `references/finmind_datasets.md` 的「如果 FinMind 抓不到資料時該怎麼辦」段落。
簡要重點:

- 先用 `debug = TRUE` 確認是哪個 dataset、哪個 HTTP 狀態碼失敗。
- 429 或提示超過額度:等下一個整點重置,或申請 token 提升額度。
- 融資融券、三大法人:若 FinMind 整個服務中斷,可以改用 `goodinfo-chip-scraper`
  skill 裡已驗證/推論過的官方 TWSE 端點(`T86`、`MI_MARGN`)備援。
- 分點進出:目前沒有其他已驗證的免費替代來源,建議等 FinMind 恢復,或人工到
  券商看盤軟體查詢,不建議在沒驗證過網址格式的情況下貿然改接 goodinfo.tw。

## 和 goodinfo-chip-scraper skill 的分工

- `goodinfo-chip-scraper`:三大法人、融資融券、現股當沖、**股東持股分級(大戶vs散戶)**,預設抓近 3 個月,資料源是官方 TWSE/TDCC。
- `finmind-chip-scraper`(這個 skill):融資融券、**分點進出**、三大法人,預設抓近 1 個月,資料源是 FinMind,補上前者沒有的分點進出資料。

若使用者同時想要「大戶散戶持股分級」加上「分點進出」的完整籌碼圖像,可以兩個
skill 一起跑,分別看兩份報告。
