# cl_oop · 面向对象的缠论实现

依据《教你炒股票》108 课，从K线开始逐层重新实现缠论。每一步交付四样东西：**代码、标注课次的单元测试、文档、可视化（静态图 + 算法回放页面）**。

现有的 `chan_engine_v2.py`、`chan_v3.py`、策略和交易脚本一个都没改；本项目是 clfree 下一个独立的目录，包名 `chanlun_oop`。

## 进度

| 步骤 | 内容 | 状态 | 文档 |
|---|---|---|---|
| 分析 | 实现链路、需约定之处、级别问题、现有实现诊断 | ✅ | [docs/00_缠论实现系统分析.md](docs/00_缠论实现系统分析.md) |
| 架构 | 分层、领域模型、处理组件、增量模型、测试策略 | ✅ | [docs/01_面向对象架构设计.md](docs/01_面向对象架构设计.md) |
| Step 1 | 数据层 + K线 + 包含处理 | ✅ 22 项测试 | [docs/step01_K线与包含处理.md](docs/step01_K线与包含处理.md) |
| Step 2 | 分型 | ✅ 14 项测试 | [docs/step02_分型.md](docs/step02_分型.md) |
| Step 3 | 笔（旧笔 / 新笔、两个边角情形、可证明的确认、L91 笔状态；可以指定从哪根K线开始划分，L78 第8段） | ✅ 27 项测试 | [docs/step03_笔.md](docs/step03_笔.md) |
| Step 4 | 线段（特征序列、两种情况；标准模式——按原文 L79、L81 的例题：分型成立即结束、新的一段出生就是三笔；旧做法的暂定 / 推翻 / 固定可切换；可证明的确认） | ✅ 30 项测试 | [docs/step04_线段.md](docs/step04_线段.md) |
| Step 5 | 中枢（三段重叠、Z 走势段、第三类买卖点、L61 至少 5 段、两个中枢之间必须有连接（L54 第11段，2026-11-24）、按结合律改组让进入中枢的走势在转折点结束（L99 第5–6段，结论不变，2026-11-25）、划分起点是选定的转折点时起点出发的第一段是进入段（L23 答疑25，2026-11-30）、没有离开段的中枢之后第五段是进入段，下一个中枢从第六段找（L23 答疑25，2026-11-30）、可证明的确认） | ✅ 32 项测试 | [docs/step05_中枢.md](docs/step05_中枢.md) |
| Step 6 | 走势类型（标准分解：上涨 / 下跌 / 盘整、中枢组即扩张、L29 最后一个中枢的扩张，与之对称的趋势开头的扩张（L21 第4段，2026-11-25），两者的"离开"包括形成中枢的第三段越出区间、下一段不回来（L20 第9段、L54 第11段，2026-11-25）、中枢的确立优先于极值、盘整之间的分界点不倒挂（2007-05-21 答疑4，2026-11-25）、分解时中枢可以从转折点起换组合，撞上后一个扩张的中枢就当成一个（L99 第5段、L20 走势级别延续定理二，Step 5 的中枢与第三类买卖点不变，2026-11-30）、可证明的确认）；单图递归可选 | ✅ 32 项测试 | [docs/step06_走势类型.md](docs/step06_走势类型.md) |
| Step 7 | 背驰（中枢的离开 c 对同向的进入 b；趋势背驰 L37 的三个条件、盘整背驰；还没创新高 / 背驰段 / 不成立的当下跟踪；区间套的线段层、笔层；回到中枢 / 扩张 / 延伸的结局） | ✅ 21 项测试 | [docs/step07_背驰.md](docs/step07_背驰.md) |
| Step 8 | 一二三类买卖点（第一类 = 趋势背驰点、第二类 = 转折后第一次回试（依据一买或小转大）、第三类；盘整背驰点单列；候选 / 成立 / 确认 / 失效的当下跟踪，每个点带四个时刻；位置、序号与结局） | ✅ 25 项测试 | [docs/step08_买卖点.md](docs/step08_买卖点.md) |
| Step 9 | 级别递归（L63 第5段：只在 1 分钟K线上画笔、线段，1 分钟走势类型连成 5 分钟级别的次级别走势，三个重叠成 5 分钟中枢，再往上 30 分钟、日线……；各级的中枢、走势类型、背驰、买卖点用同一套组件，力度看对应周期的 MACD）与区间套（各级 c 的终点落在同一个极值上）；按中枢划分（L18 第9段，2026-11-24）：每段次级别走势都是一个下一级走势类型，至少含一个下一级中枢、不含更大的；中枢组（扩张的盘整、9 段中枢）整个按中枢分组，组与组首尾相接、每组恰好一个中枢，连接最少、转折点尽量是高低点（L54 第11、18–20段，L33 第2段，2026-11-25），凑不成的零头是次级别以下的连接、不算一段走势（L54 第18段的 g0d1），每个下一级中枢都在某一段里成立（L99 第6段）；连接尽量少：相邻两块的分界点在 Step 6 的范围里挑，中枢组从连接段开始的一组也可以跳过连接段数中枢（L54 第13–16段两种分解，2026-11-26）；挪分界点不能并出含整个 9 段震荡、或方向与两个依次同向的中枢相反的走势（L43 第11段、L18 第7段，2026-11-28）；数据起点对各级划分的影响（实测）与从显著高低点开始划分（L78 第8段，2026-11-28）；划分起点也可以给开始日期，从那天的最高点或最低点开始，换结束日期起点不变（L78 第8段，2026-12-01）；中枢组分组时中枢可以从转折点起组合（L99 第5段 a+b+c+d+e+（f+g+h），2026-11-28）；中枢组整个分不成一串时，在只能是连接的那段（Step 5 的连接段）处断开、前后各自分组（L18 第16段、L54 第11段，2026-11-29）；与前一个中枢扩张的中枢可以从前面的连接段起组合，那三段须是下一级同一个中枢组分出的组（L54 第11段括注，2026-11-29）；各块的分界点一起挑（一次动态规划，确认用回溯合并；L17 走势分解定理一、L35 第7–8段，2026-11-29）；趋势首尾同为顶（底）、不拆就要留连接时，在两个中枢之间、整段真正的极值处拆开（与 Step 6 规则 3c 对称，2007-05-21 答疑4，2026-11-30）；划分起点是选定的转折点时，起点出发的第一段是进入段：起点那一组按方向对的找法数中枢，进入段可以是几段低部回拉，也可以是括弧外的 g0d1（L23 答疑25、L54 第13–20段，2026-11-30）；每段次级别走势不倒挂，从底出发终于更高的顶、从顶出发终于更低的底（2026-11-25）；分组、分界都按 Step 6 的分解用中枢（从转折点起换组合、与后一个扩张的中枢合成一个，2026-11-30）；多周期联立保留为对照 | ✅ 36 项测试（对照 17 项） | [docs/step09_级别递归与区间套.md](docs/step09_级别递归与区间套.md)（对照：[多周期联立](docs/step09_对照_多周期联立.md)） |
| Step 10 | 独立的回测器（第 k 根收盘下单、第 k+1 根开盘成交；一手、费用、滑点、T+1、涨跌停、除权自动复权）、策略接口、原文的操作程式（入场一买 / 二买 / 第一个中枢的三买 / 次级别介入 / 盘买 / 区间套，出场 E1–E4：不能新高或盘整背驰、背驰先卖一半、二卖三卖、依据没有了；L38 同级别分解程式），默认跑在递归出的级别上（`B3@5分钟`），26 只股票对随机入场的统计；交互图表另做 | ✅ 29 项测试 | [docs/step10_回测.md](docs/step10_回测.md) |
| Step 11 | 同级别分解（L38：中枢恰好三段不延伸、允许盘整+盘整；分在背驰、盘整背驰、不创新高处，力度不弱看回头，扩张就分开；当下的结束暂定、被越过就推翻、可证明的确认）；L38 第8段、L39 第5段的程式在走势类型上跑，对照次级别走势为单位的近似与随机入场；在递归出的级别上 | ✅ 17 项测试 | [docs/step11_同级别分解.md](docs/step11_同级别分解.md) |

专题：拿原文的一段话，在已经实现的结构上落实、标到图上、用真实数据检验。

| 专题 | 内容 | 状态 | 文档 |
|---|---|---|---|
| 专题 1 | L25 第7段：标准的两个中枢的上涨在 MACD 上的形态；入场点（二买、第一个中枢的三买）与 c 段背驰出场（一卖），下跌结束的一买；MACD(12,26,9) 与一段的力度 | ✅ 14 项测试 | [docs/topic01_L25_两个中枢的上涨与入场点.md](docs/topic01_L25_两个中枢的上涨与入场点.md) |
| 专题 2 | L25 的入场点在递归出的 30 分钟级别上写成交易程式（`L25Program`：二买 / 第一个中枢的三买入场，离点位不远、同一依据只做一次；X0 收盘跌回 ZG、E1 只看入场后第一段、区间套与 30 分钟背驰出场、回拉不回 B 就回补）；98 只股票 2019 年以来的 1 分钟数据（tushare 官方前复权）回测，对随机入场与买入持有 | ✅ 12 项测试 | [docs/topic02_L25_30分钟策略.md](docs/topic02_L25_30分钟策略.md) |

工具：

| 工具 | 内容 | 状态 | 文档 |
|---|---|---|---|
| 多级别K线图服务 | 仿 ESChartService4：一张 1 分钟K线上叠各级别的走势（颜色同 ESChartService4 的五层线段）、目标级别的中枢框（含次级别、次次级别）和买卖点，MA5、成交量、MACD（可换成目标级别周期的）；URL 参数同 server4（`/cl?code=&date=&freq=&target=&current=`），端口 5004；页面上切换目标级别不重算；本地长数据、本地数据、tushare 三选一；`seg=` 选线段的划分（标准模式 / 不并第三元素 / 旧做法 / chan_v3），线段终点不是段内极值时把段内的最高、最低点画成小菱形；`start=` 划分从哪里开始（开始日期 YYYYMMDD：从那天的最高点或最低点开始，换结束日期起点不变，2026-12-01；默认 ext：数据前 1/4 的最高点、最低点里此后一直没被越过的那个（都没被越过取先出现的，都被越过取更久才被越过的），L78 第8段；first：从第一根） | ✅ 16 项测试 | [docs/viz_多级别K线图服务.md](docs/viz_多级别K线图服务.md) |

## 快速开始

在 clfree 目录下（用你平时的 czsc 环境，Python 3.8+，pandas 1.1+；画图要 matplotlib）：

```bash
cd cl_oop

# 测试（不依赖 pytest；有 pytest 也可以 python -m pytest -q tests）
python tests/test_step01_kline.py
python tests/test_step02_fractal.py
python tests/test_step03_stroke.py
python tests/test_step04_segment.py
python tests/test_step05_pivot.py
python tests/test_step06_trend.py
python tests/test_step07_divergence.py
python tests/test_step08_bsp.py
python tests/test_step09_recursive.py                     # 级别递归与区间套（真实数据的几项要 cl_testdata）
python tests/test_step09_multilevel.py                    # 对照：多周期联立
python tests/test_step10_backtest.py                      # 回测器与原文的操作程式（真实数据的几项要 cl_testdata）
python tests/test_step11_same_level.py                    # 同级别分解与在它上面的 L38、L39 程式（真实数据的几项要 cl_testdata）
python tests/test_replay_server.py                        # 回放页面的本地服务
python tests/test_echarts_service.py                      # 多级别K线图服务（仿 ESChartService4）
python tests/test_topic_l25.py                            # 专题 1：MACD、两个中枢的趋势、入场点与背驰
python tests/test_topic02_l25_strategy.py                 # 专题 2：L25 程式的每条入场、出场规则，前复权，前缀一致

# 演示：打印处理过程、出图、生成回放页面
python examples/step01_kline_demo.py                      # 默认 002440.SZ 30 分钟，读 ../cl_testdata
python examples/step02_fractal_demo.py
python examples/step03_stroke_demo.py                     # --mode new 看新笔
python examples/step04_segment_demo.py                    # --upto 1079 看那一刻的"当下"
python examples/step05_pivot_demo.py                      # 默认 002440.SZ 5 分钟（30 分钟线只有 2 个中枢）
python examples/step06_trend_demo.py                      # 默认 688248.SH 5 分钟；--routes 另画两条级别路线的对照
python examples/step07_divergence_demo.py                 # 默认 600155.SH 5 分钟的趋势背驰段；--code 300418.SZ --pick small 看小级别的背驰
python examples/step08_bsp_demo.py                        # 默认 300308.SZ 5 分钟的一卖、二卖；--code 601318.SH --pick bottom 看一买、二买
python examples/step09_recursive_demo.py                  # 默认 300308.SZ：只在 1 分钟上画线段，递归出 5 分钟、30 分钟、日线级别；中枢组按中枢分组
python examples/step10_backtest_demo.py                   # 默认 300308.SZ：5 分钟级别第一个中枢的三买（B3@5分钟）与对照；--code 688800.SH --strategy SL@1分钟 看同级别分解程式
python examples/step11_same_level_demo.py                 # 默认 300308.SZ 5 分钟级别的同级别分解：与标准分解对照、#3 的 12 次推翻
python examples/topic_l25_demo.py                         # 专题 1：默认 300418.SZ 5 分钟；--code 600345.SH --kind B1 看下跌的一买
python examples/step10_backtest_demo.py --source long --warmup 120 --code 600188.SH --strategy L25@30分钟 --others B3@30分钟,L25-s@30分钟   # 专题 2（长数据）
python examples/step01_kline_demo.py --source tushare --code 002440.SZ --freq 30min   # 用 tushare 现取

# 多只股票统计 + 与 chan_v3 交叉核对
python examples/stats_step01_02.py --limit 30
python examples/stats_step03.py                           # 笔：旧笔 / 新笔、撤销、确认、L91 状态
python examples/stats_step04.py                           # 线段：两种情况、推翻、确认、与 chan_v3 对照
python examples/stats_step05.py                           # 中枢：第三类买卖点、前后关系、确认、与 chan_v3 对照
python examples/stats_step06.py                           # 走势类型：种类、中枢组、连接点、确认、两条级别路线、与 chan_v3 对照
python examples/stats_step07.py                           # 背驰：状态、结局（背驰-转折定理的检验）、区间套、转折点、与专题 1 和斜率力度对照
python examples/stats_step08.py                           # 买卖点：出现 / 成立 / 失效、lag 与代价、结局、成立后的涨跌、与专题 1 对照
python examples/stats_step09.py                           # 级别递归：各级的次级别走势、中枢、中枢组分出的组、滞后、区间套链；stats_step09_multi.py 是联立的对照
python examples/stats_step10.py                           # 回测：31 个程式 × 26 只股票，每笔交易对随机入场；--route multi 是联立的对照
python examples/stats_step11.py                           # 同级别分解：段数、结束的原因与推翻；SL / L38 / L39s / L39 × 3 个级别对随机入场
python examples/stats_topic_l25.py                        # 专题 1：趋势、二买三买、背驰的结局、认出的滞后与代价
python examples/stats_topic02.py                          # 专题 2：98 只股票 × 10 个程式（L25 与各项对照、Step 10 的 B3、买入持有），长数据，约 35 分钟

# 文档示意图（docs/img/step0*_*.png、topic_l25_schematic.png）
python examples/doc_figures.py
```

然后用浏览器打开 `docs/html/缠论算法回放.html`（双击即可，不需要网络），十二个标签页对应 Step 1–11 和专题 L25（Step 5–8 和专题用 5 分钟线的全部数据；Step 9 用全部 1 分钟数据，只在 1 分钟上画线段、往上递归出各级别；Step 10 在同样递归出的级别上回测一个程式；Step 11 是其中 5 分钟级别的同级别分解）。002440 的 5 分钟线上没有趋势（9 个中枢一组扩张），Step 6 的例子看 `docs/html/缠论算法回放_688248SH_30min.html#step6`，Step 7 的趋势背驰段看 `docs/html/缠论算法回放_600155SH_30min.html#step7`，Step 8 的一卖、二卖看 `docs/html/缠论算法回放_300308SZ_30min.html#step8`，Step 9 的级别递归（到日线级别都有中枢）看 `docs/html/缠论算法回放_300418SZ_30min.html#step9`，专题的例子看 `docs/html/缠论算法回放_300418SZ_30min.html#l25`。Step 10 每页放一个程式：002440 第一个中枢的三买（B3@5分钟）、300308 走势类型上的同级别分解程式（L38@5分钟）、300418 三买（B3@5分钟）、600155 区间套（NEST@5分钟）、688248 次级别介入（B3N@30分钟）。Step 11 的趋势（两个不延伸的中枢、当下十几次被推翻）看 `docs/html/缠论算法回放_300308SZ_30min.html#step11`。专题 2 的程式（L25@30分钟，长数据 2019-01 至 2022-08）看 `docs/html/缠论算法回放_600188SH_L25.html#step10`。

### 回放页面：换股票、换周期

回放页面是一份"录像"：脚本把引擎逐根处理K线的每一步记下来，写进一个 HTML 文件；浏览器里只是播放（上一步、下一步、自动播放、跳到下一次变化），不取数、也不计算。换股票、换周期或者看最新的数据，重新生成一次就行，半分钟上下（Step 9 要把 1 分钟数据逐根递归一遍，Step 10 再跑一遍回测；`--ml-freqs ''` 不生成 Step 9–11，几秒钟）：

```bash
python examples/build_replay.py --code 600036.SH --name 招商银行          # 本地数据：cl_testdata 里有的股票
python examples/build_replay.py --code 600519.SH --source tushare        # 任意 A 股：用 tushare 现取
python examples/build_replay.py --code 600036.SH --start 2026-09-01 --end 2026-09-30   # 按日期选 Step 1–3 的窗口
python examples/build_replay.py --code 600036.SH --freq 5min --piv-freq 1min           # 换周期
python examples/build_replay.py --code 300308.SZ --ml-start 2025-12-01 --ml-end 2026-01-31   # 指定 Step 9 的窗口
python examples/build_replay.py --code 300308.SZ --bt L38@5分钟          # Step 10 重放哪个程式（默认 B3@5分钟，'' 不生成）
python examples/build_replay.py -h                                       # 全部参数
```

- 输出到 `docs/html/缠论算法回放_<代码>_<周期>.html`，不覆盖文档用的那一份（002440 30 分钟）；`--out` 可以另指。
- 窗口参数（`--start` / `--end`、`--seg-start` / `--seg-end`、`--piv-start` / `--piv-end`、`--ml-start` / `--ml-end`）可以写原始K线序号、负数（从最后一根往前数）或日期。不给时取最近的一段：Step 1–3 取 171 根，Step 4（线段）取 1051 根，Step 5（中枢）、Step 6（走势类型）、Step 7（背驰）、Step 8（买卖点）取 `--piv-freq` 周期的全部数据；Step 9（级别递归）取全部 1 分钟数据（`--ml-freqs` 的第一个周期是最基本的图，只在它上面画线段）；Step 10（回测）用全部 1 分钟数据，`--bt` 选程式（`B3@5分钟`、`B3+x@30分钟`、`NEST@5分钟`、`SL@1分钟`、`L38@5分钟`、`L39@5分钟`……，写 `5min` 也认）；Step 11（同级别分解）用 Step 9 递归出的 5 分钟级别。
- 各步的演示脚本（`examples/step0*_demo.py --code ...`）最后也会按同样的规则生成这只股票的回放页面。

### 在页面里直接输入代码（本地服务）

```bash
python examples/replay_server.py                         # 自动打开 http://127.0.0.1:8765/
python examples/replay_server.py --code 600036.SH        # 打开时直接显示这只股票
python examples/replay_server.py --port 9000 --no-browser
```

页面顶部多一个查询栏：输入代码（600036、600036.SH、sh600036 都行，下拉列表里是本地有数据的股票），选数据源（本地 / tushare）和周期，点"生成"，换成这只股票的回放，停在原来的标签页。生成 Step 9–11 要半分钟上下，"Step 9 递归""Step 10 程式"选"不生成"就只要几秒。"更多设置"里可以指定各页的窗口（序号、负数或日期）、旧笔 / 新笔、取数范围。

- 只用 Python 标准库，不用另装东西；只监听本机，按 Ctrl+C 退出。
- 同样的参数算过一次就缓存：本地数据不过期，tushare 的结果 10 分钟后过期，勾选"重新取数"立即重算。
- 回放数据也可以直接取 JSON：`http://127.0.0.1:8765/api/replay?code=600036.SH`（参数与页面相同）。

```python
from chanlun_oop import ChanAnalyzer, ChanConfig
from chanlun_oop.data import LocalCsvSource, TushareSource

df = LocalCsvSource().get_bars('002440.SZ', '30min')          # 或 TushareSource().get_bars('002440.SZ', 'D')
an = ChanAnalyzer.from_dataframe(df, ChanConfig(), symbol='002440.SZ', freq='30min')
an.merged_bars, an.fractals, an.strokes, an.stroke_state, an.segments, an.summary()
[s.explain() for s in an.strokes[-3:]]                         # 向上笔 #130：底分型 11.47 → 顶分型 13.78 …，已结束
[s for s in an.strokes if s.is_confirmed]                      # 已确认的笔（可证明不会再变），回测用
[s.explain() for s in an.segments[-3:]]                        # 向下线段 #10：14.22 → 11.06，11 笔，已结束，第一种情况；起点不是段内极值…
[s for s in an.segments if s.is_confirmed]                     # 已确认的线段，回测用
[p.explain() for p in an.pivots]                               # 30分钟中枢 #0（下上下）：线段 #0–#4，区间 [ZD, ZG] = [6.76, 7.37]…
[p.third for p in an.pivots if p.third and p.third.is_confirmed]   # 已确认的第三类买卖点，回测在 p.confirmed_at 之后用
an.pivots[-1].pending()                                        # 最后一个中枢离结束还差什么
[x.explain() for x in an.decomposition()]                      # 标准分解：走势类型与中枢组（扩张）
[t for t in an.trend_types if t.is_confirmed]                  # 已确认的走势类型，回测在 t.confirmed_at 之后用
an.levels(3)                                                   # 单图递归（可选）：本图的走势类型当作次级别走势，往上找中枢
[r.last.explain() for r in an.divergences if r.was_candidate]  # 出现过背驰段的离开：c 对 b、趋势 / 盘整、三样力度
an.divergence                                                  # 当下最后一个中枢的离开（种类、状态、区间套）
[p.explain() for p in an.bsps if p.was_ended]                  # 成立过的买卖点：一二三类、盘整背驰点，点位、依据、位置、状态、四个时刻、结局
[p for p in an.live_bsps if p.kind.cls == 3]                   # 当下仍有效的第三类买卖点；回测在 p.ended_at（成立）之后用

an = ChanAnalyzer(ChanConfig(stroke_mode='new'))               # 实盘 / 回测：逐根喂
an.on('stroke', lambda a, e: print(e.explain()))               # 新笔、延伸、撤销
an.on('stroke_state', lambda a, t: print('笔状态', t.frm, '→', t.to))
an.on('segment', lambda a, e: print(e.explain()))              # 线段结束、推翻、确认……
an.on('pivot', lambda a, e: print(e.explain()))                # 中枢成立、延伸、离开、第三类买卖点、确认……
an.on('trend_type', lambda a, e: print(e.explain()))           # 走势类型成立、变为趋势、结束、并入中枢组、确认……
an.on('divergence', lambda a, e: print(e.text))                # 开始比较、进入背驰段、不成立、改为趋势背驰、区间套、结局……
an.on('bsp', lambda a, e: print(e.text))                       # 买卖点出现、移动、成立、确认、失效、撤销、改类、结局……
an.feed({'time': t, 'open': o, 'high': h, 'low': l, 'close': c, 'volume': v})

# Step 9：级别递归（只在 1 分钟K线上画线段，往上递归出 5 分钟、30 分钟、日线级别）
from chanlun_oop import RecursiveAnalyzer
df1 = LocalCsvSource().get_bars('300308.SZ', '1min')
ra = RecursiveAnalyzer.from_dataframe(df1, depth=4, symbol='300308.SZ')
ra['5分钟'].segments                                            # 5 分钟级别的次级别走势（1 分钟走势类型的连接；ra['5min'] 也认）
ra['30分钟'].pivots, ra['30分钟'].bsps                          # 各级的中枢、走势类型、背驰、买卖点，接口同 ChanAnalyzer
ra.nest()                                                      # 当下的区间套（L27 第5段）
print(ra.describe_now())                                       # 当下各级的状态
# 对照：多周期联立 MultiLevelAnalyzer（每个周期一个 ChanAnalyzer），见 docs/step09_对照_多周期联立.md

# Step 10：回测（第 k 根收盘下单、第 k+1 根开盘成交；A 股规则；默认在递归出的级别上）
from chanlun_oop.backtest import Backtester, ChanProgram, SameLevelProgram, BuyAndHold
run = Backtester(df1, [ChanProgram('5分钟', 'B3'), ChanProgram('5分钟', 'B3', nested_exit=True), SameLevelProgram('1分钟'), BuyAndHold()],
                 ('1min',), symbol='300308.SZ', trade_from='2025-03-18').run()   # route='multi' 是联立的对照
run['B3@5分钟'].metrics(run)                                    # 总收益、回撤、笔数、胜率、每笔、持仓时间、基准
print(run['B3+x@5分钟'].report(run))                            # 每笔交易的买卖时刻、价格、理由（引用原文）

# Step 11：同级别分解（不延伸的中枢、允许盘整+盘整；当下的结束暂定，被越过就推翻）
ra = RecursiveAnalyzer(ChanConfig(), '300308.SZ', depth=4, configs={'5分钟': ChanConfig(same_level=True)})
ra.feed_dataframe(df1)
[u.explain() for u in ra['5分钟'].same_level_units]             # #3（上涨）：走势 #13–#31，79.11 → 448，19 段，2 个中枢……
from chanlun_oop.backtest import L39Program
run = Backtester(df1, [SameLevelProgram('5分钟', unit='type'), L39Program('5分钟')],
                 ('1min',), symbol='300308.SZ', trade_from='2025-03-18').run()   # L38@5分钟、L39@5分钟：在走势类型上跑

# 专题 1：两个中枢的趋势、入场点与背驰（逐根跟踪，没有未来函数）
from chanlun_oop.topics import analyze, describe_now
an, tr = analyze(LocalCsvSource().get_bars('300418.SZ', '5min'), '300418.SZ', '5min')
tr.snapshot.runs                                               # 两个及以上中枢的上涨 / 下跌
[(r.last.short, r.last.price, r.known, r.outcome) for r in tr.signals(['B2', 'B3', 'S1'])]   # 点位、第一次认出、结局
describe_now(an, tr)                                           # 当下处在 L25 第7段的哪一步、接下来看什么
an.macd                                                        # MACD(12,26,9)，逐根；tr.macd 是看 30 分钟的那个
```

### 多级别K线图（仿 ESChartService4）

```bash
python examples/echarts_server.py                         # 或双击 run_echarts_server.bat；打开 http://127.0.0.1:5004/cl?code=600188.SH&target=30min
python examples/echarts_server.py --code 000423.SZ --target 5min
python examples/echarts_server.py --save 600188.html --code 600188.SH   # 不起服务，存成一个 HTML 文件
```

URL 与 server4 相同：`/cl?date=20261030&code=600188.SH&freq=1min&target=30min&current=1`，另有 `src`（auto / long / local / tushare）、`bars`（默认 192000）、`depth`、`bi`、`start`（ext / first）、`macd`（bar / level）。页面上换目标级别、MACD 周期、买卖点、笔不重算。见 [docs/viz_多级别K线图服务.md](docs/viz_多级别K线图服务.md)。

## 目录

```text
cl_oop/
├── chanlun_oop/       代码包：config（约定）· analyzer（门面）· core（模型与处理组件）· data（数据层）· viz（可视化）· topics（专题）· backtest（回测）
├── tests/             每步一个测试文件
├── examples/          每步一个演示脚本；stats_step*.py 统计；doc_figures.py 文档示意图；build_replay.py 回放页面；topic_*.py 专题；echarts_server.py 多级别K线图服务
└── docs/              系统分析、架构、每步文档、专题文档；img/ 图；html/ 回放页面；diagrams/ Mermaid 源文件；data/ 统计明细
```

## 数据

- **本地**：`LocalCsvSource` 读 `clfree/cl_testdata/<代码>.csv.gz`（cl_fetch_testdata.py 下载的 1 分钟K线），其它周期由 `Resampler` 按 A 股交易时段合成。目录可用环境变量 `CL_TESTDATA` 改。
- **本地长数据**（专题 2）：`LocalCsvSource.long()` 读 `clfree/cl_testdata_long/<代码>.csv.gz`（`clfree/cl_fetch_longdata.py` 下载：98 只股票，2019-01-02 至 2026-10-30 的 1 分钟K线和复权因子），读取时按 tushare 官方算法前复权（价格 × 当日因子 / 最后一个因子）；回测器见到复权过的数据就不再找除权缺口。目录可用环境变量 `CL_TESTDATA_LONG` 改；回放页面、本地服务、`step10_backtest_demo.py` 用 `--source long`。
- **tushare**：`TushareSource` 委托 clfree 根目录的 `ts_data_source.TSDataSource`（会员 token 和分页都在原文件里，新代码不出现 token）；`TushareSource(fast=True)` 改用 `es_chart_fast.get_stock_info_freq` 并发取数。分钟线不复权，日线前复权，周线、月线由前复权日线合成。

## 约定

原文没规定、程序必须选择的地方都在 `chanlun_oop/config.py` 的 `ChanConfig` 里，每个字段写明出处或理由。目前十八项：

| 字段 | 默认 | 说明 |
|---|---|---|
| `price_decimals` | 2 | 价格精度（L59） |
| `first_merge_direction` | `UP` | 序列起点的合并方向（实现约定） |
| `stroke_mode` | `'old'` | 旧笔 / 新笔（2026-10-17 确认默认旧笔） |
| `stroke_undo_on_exceed` | `True` | 边角情形①：撤销上一笔 |
| `stroke_require_extreme_end` | `True` | 边角情形②：笔的终点必须是极值 |
| `stroke_skip_blocked_extreme` | `False` | 边角情形③（①② 叠加）：成不了笔的极值挡住之后的同类分型时，是否让其后第一个距离足够的分型成笔（默认关闭，等确认） |
| `segment_standard` | `True` | 线段按标准化的特征序列划分：分型成立即结束，新的一段出生就是三笔（合并后的第二元素、中间一笔、第三元素），第二种情况先看分型后看新高——能给出 L79 两张图、L81 图一图二、L77 的 80-83 的原文答案；`False` 为 2026-11-13 之前的做法（暂定结束、推翻） |
| `segment_third_inclusion` | `True` | 标准模式下，第三元素之后被它包含的元素并进第三元素（L79 第26段下图"必须再看两笔"）；`False` 照 L71 第6段的字面 |
| `segment_extreme_endpoints` | `False` | 线段破坏确认后前一段固定（按原文 L78 第16–18段）；`True` 为 chan_v3 的做法 |
| `segment_compound` | `True` | 只在旧做法下生效：破坏笔 + 走势 + 反弹合成一段（L77 第33–34段）；标准模式自然得到同样的划分 |
| `pivot_skip_enter` | `True` | 进入段不算中枢的第一段（L23 答疑："向上的走势，里面的中枢一定是下-上-下"）：三段不重叠时往后挪两段；没有离开段的中枢之后第五段是进入段、从第六段找（2026-11-30）。`False` 为旧做法（与 chan_v3 相同；没有离开段时从第五段找） |
| `pivot_enter_first` | `None` | 划分起点是选定的转折点时，起点出发的第一段是进入段，各级的第一个中枢都不从它开始（L23 答疑25"加上前面低部回拉的第一段"、L54 第13–20段 g0d1 +（…），2026-11-30）；`None` 时 `start_at` 给定就打开（图表服务默认 start=ext），从第一根K线开始时照常参与；`True` / `False` 强制 |
| `pivot_link` | `True` | 两个同级别中枢之间必须有次级别的走势连接（L54 第11段，2026-11-24）：离开段是连接，下一个中枢从回试段开始；没有自己的离开段时第四段是连接、第五段是进入段，从第六段开始（L23 答疑25，2026-11-30；第五～七段是下一级同一个中枢组分出的三组时从第五段）；不按 L61 往前组合（中枢的划分优先，不为凑出第三类买卖点而改）。`False` 为旧做法 |
| `pivot_assoc` | `True` | 按结合律改组中枢，让进入中枢的走势在转折点结束（L99 第5–6段、2007-05-21 答疑4，2026-11-25）：第一、二段的终点是从前一个中枢以来的新极值、又是转折点时，中枢改从它起算；结束、离开段、第三类买卖点、9 段、与前后中枢的关系都不变，回试走完再改。`False` 为不改组 |
| `stroke_pivots` | `False` | 另外维护笔构成的"类中枢"（L64、L83：线段以下只有类中枢），默认只用线段中枢 |
| `trend_turns` | `True` | Step 6 分解时中枢可以从转折点起换组合（L99 第5段 a+b+c+d+e+（f+g+h），2026-11-30）：中枢的第一、二段终点是转折点时，它之前的分界点可以放在转折点上；改组的三段撞上后一个扩张的中枢、后者只是它的延伸时，分解里当成一个中枢（L20 走势级别延续定理二）。Step 5 的中枢与第三类买卖点不变，Step 9 的分组跟着用。`False` 为不换 |
| `macd` | `(12, 26, 9)` | MACD 参数（L25 第2段）；专题 1 看几分钟的 MACD 是它自己的参数（`TrendParams.macd_period`） |
| `divergence_macd` | `'auto'` | 背驰的中枢层、线段层看哪个周期的 MACD（L50 第2段）：5 分钟图看 30 分钟、1 分钟图看 5 分钟……；`''` 用K线图本身的 |
| `divergence_zero_ratio` | `0.3` | "B 把黄白线拉回 0 轴附近"（L24 第6段、L33 答疑19）的数值：B 期间 DIF 往 0 轴的极值 ≤ 0.3 × b 段 DIF 的极值 |
| `same_level` | `False` | 另外维护同级别分解（L38 第3、5段，Step 11）；回测器会给程式用到的级别自动打开 |

Step 6 的约定（标准分解为默认；级别路线 2026-11-01 改为单图递归为主、多周期联立作对照，见 Step 9）不需要开关，写在 `core/trend.py` 的模块说明和 [Step 6 文档](docs/step06_走势类型.md) 第 12 节；分解规则可以整体替换（`TrendTypeBuilder(decomposer=...)`）。Step 7 背驰的其余约定（比较的单位、b 与 c 的范围、趋势背驰的条件、区间套、结局）写在 `core/divergence.py` 的模块说明和 [Step 7 文档](docs/step07_背驰.md) 第 11 节。Step 8 买卖点的约定（第二类的依据与位置、成立 = 决定点位的那段线段结束、成立过的点只会失效或撤销、各类的结局）写在 `core/bsp.py` 的模块说明和 [Step 8 文档](docs/step08_买卖点.md) 第 11 节。Step 9 级别递归的约定（次级别走势的边界、转折点放在极值处、3+3+3 分组、尾部、状态、各级对应周期的 MACD、级别名）写在 `core/recursion.py`、`recursive.py` 的模块说明和 [Step 9 文档](docs/step09_级别递归与区间套.md) 第 11 节；多周期联立的约定在 `core/multilevel.py` 和[对照文档](docs/step09_对照_多周期联立.md)。Step 10 回测的交易规则与成本在 `chanlun_oop/backtest/config.py` 的 `BacktestConfig` 里（一手、费用、滑点、T+1、涨跌停、买单过期、除权缺口自动复权……每项写明理由）；原文的操作程式的约定（入场的时刻、E1 比哪两段、E4、同级别分解程式以次级别走势为单位）写在 `backtest/library.py` 的模块说明和 [Step 10 文档](docs/step10_回测.md) 第 11 节。Step 11 同级别分解的约定（中枢恰好三段、分在哪里、推翻、确认，程式在暂定的结束上动作）写在 `core/same_level.py` 的模块说明和 [Step 11 文档](docs/step11_同级别分解.md) 第 11 节。完整清单与后续步骤要定的约定见系统分析文档第 4 节。
