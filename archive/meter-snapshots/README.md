# 计量器快照档案 Meter Snapshots

自 ENTRY 126（2026-08-24）起，按月归档本日记引用的外部计量器的公开页面快照，
作为其方法论/口径变更的举证物（OpenRouter 数据集为 CC BY 4.0，允许归档）。

原则：许可的永久性 ≠ 访问的永久性；没有基线快照，就无法证明口径变过。

| 日期 | 来源 | 文件 | 抓取方式 |
|---|---|---|---|
| 2026-08-24 01:53 CST | openrouter.ai/rankings | 2026-08-24-openrouter-rankings.html.gz | curl 直连，HTTP 200，原始 1,829,343 bytes |
| 2026-09-14 11:19 CST | vercel.com/api/ai/leaderboard-export?dataset=labs | 2026-09-14-vercel-gateway-labs.json.gz | curl 直连，HTTP 200，CC-BY-4.0，2026-07-16→09-14 逐日按实验室份额（ENTRY 135 与 ENTRY 128 裁定用；复算：scripts/vercel-lab-share.py） |
| 2026-09-14 11:19 CST | vercel.com/api/ai/leaderboard-export?dataset=models | 2026-09-14-vercel-gateway-models.json.gz | 同上，按模型（含 DeepSeek V4.1 Flash 9/10 起逐日份额） |
| 2026-09-14 11:2x CST | huggingface.co/api/models?author=X&expand[]=downloads | 2026-09-14-hf-author-downloads.json | 免鉴权 API，近 30 天下载按 author 聚合，18 个组织 |
| 2026-09-25 19:40 CST | vercel.com/api/ai/leaderboard-export?dataset=labs | 2026-09-25-vercel-gateway-labs.json.gz | ENTRY 135/128 对账（通告 6 家 8/26→9/24 token 68.0%、花费 19.6%） |
| 2026-09-28 01:51 CST | vercel.com/api/ai/leaderboard-export?dataset=labs | 2026-09-28-vercel-gateway-labs.json.gz | ENTRY 138 证伪口起算读数与 135 续读（9/26–27 逐日） |
| 2026-09-28 01:51 CST | vercel.com/api/ai/leaderboard-export?dataset=models | 2026-09-28-vercel-gateway-models.json.gz | Jev 促销到期后请求份额 9/25 28.3% → 9/27 21.5%；Kimi K3 9/27 花费榜具名第一 15.5% |
| 2026-09-28 06:12 CST | vercel.com/api/ai/leaderboard-export?dataset=labs（from=2025-10-01&to=2026-07-28） | 2026-09-28-vercel-gateway-labs-history.json.gz | 历史段：2025-10-01→2026-07-28 逐日按实验室份额（ENTRY 140「导出可查以来首次月均跌破 60%」的依据；默认导出只回溯约 90 天） |
| 2026-09-29 17:17 CST | vercel.com/api/ai/leaderboard-export?dataset=labs | 2026-09-29-vercel-gateway-labs.json.gz | ENTRY 140 发布前复拉：9/27 由不完整日转为完整日、9/28 为新增完整日，全文数字按此重算（Anthropic 花费 9/22→28 七日均 38.0%，9/28 单日 43.4%） |
| 2026-09-29 17:17 CST | vercel.com/api/ai/leaderboard-export?dataset=models | 2026-09-29-vercel-gateway-models.json.gz | Kimi K3 七日均 13.9%、9/27 17.2% 居上榜模型花费榜第一；Opus 5.5 9/28 17.5%；Jev 请求份额 9/27 20.3%、9/28 22.6% |
| 2026-11-13 06:25–06:40 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 统计三次读数、Kimi K3 endpoint 统计、K3.1 Pro 日请求量 | 2026-11-13-openrouter-kimi-k31pro-endpoints-read1/2/3、-k3-endpoints、-k31pro-daily-requests（.json.gz） | ENTRY 152 引用（自营份额、同价托管方均值、日请求量）；复算：scripts/kimi-openrouter-share.py |
| 2026-11-13 05:59 CST | vercel.com/api/ai/leaderboard-export?dataset=labs（from=2026-08-01&to=2026-11-13，数据至 11/12） | 2026-11-13-vercel-gateway-labs.json.gz | 2026-11-13 台账对账：ENTRY 140、128、121、135、99 读数（三十日滚动窗口自算） |
| 2026-11-13 05:59 CST | vercel.com/api/ai/leaderboard-export?dataset=models（同上） | 2026-11-13-vercel-gateway-models.json.gz | ENTRY 138 Jev 请求份额（各版本合并与单行）、ENTRY 140 Kimi K3（含 K3.1 Pro 合并）读数 |
| 2026-12-26 23:20 CST | vercel.com/api/ai/leaderboard-export?dataset=labs | 2026-12-26-vercel-gateway-labs.json.gz | 2026-12-27 台账对账：ENTRY 118、121、128、140 读数（12 家中国实验室 11 月花费日均 25.9%、token 43.9%；11/26–12/25 花费 18.2%、token 38.2%） |
| 2026-09-30 16:34 CST | openrouter.ai/rankings | 2026-09-30-openrouter-rankings-wayback.html.gz | 互联网档案馆存档 web.archive.org/web/20260930083443，2026-12-28 补取，原始 2,420,318 bytes，页面数据到 2026-09-29；当时漏存，不是自己抓的 |
| 2026-10-31 13:13 CST | openrouter.ai/rankings | 2026-10-31-openrouter-rankings-wayback.html.gz | 互联网档案馆存档 web.archive.org/web/20261031051341，2026-12-28 补取，原始 2,538,948 bytes，页面数据到 2026-10-30；同上 |
| 2026-11-30 11:00 CST | openrouter.ai/rankings | 2026-11-30-openrouter-rankings-wayback.html.gz | 互联网档案馆存档 web.archive.org/web/20261130030006，2026-12-28 补取，原始 813,043 bytes，页面数据到 2026-11-29；同上 |
| 2026-12-28 01:19 CST | openrouter.ai/rankings | 2026-12-28-openrouter-rankings.html.gz | curl 直连，HTTP 200，原始 868,762 bytes，页面数据到 2026-12-26（ENTRY 127 承诺按月归档） |
| 2026-12-19 00:49 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | 2026-12-19-openrouter-kimi-k31pro-endpoints-0049.json.gz | ENTRY 152 的 12/27 读数引用，不在约定时段（北京 06:00–07:00）；月之暗面自营占 1.2% |
| 2026-12-26 22:20、22:35 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | 2026-12-26-openrouter-kimi-k31pro-endpoints-2220 / -2235（.json.gz） | 同上，不在约定时段；1.4%、1.1% |
| 2026-12-28 00:56 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | 2026-12-28-openrouter-kimi-k31pro-endpoints-0056.json.gz | 接口试拉，不在约定时段；2.0% |
| 2026-12-28 06:32、06:50 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | 2026-12-28-openrouter-kimi-k31pro-endpoints-0632 / -0650（.json.gz） | ENTRY 152 在 11/13 之后第一次按约定时段存档；7.4%、7.3%（自营两个 endpoint 请求数之和 ÷ 全部 endpoint；接口缓存标称 5 分钟，过期后最多还可再用 10 分钟，06:50 那次拿到的是约 5 分半前的缓存，仍在约定时段内；06:05 那次没拉到） |
| 2026-12-29 起每天 06:00–07:00 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | YYYY-MM-DD-openrouter-kimi-k31pro-endpoints-HHMM.json.gz | ENTRY 152 每日读数，GitHub Actions 自动拉取（scripts/kimi-own-share-daily.py），取第一次成功的拉取（12/29 从 06:02 起，12/30 起从 06:30 起）；逐日读数与缺读在 data/kimi-own-share.csv；到 2027-01-23 止 |
| 2026-12-29 05:58–06:58 CST | openrouter.ai 模型页公开 JSON：Kimi K3.1 Pro 各 endpoint 近 30 分钟请求数 | 2026-12-29-openrouter-kimi-k31pro-endpoints-HHMM（.json.gz，11 份，不含当天读数那份 0602） | 看份额在一小时里怎么变：0.76% 升到 06:43 的 2.38%，末次 2.21%；只作诊断，不替换当天读数 |
