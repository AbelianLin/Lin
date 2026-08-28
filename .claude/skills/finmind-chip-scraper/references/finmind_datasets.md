# FinMind 端點筆記

這個 skill 的資料來源是 [FinMind](https://finmind.github.io/) 的 RESTful API
(`https://api.finmindtrade.com/api/v4/data`),一個免費、開源、統一格式的台股資料
平台,好處是三大法人、融資融券、分點進出都用同一套 `dataset` + `data_id` +
`start_date` + `end_date` 參數規則呼叫,不用像 TWSE 官方那樣為每種報表湊不同的
網址格式。

## ⚠️ 誠實聲明(務必閱讀)

撰寫這個 skill 時,沙盒環境的網路出口被 proxy 政策擋掉,**無法直接呼叫
`api.finmindtrade.com` 做即時驗證**(`curl` 測試回傳 `403 CONNECT tunnel
failed`)。以下的 dataset 名稱、參數、欄位是透過網路搜尋 FinMind 官方文件
(`finmind.github.io/tutor/TaiwanMarket/Chip/`)與社群文章交叉比對整理出來的,
可信度不低,但**第一次實際使用時務必開 `debug = TRUE`**,確認真的有拿到資料、
欄位名稱吻合,而不是盲目相信這份筆記。若欄位對不上,先用瀏覽器打開
`https://finmind.github.io/tutor/TaiwanMarket/Chip/` 對照最新文件。

## 端點與參數

共用 base URL:`https://api.finmindtrade.com/api/v4/data`

| 參數 | 說明 |
|---|---|
| `dataset` | 資料集名稱,見下表 |
| `data_id` | 股票代號,例如 `2330` |
| `start_date` / `end_date` | `YYYY-MM-DD` |
| `token` | 選填。未帶 token 預設 300 次/小時,註冊帳號拿到 token 後可提升到 600 次/小時 |

回傳格式固定為 JSON:`{ "msg": "success", "status": 200, "data": [ {...}, {...} ] }`,
`data` 是一個 list of records,可以直接轉成 data.frame。

## 三大資料集

| 資料 | dataset 名稱 | 主要欄位 |
|---|---|---|
| 三大法人買賣超 | `TaiwanStockInstitutionalInvestorsBuySell` | `date`, `stock_id`, `name`(法人類別: `Foreign_Investor` 外資, `Investment_Trust` 投信, `Dealer_self` 自營商自營, `Dealer_Hedging` 自營商避險), `buy`(買進股數), `sell`(賣出股數) |
| 融資融券 | `TaiwanStockMarginPurchaseShortSale` | `date`, `stock_id`, `MarginPurchaseBuy`/`MarginPurchaseSell`(融資買進/賣出)、`MarginPurchaseTodayBalance`/`MarginPurchaseYesterdayBalance`(融資今日/昨日餘額)、`ShortSaleBuy`/`ShortSaleSell`(融券買進/賣出)、`ShortSaleTodayBalance`/`ShortSaleYesterdayBalance`(融券今日/昨日餘額)、`OffsetLoanAndShort`(資券互抵) |
| 分點進出(券商分點每日買賣) | `TaiwanStockTradingDailyReport` | `date`, `stock_id`, `securities_trader_id`(券商/分點代碼), `securities_trader`(券商/分點名稱), `price`(成交價), `buy`(買進股數), `sell`(賣出股數) |

`TaiwanStockTradingDailyReport` 是「指定股票 + 指定日期」下,當天有交易這支股票的
每一個券商分點各自買賣了多少股,一天可能有數百到上千個分點,是分點進出分析的核心
資料源。這個 dataset 資料量大,官方文件提到單日查詢是常態用法;這個 skill 的抓取
函式會先嘗試整段區間一次查詢,若回傳的交易日數不足才自動改成逐日查詢(見
`scripts/fetch_monthly_chip.R` 的 `fetch_broker_branch()`)。

其他相關但這個 skill 目前沒用到的 dataset(供之後擴充參考):
`TaiwanStockTradingDailyReportSecId`(指定券商代碼,查該券商在各股票的交易,用途
和這裡相反:是「以券商為主角」而不是「以股票為主角」)、
`TaiwanStockTradingDailyReportSecIdAgg`(該券商的彙總統計)。

## Token 與頻率限制

- 不帶 token:300 次/小時
- 註冊 FinMind 帳號(`https://finmindtrade.com/`)拿到 token 後:600 次/小時,免費方案長期有效
- Token 可以用環境變數 `FINMIND_TOKEN` 提供,或直接傳入 `generate_monthly_chip_report()` 的 `token` 參數
- 抓「近一個月」的分點進出,若整段區間一次查詢失敗要逐日 fallback,大約是 20 個交易日
  x 1 個 dataset = 20 次呼叫,再加上三大法人、融資融券各抓一次區間查詢,總呼叫數
  遠低於免費額度,不太需要擔心頻率限制,但腳本仍保留請求間隔(見
  `REQUEST_DELAY_SEC`),避免短時間內密集打 API。

## 如果 FinMind 抓不到資料時該怎麼辦

1. 先確認股票代號正確、日期區間內確實有交易日(國定假日/週末沒有資料是正常的)。
2. 用 `debug = TRUE` 看是哪個 dataset 失敗、HTTP 狀態碼是什麼。
3. 若是 429 或提示超過額度,代表頻率限制打到了,通常要等到下一個整點才會重置;
   若沒有 token,先申請一個免費 token 提升額度。
4. 若整個 API 都連不上(FinMind 服務中斷),融資融券、三大法人可以改用
   `goodinfo-chip-scraper` skill 裡的官方 TWSE 端點(`T86`、`MI_MARGN`)作為備援,
   但**分點進出(券商分點買賣)目前沒有其他已驗證的免費替代來源**——goodinfo.tw
   雖然有類似頁面,但這個 skill 撰寫時沒有網路可以實際確認其網址格式與欄位,
   不建議在沒有驗證過的情況下貿然拼湊爬蟲網址,寧可等 FinMind 恢復,或人工到
   券商看盤軟體查詢。
