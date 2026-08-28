## =============================================================================
## 台股「近一個月」籌碼變化抓取器 — 融資融券 + 分點進出(+ 三大法人)
##
## 資料來源:FinMind 開放 API (https://api.finmindtrade.com/api/v4/data)
##   - 三大法人買賣超: dataset = TaiwanStockInstitutionalInvestorsBuySell
##   - 融資融券:       dataset = TaiwanStockMarginPurchaseShortSale
##   - 分點進出:       dataset = TaiwanStockTradingDailyReport
##
## 選這個來源是因為三項資料可以用同一套 API 規則(dataset + data_id + start_date +
## end_date)呼叫,不用像官方 TWSE 那樣為每種報表拼不同網址;而且「分點進出」
## (各券商分點對單一股票的每日買賣)目前沒有其他免費、結構化、有官方文件可查的
## 資料源。
##
## ⚠️ 誠實聲明(務必閱讀,細節見 references/finmind_datasets.md)
## - 撰寫這個 skill 時, 沙盒環境的網路出口被 proxy 政策擋掉, 沒辦法直接呼叫
##   api.finmindtrade.com 做即時驗證。dataset 名稱、參數、欄位是透過網路搜尋
##   FinMind 官方文件與社群文章交叉比對整理出來的, 可信度不低, 但**第一次使用
##   務必開 debug = TRUE**, 確認真的有拿到資料、欄位名稱吻合。
## - TaiwanStockTradingDailyReport(分點進出)資料量大, 不確定一次查詢一整個月
##   區間是否穩定回傳完整資料。fetch_broker_branch() 會先嘗試整段區間一次查詢,
##   若回傳的交易日數明顯不足, 會自動改成逐日查詢再合併, 兩種情況都會在
##   debug = TRUE 時印出訊息, 方便確認實際行為。
## - 融資融券、三大法人若 FinMind 端失效, 可以改用 goodinfo-chip-scraper skill
##   裡的官方 TWSE 端點(T86、MI_MARGN)備援; 分點進出目前沒有已驗證的替代來源。
## =============================================================================

library(httr)
library(jsonlite)
library(dplyr)
library(purrr)
library(readr)
library(lubridate)

## -----------------------------------------------------------------------
## 基本設定
## -----------------------------------------------------------------------

FINMIND_BASE_URL <- "https://api.finmindtrade.com/api/v4/data"
REQUEST_DELAY_SEC <- 0.5   # FinMind 免費額度 300(無token)/600(有token) 次/小時, 保留禮貌延遲

## -----------------------------------------------------------------------
## 底層抓取函式
## -----------------------------------------------------------------------

#' 解析 token: 優先用傳入參數, 其次用環境變數 FINMIND_TOKEN
resolve_token <- function(token = NULL) {
  if (!is.null(token) && nzchar(token)) return(token)
  env_token <- Sys.getenv("FINMIND_TOKEN", unset = "")
  if (nzchar(env_token)) return(env_token)
  NULL
}

#' 呼叫 FinMind API 的單一 dataset, 回傳 data.frame(失敗回傳 NULL)
#'
#' @param dataset FinMind dataset 名稱
#' @param data_id 股票代號(部分 dataset 不需要, 例如全市場快照類, 這裡目前用不到)
#' @param start_date, end_date "YYYY-MM-DD" 字串或 Date
#' @param token 選填, 未提供則嘗試環境變數 FINMIND_TOKEN, 都沒有就用未登入額度
#' @param debug 是否印出偵錯訊息
#' @param max_retries 失敗重試次數(對 429/連線錯誤會遞增延遲重試)
fm_get <- function(dataset, data_id = NULL, start_date, end_date,
                    token = NULL, debug = FALSE, max_retries = 3) {
  query <- list(
    dataset = dataset,
    start_date = as.character(start_date),
    end_date = as.character(end_date)
  )
  if (!is.null(data_id)) query$data_id <- data_id

  resolved_token <- resolve_token(token)
  if (!is.null(resolved_token)) query$token <- resolved_token

  for (attempt in seq_len(max_retries)) {
    resp <- tryCatch(
      httr::GET(FINMIND_BASE_URL, query = query, httr::timeout(30)),
      error = function(e) e
    )

    if (inherits(resp, "response")) {
      status <- httr::status_code(resp)

      if (status == 200) {
        parsed <- tryCatch(
          jsonlite::fromJSON(httr::content(resp, "text", encoding = "UTF-8")),
          error = function(e) NULL
        )
        if (!is.null(parsed) && !is.null(parsed$data) && NROW(parsed$data) > 0) {
          if (debug) {
            message(sprintf("  [FinMind] %s data_id=%s %s~%s -> %d 筆",
                             dataset, ifelse(is.null(data_id), "ALL", data_id),
                             start_date, end_date, NROW(parsed$data)))
          }
          return(as.data.frame(parsed$data, stringsAsFactors = FALSE))
        }
        if (debug) {
          msg_field <- if (!is.null(parsed$msg)) parsed$msg else "(無 msg 欄位)"
          message(sprintf("  [FinMind] %s data_id=%s %s~%s -> 無資料, API 訊息: %s",
                           dataset, ifelse(is.null(data_id), "ALL", data_id),
                           start_date, end_date, msg_field))
        }
        return(NULL)
      } else if (status == 429) {
        if (debug) message(sprintf("  [FinMind] 429 頻率限制, 第 %d 次重試前等待...", attempt))
        Sys.sleep(5 * attempt)
      } else {
        if (debug) message(sprintf("  [FinMind] HTTP %d, 第 %d 次重試中...", status, attempt))
        Sys.sleep(1 * attempt)
      }
    } else {
      if (debug) message(sprintf("  [FinMind] 連線失敗, 第 %d 次重試中...", attempt))
      Sys.sleep(1 * attempt)
    }
  }

  warning(sprintf("FinMind API 呼叫失敗: dataset=%s, data_id=%s, %s~%s",
                   dataset, ifelse(is.null(data_id), "ALL", data_id), start_date, end_date))
  NULL
}

#' 產生區間內的週一到週五(粗略排除週末, 國定假日仍會被 API 回傳無資料, 由呼叫端忽略)
business_days <- function(start_date, end_date) {
  all_days <- seq.Date(as.Date(start_date), as.Date(end_date), by = "day")
  all_days[lubridate::wday(all_days) %in% 2:6]
}

## -----------------------------------------------------------------------
## 三大法人買賣超
## -----------------------------------------------------------------------

fetch_institutional <- function(stock_id, start_date, end_date, token = NULL, debug = FALSE) {
  message(sprintf("抓取三大法人買賣超: %s ~ %s", start_date, end_date))
  Sys.sleep(REQUEST_DELAY_SEC)
  df <- fm_get("TaiwanStockInstitutionalInvestorsBuySell", data_id = stock_id,
               start_date = start_date, end_date = end_date, token = token, debug = debug)
  if (is.null(df) || nrow(df) == 0) {
    warning("三大法人買賣超: 沒有抓到資料")
    return(NULL)
  }
  df
}

## -----------------------------------------------------------------------
## 融資融券
## -----------------------------------------------------------------------

fetch_margin <- function(stock_id, start_date, end_date, token = NULL, debug = FALSE) {
  message(sprintf("抓取融資融券: %s ~ %s", start_date, end_date))
  Sys.sleep(REQUEST_DELAY_SEC)
  df <- fm_get("TaiwanStockMarginPurchaseShortSale", data_id = stock_id,
               start_date = start_date, end_date = end_date, token = token, debug = debug)
  if (is.null(df) || nrow(df) == 0) {
    warning("融資融券: 沒有抓到資料")
    return(NULL)
  }
  df
}

#' 摘要融資融券餘額在區間頭尾的變化
summarize_margin <- function(margin_df) {
  if (is.null(margin_df) || nrow(margin_df) == 0) {
    return(list(summary_text = "融資融券: 無資料可供摘要。", trend = NULL,
                margin_change = NA, short_change = NA))
  }

  df <- margin_df %>%
    mutate(
      date = as.character(date),
      MarginPurchaseTodayBalance = suppressWarnings(as.numeric(MarginPurchaseTodayBalance)),
      ShortSaleTodayBalance = suppressWarnings(as.numeric(ShortSaleTodayBalance))
    ) %>%
    arrange(date)

  if (nrow(df) < 2) {
    row1 <- df[1, ]
    return(list(
      summary_text = sprintf(
        "只有一筆資料(%s): 融資餘額 %s 股, 融券餘額 %s 股。至少需要兩個交易日才能算出區間變化。",
        row1$date, format(row1$MarginPurchaseTodayBalance, big.mark = ","),
        format(row1$ShortSaleTodayBalance, big.mark = ",")
      ),
      trend = df, margin_change = NA, short_change = NA
    ))
  }

  first_row <- df[1, ]
  last_row  <- df[nrow(df), ]

  margin_change <- last_row$MarginPurchaseTodayBalance - first_row$MarginPurchaseTodayBalance
  short_change  <- last_row$ShortSaleTodayBalance - first_row$ShortSaleTodayBalance

  direction <- function(x) if (x > 0) "增加" else if (x < 0) "減少" else "持平"

  summary_text <- sprintf(
    paste0(
      "比較區間: %s ~ %s\n",
      "融資餘額: %s 股 -> %s 股, %s %s 股(約 %.1f 張)\n",
      "融券餘額: %s 股 -> %s 股, %s %s 股(約 %.1f 張)"
    ),
    first_row$date, last_row$date,
    format(first_row$MarginPurchaseTodayBalance, big.mark = ","),
    format(last_row$MarginPurchaseTodayBalance, big.mark = ","),
    direction(margin_change), format(abs(margin_change), big.mark = ","), abs(margin_change) / 1000,
    format(first_row$ShortSaleTodayBalance, big.mark = ","),
    format(last_row$ShortSaleTodayBalance, big.mark = ","),
    direction(short_change), format(abs(short_change), big.mark = ","), abs(short_change) / 1000
  )

  list(summary_text = summary_text, trend = df, margin_change = margin_change, short_change = short_change)
}

## -----------------------------------------------------------------------
## 分點進出(券商分點每日買賣)
## -----------------------------------------------------------------------

#' 抓取指定股票在區間內的分點進出明細。
#' 先嘗試整段區間一次查詢; 若拿到的交易日數明顯少於預期(< 候選交易日的一半),
#' 視為這個大型 dataset 不支援一次拉一整段區間, 自動改成逐日查詢再合併。
fetch_broker_branch <- function(stock_id, start_date, end_date, token = NULL, debug = FALSE) {
  message(sprintf("抓取分點進出: %s ~ %s", start_date, end_date))
  Sys.sleep(REQUEST_DELAY_SEC)
  df <- fm_get("TaiwanStockTradingDailyReport", data_id = stock_id,
               start_date = start_date, end_date = end_date, token = token, debug = debug)

  candidate_days <- business_days(start_date, end_date)
  n_candidate <- length(candidate_days)
  n_got <- if (!is.null(df) && nrow(df) > 0) length(unique(df$date)) else 0

  if (n_got < max(1, floor(n_candidate * 0.5))) {
    if (debug) {
      message(sprintf("  一次查詢只拿到 %d/%d 個交易日的分點資料, 改成逐日查詢...",
                       n_got, n_candidate))
    }
    daily_results <- purrr::map(candidate_days, function(d) {
      Sys.sleep(REQUEST_DELAY_SEC)
      d_str <- format(d, "%Y-%m-%d")
      r <- fm_get("TaiwanStockTradingDailyReport", data_id = stock_id,
                  start_date = d_str, end_date = d_str, token = token, debug = FALSE)
      if (debug && (is.null(r) || nrow(r) == 0)) message(sprintf("  [%s] 無分點資料", d_str))
      r
    })
    daily_results <- purrr::compact(daily_results)
    if (length(daily_results) > 0) df <- dplyr::bind_rows(daily_results)
  }

  if (is.null(df) || nrow(df) == 0) {
    warning("分點進出: 整個期間都沒抓到資料, 請用 debug=TRUE 檢查是 dataset 名稱失效還是股票代號/日期範圍有問題")
    return(NULL)
  }
  df
}

#' 把逐日的分點進出明細彙總成「近一個月各分點累計買賣超排行」
#'
#' @param branch_df fetch_broker_branch() 的回傳值
#' @param top_n 買超/賣超各列出前幾名
summarize_branch_flow <- function(branch_df, top_n = 10) {
  if (is.null(branch_df) || nrow(branch_df) == 0) return(NULL)

  df <- branch_df %>%
    mutate(
      buy = suppressWarnings(as.numeric(buy)),
      sell = suppressWarnings(as.numeric(sell)),
      net = buy - sell
    )

  by_broker <- df %>%
    group_by(securities_trader_id, securities_trader) %>%
    summarise(
      買進股數 = sum(buy, na.rm = TRUE),
      賣出股數 = sum(sell, na.rm = TRUE),
      買賣超股數 = sum(net, na.rm = TRUE),
      買賣超張數 = round(sum(net, na.rm = TRUE) / 1000, 1),
      進出天數 = dplyr::n_distinct(date),
      淨買超天數 = sum(tapply(net, date, sum) > 0),
      .groups = "drop"
    ) %>%
    arrange(desc(買賣超股數))

  list(
    by_broker = by_broker,
    top_buy   = head(by_broker, top_n),
    top_sell  = by_broker %>% arrange(買賣超股數) %>% head(top_n)
  )
}

## -----------------------------------------------------------------------
## 主流程
## -----------------------------------------------------------------------

#' 產生單一股票「近一個月」的籌碼變化報告(FinMind 資料源)
#'
#' @param stock_id 股票代號, 例如 "2330"
#' @param months_back 要往回抓幾個月, 預設 1(近一個月)
#' @param out_dir 輸出資料夾
#' @param token 選填, FinMind API token; 未提供則嘗試環境變數 FINMIND_TOKEN
#' @param top_n 分點進出排行要列出前幾名(買超/賣超各自)
#' @param debug 是否印出偵錯訊息(第一次使用強烈建議開啟)
generate_monthly_chip_report <- function(stock_id, months_back = 1, out_dir = "output",
                                          token = NULL, top_n = 10, debug = FALSE) {
  if (!dir.exists(out_dir)) dir.create(out_dir, recursive = TRUE)

  end_date   <- Sys.Date()
  start_date <- end_date %m-% months(months_back)

  message(sprintf("開始抓取 %s 近 %d 個月(%s ~ %s)的籌碼資料(FinMind)...",
                   stock_id, months_back, start_date, end_date))

  inst   <- fetch_institutional(stock_id, start_date, end_date, token = token, debug = debug)
  margin <- fetch_margin(stock_id, start_date, end_date, token = token, debug = debug)
  branch <- fetch_broker_branch(stock_id, start_date, end_date, token = token, debug = debug)

  if (!is.null(inst))   readr::write_csv(inst,   file.path(out_dir, sprintf("%s_institutional.csv", stock_id)))
  if (!is.null(margin)) readr::write_csv(margin, file.path(out_dir, sprintf("%s_margin.csv", stock_id)))
  if (!is.null(branch)) readr::write_csv(branch, file.path(out_dir, sprintf("%s_branch_flow_raw.csv", stock_id)))

  margin_summary <- summarize_margin(margin)
  branch_summary <- summarize_branch_flow(branch, top_n = top_n)

  if (!is.null(branch_summary)) {
    readr::write_csv(branch_summary$by_broker,
                      file.path(out_dir, sprintf("%s_branch_flow_summary.csv", stock_id)))
  }

  inst_summary_text <- if (!is.null(inst)) {
    inst2 <- inst %>%
      mutate(buy = suppressWarnings(as.numeric(buy)), sell = suppressWarnings(as.numeric(sell)), net = buy - sell)
    by_type <- inst2 %>%
      group_by(name) %>%
      summarise(買賣超股數 = sum(net, na.rm = TRUE), .groups = "drop") %>%
      arrange(desc(買賣超股數))
    paste(sprintf("%s: %s 股(約 %.1f 張)", by_type$name,
                   format(by_type$買賣超股數, big.mark = ","), by_type$買賣超股數 / 1000),
          collapse = "\n")
  } else {
    "抓取失敗或無資料。"
  }

  branch_text <- if (!is.null(branch_summary)) {
    fmt_rows <- function(rows) {
      paste(sprintf("%s(%s): 買賣超 %.1f 張, %d 個交易日中有 %d 天為淨買超",
                     rows$securities_trader, rows$securities_trader_id,
                     rows$買賣超張數, rows$進出天數, rows$淨買超天數),
            collapse = "\n")
    }
    paste(
      "【近一個月累計買超前幾名分點】", fmt_rows(branch_summary$top_buy), "",
      "【近一個月累計賣超前幾名分點】", fmt_rows(branch_summary$top_sell),
      sep = "\n"
    )
  } else {
    "抓取失敗或無資料。"
  }

  report_lines <- c(
    sprintf("===== %s 近 %d 個月籌碼變化報告(FinMind, 產生時間: %s) =====",
            stock_id, months_back, format(Sys.time(), "%Y-%m-%d %H:%M")),
    sprintf("資料期間: %s ~ %s", start_date, end_date),
    "",
    "【三大法人買賣超】",
    inst_summary_text,
    "",
    "【融資融券】",
    margin_summary$summary_text,
    "",
    "【分點進出】",
    branch_text,
    "",
    "【提醒】",
    "- 分點進出只反映「哪個券商分點的下單量」, 不代表背後一定是特定主力或法人,",
    "  同一分點也可能是多位不同客戶單量的合併結果, 解讀時建議搭配三大法人與",
    "  融資融券變化一起看, 不要單獨依賴分點排名做交易決策。",
    "- 融資融券餘額變化沒有絕對方向性: 融資餘額增加通常代表散戶/中實戶加碼,",
    "  但也伴隨較高的斷頭風險; 融券餘額減少可能是回補(偏多訊號)也可能只是",
    "  借券管道轉移, 建議對照股價走勢一起判讀。"
  )

  report_text <- paste(report_lines, collapse = "\n")
  writeLines(report_text, file.path(out_dir, sprintf("%s_monthly_chip_report.txt", stock_id)))
  cat(report_text, "\n")

  invisible(list(
    stock_id = stock_id,
    institutional = inst,
    margin = margin,
    margin_summary = margin_summary,
    branch_flow_raw = branch,
    branch_flow_summary = branch_summary,
    report_text = report_text
  ))
}

## -----------------------------------------------------------------------
## 使用範例
## -----------------------------------------------------------------------
## source("fetch_monthly_chip.R")
##
## # 第一次使用: 開 debug, 確認三個 dataset 都真的有抓到資料
## result <- generate_monthly_chip_report("2330", months_back = 1, debug = TRUE)
##
## # 有 FinMind token 可以帶進去提升額度(或設環境變數 FINMIND_TOKEN)
## result <- generate_monthly_chip_report("2330", months_back = 1, token = "xxx")
##
## # 確認沒問題後可以關掉 debug, 並改看多支股票
## for (id in c("2330", "2603", "3037")) {
##   generate_monthly_chip_report(id, months_back = 1)
## }
