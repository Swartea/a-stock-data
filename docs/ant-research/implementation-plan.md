# ANT 研究站调研与实施方案

**调研截至 2026 年 11 月 27 日（北京时间）。** 首版是面向中文读者的公开研究站。首页把行情、财务披露和持股事件放进同一条时间线，读者可以点开每个数字和事件对应的原始文件。先交付 IPO 档案、财务基线、核心人物持股记录和外部讨论导读。日线图按行情合同的展示范围启用。

## 已核实的 IPO 和持股事实

- **证券身份。** Anthropic, PBC 的 A 类普通股于 2026 年 11 月 19 日在 Nasdaq Global Select Market 开始交易，代码 `ANT`，发行人 CIK 为 `0002130357`，美元计价。发行价为 83 美元，Nasdaq 公布首笔开盘价为 111.50 美元。首页把两个价格分别标注，可计算相对发行价的回报。 [Nasdaq 上市公告](https://www.nasdaq.com/newsroom/anthropic-marks-ipo-at-nasdaq) · [SEC 8-K](https://www.sec.gov/Archives/edgar/data/2130357/000162828026075973/ant-20261119.htm)
- **钱付给谁。** 基础发行 980,000,000 股，其中公司发行 956,351,354 股，原股东出售 23,648,646 股。承销商全额行使 147,000,000 股超额配售权后，IPO 共 1,127,000,000 股，公司合计出售 1,103,351,354 股。同期另有 313,253,007 股 Class N 私募。卡片分别展示公司发行、原股东售股和同期私募。 [SEC 最终 424B4](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) · [Anthropic 交割公告](https://www.anthropic.com/news/ipo-close)
- **有逐人交易文件。** Dario Amodei 和 Daniela Amodei 的 Form 4 各披露 11 月 20 日向 IPO 承销商售出 3,378,378 股，每股披露价格 83 美元，各对应约 2.804 亿美元的申报成交额。两份文件于 11 月 23 日申报，且同表另有 11 月 19 日股权结算抵税记录。资金卡注明估算基础与费用、税项口径。 [Dario Form 4](https://www.sec.gov/Archives/edgar/data/2130357/000215794726000004/xslF345X06/form4-11232026_101129.xml) · [Daniela Form 4](https://www.sec.gov/Archives/edgar/data/2130357/000215812026000003/xslF345X06/form4-11232026_101148.xml)
- **还有五位招股书售股股东。** Tom Brown、Jack Clark、Jared Kaplan、Sam McCandlish、Christopher Olah 在最终招股书均列为各出售 3,378,378 股。七人的列示数量合计与交割公告中的原股东售股总量一致。前端为其呈现“IPO 招股书列示”和文件出处，逐人交易时间和价格以实际申报为依据。同一笔 IPO 售股的招股书和 Form 4 作为一条事件的多份证据。 [424B4，Principal and Selling Stockholders 售股表](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) · [Anthropic 交割公告](https://www.anthropic.com/news/ipo-close)
- **可售日历。** 最终招股书包含与季报发布日期挂钩的分批窗口、180/365 日相关条款及例外。逐条保存适用人群、股份类别、额度上限、触发条件和条款版本。触发日期未知时显示“待季报确认”。S-8 转售登记、解禁、拟售、成交在界面有各自的事件类型。 [424B4，Shares Eligible for Future Sale](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm) · [S-8 转售招股书](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074934/anthropicpbc-sx8resale.htm)

## 页面与数据来源

| 页面 | 首版体验 | 数据与更新 |
| --- | --- | --- |
| `/` 总览 | 证券身份、IPO 价、挂牌以来日 K、发行价参考线、最新披露、下一可售窗口和数据状态。按纽约交易日标图，文件披露可查看北京时间。 | Nasdaq 官方上市公告和交易日历。公开行情用获得展示许可的 EOD 数据源，每个实际交易日收盘后采一轮，次日复核迟到或修订数据。 |
| `/financials` 财务 | 选季度或年度，查看收入、经营损益、算力与基础设施费用、股权薪酬、经营现金流、资本支出、现金和短期投资。展开 GAAP 与非 GAAP 对账、计算方法及原文。 | 首批来自最终 424B4，后续以 10-K、10-Q 和 8-K 财报附件为准。用 Company Facts 取适用的标准标签，表格、脚注和自定义项走文件定位及人工校核。 [SEC 数据 API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) |
| `/ownership` / `/ownership/:id` 持股交易 | 人物、角色及生效日期、交易/登记/可售筛选、成交数量及申报金额、直接或间接持有、交易后持股、脚注、修订标记。名单先覆盖招股书创始人、现任高管、董事及申报覆盖的大股东。 | 424B4 售股表、Form 3/4/5 及修订、Form 144、13D/G 受益持股变动和 S-8。按 SEC 的 CIK 与 accession 归并，透过脚注建立人和信托的关系。 |
| `/events` 事件 | IPO、财报、售股、拟售和解禁集中检索，支持事件发生日与披露日排序。每条都有“看原文”。 | SEC EDGAR 为披露主源，官方 IR 经核实后用于财报材料和确认日期。两个来源报道同一公司事件时保留各自发布时间。 [Anthropic EDGAR](https://www.sec.gov/edgar/browse/?CIK=0002130357) |
| `/community` 讨论 | 编辑按 IPO、财报、算力成本、治理等主题收录原帖入口，配写简短中文观点梳理。标出平台、样本时间窗和数量，读者能查看观点来源。 | 首版人工收录 HN 和 Reddit 的公开讨论链接，例如两条 IPO 讨论。Stocktwits 的 API、组件和数据展示按其许可接入。 [HN 讨论](https://news.ycombinator.com/item?id=50553843) · [Reddit 讨论](https://www.reddit.com/r/ClaudeAI/comments/1xzxxiq/anthropic_starts_trading_today_as_ant_as_a_claude/) · [Stocktwits 条款](https://stocktwits.com/about/legal/terms/) |

### 财务页如何做出差异

2026 年三季度财务样例可同屏显示收入 **169.56 亿美元**、算力与基础设施费用 **98.63 亿美元**（收入的约 **58%**）、GAAP 净亏损 **232.91 亿美元**，以及公司调整后经营利润 **24.63 亿美元**。附各指标对应表格及对账入口。把收入增速、算力费用占比、实际经营现金流和未来合同付款并列观察。按期间区分季度单季、累计、滚动十二个月和公司披露的年化收入。 [最终招股书，Quarterly Results of Operations、Non-GAAP Financial Measures](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)

同一招股书披露综合合同义务约 **9,009 亿美元**。承诺页按已开始租约、未开始租约、采购承诺、短期承诺及期后新增分项展示，保留有条件部分和付款年度。公司对无固定金额的部分另外估计为 **1,500 亿至 1,750 亿美元**。财报页为现金、短投、债务、已支付资本支出及未来承诺采用各自口径。自定义自由现金流口径为经营现金流减购置物业与设备的现金支出，现金支出用正值展示。累计转单季只在会计口径一致的连续区间做差，原报与重述都保留。 [最终招股书，Contractual Obligations、Cash Flows](https://www.sec.gov/Archives/edgar/data/2130357/000162828026074944/anthropicpbc-424b4.htm)

### 持股页的归类规则

| 证据 | 展示规则 |
| --- | --- |
| Form 4 的 `S` 行 | 已申报出售。结合股类、方向、直接/间接持有和脚注明确 IPO、公开市场、私下交易或场所未知。金额为披露股数 × 披露单价，价格缺失留空，加权价注明。 |
| Form 4 的 `F/M/G/A/J/D` 等 | 按税款或行权价支付、行权、赠与、授予、其他或交还发行人分别呈现。解析 Table I 与 Table II，并用脚注识别同一行权链及另有的 `S` 销售行。披露 10b5-1 时标记计划及可用日期。 |
| Form 144、13D/G、S-8、锁定条款 | 分别呈现拟售、受益持股报告、转售登记和可售资格。已申报出售合计只纳入有独立成交证据的数量。批次匹配依据实体、类别、数量、时间和文件，待复核匹配保留各自原始记录。 |
| Form 3/5、Form 4/A、合并申报 | Form 3 建立初始持股。Form 5 按实际交易性质处理。修订按所替换的行更新有效记录，其余原始行保留。共同申报、信托和受益人使用交易组和角色关系，集团汇总时消重。 |

主要事实保留交易日、SEC 接收时间、抓取时间、显示的股数/金额、完整脚注引用和来源链接。对同一笔 IPO 售股按证据链补强，公开页面只计一次。持股比例注明分母、股类和时间。人物卡使用文件确认的关系及行为描述。 [SEC Forms 3/4/5 指南](https://www.sec.gov/investor/alerts/forms-3-4-5.pdf) · [SEC Form 144](https://www.sec.gov/files/form144.pdf)

### 行情和社区授权

- **行情。** 本地研究优先验证 Alpaca 历史 `sip` 日线，或 Massive 股票个人方案允许的内部用途。IEX 是单一场所，使用时标明来源和成交量覆盖。公开版向 Massive Business 询价，另请 Databento 确认满足日线口径和外部展示的美国股票数据集。签约前核对 ANT、首日回补、交易时段、SIP 覆盖和公司行动。按数据源、数据类型和使用场景登记网站图表、缓存留存、导出、API 与衍生数据的权限及有效期。许可缺失或到期时公开行情接口返回 `unavailable`，页面提供官方行情入口及已披露的 IPO 事实，缓存随权限变更失效。尚无供应商授权和账号实测。 [Alpaca 行情 FAQ](https://docs.alpaca.markets/us/docs/market-data-faq) · [Massive 分发指南](https://massive.com/knowledge-base/article/how-can-i-redistribute-massives-market-data) · [Databento 授权说明](https://databento.com/blog/introduction-market-data-licensing) · [Nasdaq 美国行情政策](https://www.nasdaqtrader.com/content/AdministrationSupport/Policy/USEquitiesandOptionsDataPolicies.pdf)
- **社区。** Reddit 先人工链接，官方嵌入按发布用途核对条件，商业 API 或超出许可的用途需要单独协议。HN 官方 API 可用于候选来源评估，正文再分发单独核查。Stocktwits 先评估获准的组件或商业接入。首版社区卡只存原帖链接、平台、时间、编辑自写主题和观点，并维护发布/撤回状态。需要自动摘要时确认采集、留存、改写和模型处理权限，建立删除回传。抽样按来源和事件时间窗口，标题里的 ANT 要有 Anthropic 或 Nasdaq 语境。转帖按引用链接去重。观点计数给出采样范围与分母，传言标记出处并保持独立于财报和交易事实。 [Reddit 数据 API 条款](https://redditinc.com/policies/data-api-terms) · [Reddit 官方嵌入](https://support.reddithelp.com/hc/en-us/articles/360043033532-How-do-I-embed-a-Reddit-post-or-comment-in-an-article-or-other-publication) · [Hacker News 官方 API](https://github.com/HackerNews/API) · [Stocktwits 开发者](https://api.stocktwits.com/developers)

## 技术设计

**推荐栈**为 Python、FastAPI、Jinja2、轻量客户端图表、PostgreSQL，以及定时执行的 Python CLI。代码落在现有仓库的独立 `apps/ant/`，部署为站点进程和采集进程，初版共用数据库。历史数据和页面由同一数据模型支撑。现有工作台可参考 [行情研究服务](../../scripts/market_research.py) 的数据源状态、行情日期和降级界面。ANT 使用独立证券标识、美国交易日历与 SEC 数据源。

**写入链路**由定时任务查 SEC Submissions 和行情源。SEC 按发行人和申报人索引发现文件，并用当天索引和最近窗口补漏。单一用户的 SEC 调用上限为每秒 10 次，应用设置共享限速 2 次/秒，并处理 429/403、缓存与退避。每次拉取先保存原始文件、SHA-256 和抓取时间，再解析标准字段及脚注，检查金额、单位、计数和引用，最后在同一数据库事务提交可发布版本。错误保留最后成功数据并显示陈旧状态。读请求只读本地快照。 [SEC 开发者资源](https://www.sec.gov/about/developer-resources) · [SEC 数据访问](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

| 数据 | 主键和版本 |
| --- | --- |
| 证券与日线 | `instrument_id` 绑定 CIK、交易市场和股类。日线以 `instrument_id + session_date + provider + price_basis` 去重，保存 feed、时段、价格/量、源更新时点和版本。原始价格与拆股调整可切换。 |
| 披露与财务指标 | `filing.accession` 加原始附件与内容哈希。事实保存会计期间、单位、比例尺、口径、来源位置、来源版本及披露时间，同期重述保留旧值。非 GAAP、自定义事实、预计承诺均有明确类型。 |
| 人物关系、交易与可售规则 | 人物或实体 CIK 优先。申报交易行键为 `accession + table + row_number`，关联 `event_id`、修订关系和引用。持股保留招股书的基准日期及备考口径、Form 4 的交易后余额，分别记录直接与间接持有。交易日、视同执行日（如有）及接收时间分别入库。可售规则保存人群、股类、原文版本、交易日偏移及时间条件。 |
| 事件、社区摘要与同步状态 | 每条事件可关联多份披露。社区记录有来源链接、原帖发布时间、收录时间、样本窗、最后复查时间、审核状态及撤回时间。撤回条目从列表、主题统计与缓存中移除。每个采集管道有最近成功时间、游标、失败原因和版本。 |

公开 API 为 `/api/v1/overview`、`/api/v1/bars`、`/api/v1/financials`、`/api/v1/ownership`、`/api/v1/ownership/:id`、`/api/v1/events`、`/api/v1/community`。共享字段为 `status`、`as_of`、`source_url` 或多份 `evidence`、`last_success_at` 和 `reason`。状态区分可用、陈旧、来源暂不可用和确无记录。行情公开响应按合同单独启用。编辑采用受控 CLI 发布，公开接口全部只读。默认读者无需注册。

## 实施顺序、并行边界和验收

| 阶段 | 工作及验收 |
| --- | --- |
| 1. 固定证据与契约，约 1–2 个工作日 | 建迁移、来源引用契约、原始数据版本和样例。验收 424B4 基础发行对账、正式交割对账、两份 Form 4 售股及抵税、季度收入与现金流口径。 |
| 2. 三条并行实现，约 3–5 个工作日 | 三个 Codex worker 分别负责 SEC 采集与持股、行情与交易日历、读页面与社区策展。每个任务从固定的字段契约和 fixtures 起步。财务和持股解析完成后，首页接入真实读模型。 |
| 3. 集成与预上线，约 2–3 个工作日 | 核对修订、重跑幂等、故障降级、权限状态、移动端渲染和来源链接。行情合同确认可独立推进。公开版以 SEC 和讨论为可先上线的基线。 |

关键验收场景包括纽约夏令时切换、11 月 26 日休市和 11 月 27 日美东 13:00 早收盘、上市首日以及缺失成交数据。两份 Form 4 合计两行 `S`、6,756,756 股、申报价格计算金额 560,810,748 美元，以及三行 `F`、762,289 股抵税。招股书和 Form 4 同时入库也只计一次。重放相同 accession 保持事件数不变，修订后仍可查看历史。财报样例保留 GAAP 与非 GAAP 的原值及原文链接。模拟撤回社区条目后验证列表、计数、缓存同步更新。行情权限过期时验证页面与公开响应同时降级。 [Nasdaq 感恩节交易时段通知](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2026-69) · [Dario Form 4](https://www.sec.gov/Archives/edgar/data/2130357/000215794726000004/xslF345X06/form4-11232026_101129.xml) · [Daniela Form 4](https://www.sec.gov/Archives/edgar/data/2130357/000215812026000003/xslF345X06/form4-11232026_101148.xml)

当前采用中文、美国东部为市场时间、公开只读、人工社区策展及 EOD 行情作为首版假设。发布前需确定行情展示预算与可授权范围。站内发帖、用户账户、实时订阅、自动话题摘要和估值情景属于后续里程碑。
