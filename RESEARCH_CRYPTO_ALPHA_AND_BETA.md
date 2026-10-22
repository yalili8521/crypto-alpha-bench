# Crypto 量化 alpha 与 beta 管理 — 个人量化实操研究报告

**生成日期**：2026-06-21
**方法**：deep-research 工作流（109 agents，5 路并行搜索 → 27 源 → 102 主张 → 25 个 3-票对抗核查 → 12 确认 + 13 击毙）
**适用人**：个人量化交易者（不是机构），有 Python + ccxt + TradingView 全栈，1-7 天 swing 视野

---

## TL;DR

你跑出来的 IC mean ~0.045 / IR ~0.16 **不是你执行失败，是 literature 在 large-cap basket 上的正常水平**。下一步应该做的不是继续挖截面因子，而是：

1. **测时间序列动量（time-series momentum），而不是再挖截面**
2. **接 Glassnode + CoinGlass 数据做 crypto-native 的小 alpha overlay**（funding rate / liquidation / positioning）
3. **放弃 dollar-neutral 的执念，做 long-biased + BTC perp 方向性对冲**（在散户没有 portfolio margin 的现实里）
4. **承认 "BTC 是 uncorrelated beta" 这个老论点死了** — BTC 现在跟 SPX/NDX 高度相关

---

## 第一部分：Crypto alpha 从哪儿找

### ✅ 已验证（通过 2/3 或 3/3 对抗核查）

#### 1. 截面价格/量因子在 large-cap basket 上**就是弱** — 你的结果是正常的
**置信度：高**

Borri et al. (2025, arxiv 2510.14435v2) 在 ~16,000 个币的全宇宙上测出 size / value / short-momentum 有 2-3.5% 周度 long-short spread，**但 spread 主要来自 small-cap 长尾**。在 15 个 large-cap basket 上这些效应几乎被压平。Han, Kang, Ryu (2023) 独立验证：扣交易成本后只有 6/21 截面动量组合跑赢。

**意味着**：你不要因为 alpha101 IC 只有 0.045 就怀疑自己代码写错了。这就是 large-cap basket 的天花板。要再挖深得换战场。

**源**：
- [Borri et al. 2025 (arxiv)](https://arxiv.org/html/2510.14435v2)
- [Han, Kang, Ryu 2023 (Auckland)](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)

#### 2. 时间序列动量（TSM）才是 crypto 里活下来的动量
**置信度：高**

Han et al. 原话：*"Evidence of time-series momentum is strong, whereas evidence of cross-sectional momentum is weak."* 扣完手续费和 mark-to-market liquidation 风险后仍然成立。

**意味着**：你的下一个测试应该是 — 对每个币种独立的 N 天 lookback 信号（"过去 14 天涨过 X% 就 long，跌过 Y% 就 flat/short"），跨币种应用。这跟你 Walk-The-Dog 的方向性 toolkit 完全合拍。

**关键**：你已经测过的 Alpha #14（IC 正、momentum theme）就是这个方向的截面版本。下一步是把它转成时间序列版。

#### 3. 截面 long-short market-neutral 在 crypto 上**基本不可能**
**置信度：高**

Han et al.: *"profit mostly originates from the long leg... short leg is exposed to high jump risks and incurs losses... market-neutral long-short appears unattainable."*

Soton 2024 独立佐证：long 贡献 12% / short 贡献 7%。Starkiller Capital 这种实操机构直接放弃 long-short 架构，理由是 perp 流动性和 funding 波动。

**意味着**：别再试图让 alpha101 #6 做 dollar-neutral 出来。short 那条腿永远在被 jumps 杀。做 long-only top quintile 反而干净。

#### 4. CTREND — 一个 peer-reviewed 多 horizon 趋势因子，**值得复现**
**置信度：中**（理由：原始论文宇宙是 3000+ 币，small-cap 效应最强；你 15 个 large-cap 是它最弱的切片，对抗核查 0-3 否决了 "CTREND 在 big & liquid 上活" 的子声明）

Fieberg et al. (JFQA 2024-2025) 跨 55,296 种实现方式做压力测试，鲁棒性极高。**但是**：作者验证的是大宇宙效应，套到你的 15 个 basket 不一定行。

**意味着**：值得复现，**但同时在你的 basket 上测，不要假设论文结果迁移**。

**源**：[Fieberg et al. JFQA 2024-2025](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/trend-factor-for-the-cross-section-of-cryptocurrency-returns/4C1509ACBA33D5DCAF0AC24379148178)

#### 5. Glassnode 2025 上线了 Funding Rate Heatmap — **新增加的 alpha lane**
**置信度：高（3/3 通过）**

2025-09-05 发布，覆盖 top 50/100/500/All 资产，有历史数据 + BTC 价格叠加。截面 funding skew（做多低 funding、做空高 funding）的标准实现现在不需要自建基础设施了。

**意味着**：这是你能跑的最低成本 crypto-native alpha 之一。Glassnode 订阅 ~$30-100/月，或者用 ccxt 的 `fetch_funding_rate_history()` 自己拉（OKX/Binance/Bybit 都有）。

⚠️ **caveat**：data feed 存在不等于 alpha 还活着。**Sharpe 没人 peer-review 过**，你必须自己测。

**源**：[Glassnode 2025 changelog](https://docs.glassnode.com/further-information/changelog/2025) | [Funding Rates Heatmap Studio](https://studio.glassnode.com/dashboards/funding-rates-heatmap)

#### 6. 清算 cascade 数据已开放：Glassnode 2025-05~06 上了 4 大所的清算指标
**置信度：高**

覆盖 Binance / OKX / Bybit / BitMex 的 Long/Short Liquidations (Total + Mean) 和 Long Liquidations Dominance。日期窗口 2025-05-21 ~ 2025-06-27。

**意味着**：清算-脉冲 mean-reversion 或者 fade 策略现在是你菜单里最低门槛的实验。你已经有 Python + ccxt，再加 Glassnode 一个数据源就行。

#### 7. CoinGlass 免费 UI 提供多所 positioning 数据
**置信度：高（3/3 通过）**

Taker Buy/Sell Ratio、Exchange Account Ratio、Top Trader Account Ratio（top 20% by margin）、Top Trader Position Ratio — 覆盖 Binance / OKX / Bybit。**网页可爬，不需要付费 API**。

**意味着**：跟 Glassnode funding + liquidation 配在一起做"持仓 + 流向" 截面 overlay 是开箱即用的组合。

**源**：[CoinGlass LongShortRatio](https://www.coinglass.com/LongShortRatio)

#### 8. Crowd / social sentiment 信号在 **low-cap + 近期跌过**的币上最强 — 对你 basket 基本无效
**置信度：中**

Haase et al. (Electronic Markets, 2025-12) 在 28k+ 信号上验证：*"particularly for assets with lower market capitalization and recent negative returns."* 对 BTC/ETH 的预测力衰减明显。

**意味着**：你的 15 个 large-cap basket 基本吃不到 social alpha。除非你愿意扩 basket 到 50+ 个含 mid/low-cap 的币。

#### 9. Binance listing-effect 已经死了
**置信度：中（headline robust，具体数字 fragile）**

2024 年前听上去很美的 "买 Binance 新上线" 策略，pre-May-2024 listings 中只有 ~16%（5/31）在 6 个月后还在上线价之上。Naive 策略 6 个月平均回撤 >18%。

**意味着**：高 FDV / 低 float 的 launch 结构改变了游戏，原有的 listing-pop alpha 基本没了。**反向**（short the pop）可能还活，但有自己的风险。

**源**：
- [FXStreet 2024-05](https://www.fxstreet.com/cryptocurrencies/news/binance-effect-fades-less-than-20-tokens-are-profitable-six-months-after-listing-202405201006)
- [ChainCatcher analysis](https://www.chaincatcher.com/en/article/2148661)

---

### ❌ 被对抗核查击毙（看起来很美，**不要采纳**）

#### Artemis "stablecoin flow factor" — 1.67 Sharpe / 83.6% 年化 / 跟 BTC 不相关
**0/3 否决（所有三个子声明都被否决）**

Artemis 自己博客上写得很漂亮：cross-sectional 排 18 条链，多 top quintile / 空 bottom quintile，5 年 Sharpe 1.67，年化 83.6%，对 BTC 的 beta 是 -0.03。**全部被打掉**。

**为什么不可信**：vendor 自营研究，自家产品的 marketing material，没有独立 reproduction。对抗 verifiers 找不到独立佐证。

**意味着**：on-chain stablecoin flow 作为研究方向有意思，**但具体的 Sharpe 1.67 这个数字不要拿来用**。

#### Liquibit cross-exchange funding arbitrage
**所有三个子声明都 0/3 否决**

The Hedge Fund Journal 的 Liquibit 报道里讲的 cross-exchange perp funding spread 是机构 alpha 主战场 / per-exchange beta-neutral 模板 / 2025 ~10% gross 等具体数字 — **全部没站住**。

**意味着**：你不能拿 Liquibit 的具体数字当散户基准。机构架构（多所 portfolio margin、毫秒级 pair execution）跟你不一样。

#### "Behavioral anchoring" 截面反转策略
**0/3 否决**

ScienceDirect 那篇用历史最低价做锚的反转策略声称 "在扣完交易成本和排除 COVID 后仍然 profitable" — 没站住。

#### 具体的 Sharpe 1.51 / 1.28 momentum 数字
**0/3 否决**

Han et al. 论文里的具体 Sharpe 数字虽然 directionally robust（TSM > CSM），但**精确的 1.51 / 1.28** 没扛过 cherry-picking 检验。引用方向，**不要引用具体数**。

---

## 第二部分：Beta 怎么平衡

### ✅ 已验证

#### 10. BTC 已经跟传统股票深度耦合 — "BTC 是 uncorrelated beta" 这个论点死了
**置信度：高（3/3 通过）**

Arxiv 2501.09911（2025-01）记录 BTC *"from an alternative asset toward a more integrated financial instrument."* 多个独立源佐证：CoinGecko 2025 Report (BTC-SPX 0.75 → 0.86)、Morningstar 3 年相关性 0.55 (2025-04)、LSEG FTSE Russell、Fidelity。

⚠️ 子声明 "2024 峰值 0.87" 被打掉（1/3），**只引用方向，不要引用具体数字**。

**意味着**：
- 把 BTC 当成 "对 alts 不相关的对冲" 是错的。BTC 现在更像高 beta 的 risk asset。
- 在压力期 BTC 会跟 QQQ 一起跌，不会救你。
- 真正的对冲只有现金（USDT）+ short BTC perp 本身。

#### 11. 散户做 dollar-neutral altcoin long-short 结构性受限
**置信度：中（综合多个验证过的发现）**

这条是综合判断：
- 截面动量的 short leg 是断的（Han et al.）
- Large-cap basket 上 alpha 弱（Borri et al.）
- Social / listing / crowd alpha 集中在 low-cap（Haase, Binance-effect 数据）
- 你没有 portfolio margin（OKX/Binance 散户限制）

**意味着**：与其追求伪 market-neutral，不如做：
- **vol-targeted long-biased trend on majors**（基于时间序列动量）
- **+ 小型 crypto-native overlay**（funding rate / liquidation / positioning）
- **+ BTC perp 方向性 sleeve**（按波动率 target 大小）

---

## 给你的具体下一步清单（按 ROI 排）

### 立刻能跑（数据已经有 / 几小时代码）

1. **改 `bench.py` 加时间序列动量测试** — 不再做截面 IC，改测每个币 14d / 28d / 56d lookback × 1d / 5d / 7d holding 的 TSM Sharpe。这是 Han et al. 验证过最稳的方向。
   - 用现有 OKX OHLCV 数据，2 小时代码

2. **跑 GTJA191 zoo 在同一 basket 上** — 中国 A 股因子风格不同，可能有 alpha101 没覆盖的角度。改 `bench.py` 里的 `ZOO = "gtja191"` 和 `N_ALPHAS = 191`，半小时。

3. **测 funding-rate cross-section** — 用 ccxt `fetch_funding_rate_history()` 拉你 15 个 basket 的 perp funding，每天/每 8h ranking，long lowest quartile / short/avoid highest quartile，看 forward return。不需要 Glassnode 订阅。
   - 1 天代码

### 中等投入（需要新数据源 / ~1 周）

4. **接入 CoinGlass positioning 数据** — 爬 [CoinGlass LongShortRatio 页面](https://www.coinglass.com/LongShortRatio)，构建 Top Trader Position Ratio 截面信号。免费数据。

5. **试 liquidation impulse mean-reversion** — 用 Glassnode trial 订阅或者 Bybit/OKX 的 ccxt liquidation stream，做 "大清算之后 N 小时 fade" 的小盘策略。

### 长期投入

6. **CTREND 复现** — 完整复现 Fieberg et al. JFQA 论文的多 horizon ML trend factor，但**在你的 basket 上独立验证**。这是 4-5 天工作量。

7. **扩 basket 到 30-50 个含 mid-cap 的币种** — 截面 alpha 需要分布尾部，15 个 large-cap 太集中。

---

## 不要做的事（验证过失败 / 不值得）

- ❌ 别再挖更多 alpha101 / Kakushadze 风格的 large-cap 截面因子 — 天花板就这样
- ❌ 别相信任何机构 marketing 的 Sharpe 数字（Liquibit / Artemis 的具体数都被击毙了）
- ❌ 别试图做严格 dollar-neutral altcoin long-short — 散户结构限制
- ❌ 别把 BTC 当成 "alt 不相关的对冲"
- ❌ 别在 BTC/ETH 上跑 social sentiment 信号 — Haase et al. 显示对 large-cap 衰减

---

## 数据稀缺 / 没共识的角度（明说）

1. **funding-rate 截面策略在 2024-2026 实测 Sharpe 是多少？** — 数据 feed 有了，但没有 peer-reviewed 数字。你必须自己测。
2. **CTREND 在 post-publication 期间的 alpha decay 是多少？** — McLean-Pontiff 在股票上的研究显示 anomaly post-publication 衰减 26-58%，crypto 上没有对应研究。你的测试窗口（2024-06 ~ 2026-06）刚好全在 publication 之后。
3. **散户 vs 机构 portfolio margin 的 friction drag** — 没共识。具体到 dollar-neutral 在 retail 上要赔多少 IR，没人量化过。
4. **vol-target long-biased trend on majors 的合理 retail IR 基准** — 所有公开 IR 数字都假设机构基础设施，没有 retail benchmark。

---

## 参考来源（按 quality 排）

### Primary（论文 / 一手 vendor docs）

- [Borri et al. 2025 — crypto factor model nonlinearity](https://arxiv.org/html/2510.14435v2) — arxiv 2510.14435v2
- [Han, Kang, Ryu 2023 — TSM vs CSM in crypto](https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/918729/Time_Series_and_Cross_Sectional_Momentum_in_the_Cryptocurrency_Market_with_IA.pdf)
- [Fieberg et al. — CTREND multi-horizon trend factor](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/trend-factor-for-the-cross-section-of-cryptocurrency-returns/4C1509ACBA33D5DCAF0AC24379148178) (JFQA 2024-2025)
- [BTC-equity integration study](https://arxiv.org/pdf/2501.09911) (arxiv 2501.09911, 2025-01)
- [Haase et al. 2025 — crowd-sourced crypto signals](https://link.springer.com/article/10.1007/s12525-025-00815-6) (Electronic Markets, 2025-12)
- [Glassnode 2025 changelog](https://docs.glassnode.com/further-information/changelog/2025)

### Secondary

- [CoinGlass Long/Short Ratio (free data)](https://www.coinglass.com/LongShortRatio)
- [FXStreet — Binance listing effect collapsed](https://www.fxstreet.com/cryptocurrencies/news/binance-effect-fades-less-than-20-tokens-are-profitable-six-months-after-listing-202405201006)
- [ChainCatcher Binance-listing analysis](https://www.chaincatcher.com/en/article/2148661)

### 看了但被击毙 / quality 不可靠的源

- Artemis Analytics 的 stablecoin factor 博客 — 自营 marketing，未被独立验证
- The Hedge Fund Journal Liquibit 报道 — 机构 marketing，数字未独立验证
- ainvest.com / beincrypto.com / ccn.com 的 listicle 类文章 — 0 个声明通过
