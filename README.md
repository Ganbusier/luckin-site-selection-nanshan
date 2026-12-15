# 瑞幸咖啡选址模型研究（深圳南山区）

[English Version](README.en.md) · 本仓库包含深圳南山区瑞幸咖啡空间选址建模代码、SQLite 空间数据库脚本及 4 项公开分析成果。

| 研究区域 | 咖啡门店 | 宏观分层覆盖 | 蓝海机会 | 微区位主模型 |
|---|---|---|---|---|
| 南山 8 街道 / 203.88 km² | 413 家（瑞幸 193） | S+A 73 格命中 89.6% 瑞幸 | 17 个 A 级空白格 | R² = 0.217 / MAE = 61.6 |

![瑞幸咖啡选址模型研究框架](outputs/figures/00_research_framework.png)

---

## 一、核心交付物

| 交付项 | 入口链接 | 用途与核心规格 |
|---|---|---|
| 原生可编辑汇报 PPT | [17 页图文解耦 PPTX](outputs/report/Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx) | 16:9 汇报演示稿，包含原生图表/表格、Office Math（OMML）公式与逐页备注 |
| 动态选址模型工作簿 | [5-Sheet Excel 模型](outputs/excel/Nanshan_Luckin_Site_Selection_Model.xlsx) | 含 2,870 条原生公式（0 报错），支持 Sheet 1 调参重算 240 格分级及 Sheet 5 新址热度估算（`NS_G147` 预估 `129.4`） |
| 交互式地图与专题图 | [Folium 交互式地图](outputs/maps/nanshan_luckin_site_selection_map.html) | 支持街道、240 格分层、4 品牌门店与 Top 5 蓝海网格联动查看；配套 5 张 300-DPI 专题图 |
| SQLite 数仓与查询脚本 | [建库 Schema](sql/01_schema.sql) · [5 套分析 SQL](sql/02_exploratory_queries.sql) | 定义 7 张规范化数据表（`data/processed/luckin_nanshan.db`），提供份额、分级覆盖、蓝海筛选与残差复盘查询 |

---

## 二、研究链路与代码模块

| 分析环节 | 对应脚本 / 资产 | 产出说明 |
|---|---|---|
| 边界与框架 | [`00_fetch_boundary.py`](src/00_fetch_boundary.py) · [`00_make_framework_diagram.py`](src/00_make_framework_diagram.py) | 获取并校验南山区与街道边界，生成研究框架图 |
| 多源数据采集 | [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`dianping_samples.csv`](data/manual/dianping_samples.csv) | 按 2 km 瓦片调用高德 Web 服务 v3 获取品牌门店与环境 POI；人工核验录入 30 家样本指标 |
| 网格与空间数仓 | [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`02_exploratory_queries.sql`](sql/02_exploratory_queries.sql) | 构建 1 km 网格，按住宅 POI 占比分配七普人口并写入 SQLite，生成 S/A/B/C 分级与蓝海清单 |
| 回归建模与动态表 | [`03_model_and_excel.py`](src/03_model_and_excel.py) · [`excel_builder.py`](src/excel_builder.py) | 计算 500 m 缓冲区特征、拟合 OLS 回归及口径敏感性对照，输出 5-Sheet 动态 Excel |
| 专题图与汇报产物 | [`04_visualize_and_maps.py`](src/04_visualize_and_maps.py) · [`map_builder.py`](src/map_builder.py) · [`05_build_report.py`](src/05_build_report.py) · [`06_build_ppt_master_deck.py`](src/06_build_ppt_master_deck.py) | 生成 4 张实证专题图、Folium 交互地图与 17 页原生 PPTX（并支持本地按需生成 14 页报告） |

---

## 三、核心实证结果

### 3.1 大位置 1 km 网格分层与蓝海筛选

全区 1,795,826 名七普常住人口按住宅 POI 占比守恒分配至 240 个 1 km × 1 km 网格（`EPSG:32649`），经写字楼、人口密度、地铁可达性与竞品密度四维加权后划分为 S/A/B/C 四级。S 与 A 级合计 73 个网格，覆盖全区 77.8% 的常住人口并命中 89.6%（173/193 家）现有瑞幸门店，从中筛出 17 个尚无瑞幸布局的 A 级空白网格。

| 分级 | 网格数 | 综合均分 | 瑞幸门店数 | 蓝海空白格 |
|---|---:|---:|---:|---:|
| S | 25 | 0.56 | 96 | 0 |
| A | 48 | 0.31 | 77 | 17 |
| B | 84 | 0.14 | 20 | — |
| C | 83 | 0.04 | 0 | — |

| 网格 ID | 街道 | 综合评分 | 核心特征 | 建议店型 |
|---|---|---:|---|---|
| `NS_G149` | 南山街道 | 0.397 | 人口 49,104，64 住宅，24 写字楼，1 竞品 | 社区+办公复合快取店 |
| `NS_G163` | 南山街道 | 0.392 | 人口 59,079，77 住宅，0 竞品 | 高密居住外送店 |
| `NS_G147` | 南山街道 | 0.303 | 34 写字楼，10 地铁口（200 m），0 竞品，Sheet 5 预估 129.4 | 前海地铁枢纽办公快取店 |
| `NS_G101` | 沙河街道 | 0.279 | 31 写字楼，11 全量咖啡，2 连锁竞品 | 华侨城写字楼档口店 |
| `NS_G103` | 南头街道 | 0.277 | 5 地铁口（204 m），13 住宅，2 连锁竞品 | 南头地铁社区补点 |

![南山区 1 km 网格分级与四品牌竞争格局](outputs/figures/01_nanshan_grid_competition.png)

![南山区 17 个 A 级蓝海网格与 Top 5 候选推荐](outputs/figures/02_blue_ocean_candidates.png)

<details>
<summary>展开查看品牌明细、环境 POI 构成、四维权重与蓝海街道分布</summary>

- 连锁咖啡门店共 413 家：瑞幸 193 家（46.7%）、星巴克 111 家（26.9%）、Manner 64 家（15.5%）、库迪 45 家（10.9%）。
- 环境 POI 共 6,256 条（来自 80 个 2 km × 2 km 瓦片、640 次高德接口调用）：写字楼 `office` 2,474 条、住宅 `residential` 2,149 条、全量咖啡 `cafe_all` 1,167 条、地铁出入口 `metro` 466 条。
- 宏观综合评分权重：写字楼 30%、人口密度 25%、地铁可达性 25%、竞品密度 20%。
- 17 个 A 级蓝海网格（`luckin_count = 0`）的街道分布：沙河街道 8 格、南山街道 4 格、桃源街道 2 格、蛇口街道 2 格、南头街道 1 格。

</details>

### 3.2 小位置 500 m 回归建模与正残差复盘

基于 30 家人工核验样本（23 家大众点评 + 7 家高德兜底），对评论数作 `log1p` 变换后改善了残差非正态问题（Jarque-Bera 检验 p 值由 0.0002 升至 0.4654），并使 `expm1()` 还原预测值恒为正。加入 `is_amap_fallback` 哑变量后，`R²` 升至 0.373（`Adj-R² = 0.173`），表明高德兜底样本存在系统性偏低（`β = -1.178`, `p = 0.0288`）；新址外推模拟仍沿用无哑变量的 `ols_30_log1p` 以保持点评口径一致。

| 模型规格 | R² | Adj-R² | JB p 值 | MAE（条） | 选型角色 |
|---|---:|---:|---:|---:|---|
| `ols_30_raw` | 0.203 | -0.005 | 0.0002 | 66.8 | 线性基线，残差非正态 |
| `ols_30_log1p` | 0.217 | 0.012 | 0.4654 | 61.6 | 主模型，用于 Sheet 5 热度模拟 |
| `ols_30_dummy_log1p` | 0.373 | 0.173 | 0.6375 | 57.3 | 混合口径对照（`is_amap_fallback` `β = -1.178`, `p = 0.0288`） |

| 门店 | 街道与分级 | 实测 / 预测 | 残差 | 核心归因 |
|---|---|---:|---:|---|
| 瑞幸咖啡(科兴科学园北门店) | 南头街道 · S 级 | 517 / 105.8 | +411.2 | 大型科技园区高密度工位客流与老店评论累积，未被静态写字楼个数反映 |
| 瑞幸咖啡(宝能太古城店) | 蛇口街道 · A 级 | 299 / 50.5 | +248.5 | 区域购物中心兼具工作日与周末客流，弥补周边写字楼数量偏少（7 栋） |
| 瑞幸咖啡(科技园文化广场店) | 南头街道 · S 级 | 275 / 79.1 | +195.9 | 紧邻高新园地铁（68 m，13 口）与 67 栋写字楼，首排曝光与自提效率突出 |

![500 m 微区位相关性与 OLS 回归敏感性](outputs/figures/03_micro_correlation_ols.png)

![正残差 Top 3 超预期门店归因诊断](outputs/figures/04_residual_top3_diagnosis.png)

<details>
<summary>展开查看 30 家样本分布与建模口径细节</summary>

- 30 家分层抽样瑞幸门店评论数范围 `4–517` 条，中位数 `46.0`，均值 `83.7`，偏度 `2.612`，呈明显右偏分布。
- 500 m 缓冲区自变量包括 6 项：`office_500m`、`residential_500m`、`metro_500m`、`nearest_metro_m`、`competitor_500m`、`luckin_500m`。
- 其中 7 家门店因大众点评未收录而采用高德 App 评价数作为兜底；`ols_30_dummy_log1p` 用于检验并剥离该来源差异，对外推估算统一采用 `ols_30_log1p`。

</details>

---

## 四、空间基准、合规边界与数据局限

- 空间参考系（CRS）：高德接口原始坐标 `GCJ-02` 统一纠偏为 `WGS-84`（`EPSG:4326`）存储与制图；1 km 网格切分、面积量算及 500 m 缓冲区运算均在 `UTM Zone 49N`（`EPSG:32649`）执行。
- 合规边界：[`dianping_samples.csv`](data/manual/dianping_samples.csv) 全部由人工逐店核验录入，不使用爬虫；`.env` 列入 `.gitignore` 且仅跟踪 `.env.example`；自动化测试的合成数据仅运行于 `pytest` 的 `tmp_path`。
- 数据与方法局限：
  1. 高德 API 分片截断：核心高密商圈的 2 km 瓦片存在单域返回条数上限截断，后续生产更新建议将高密区块加密至 500 m 子瓦片（详见下方折叠明细）。
  2. 代理指标与店龄偏差：评论数为累计平台曝光代理变量，不等同于门店日均杯量或营收；成熟老店天然累积更高评论数，新开门店处于冷启动低位。
  3. 边界近似与商业约束缺失：公开 DataV 区界及基于街道办锚点与文本辅助的 Voronoi 街道划分在边缘格存在轻微近似；模型尚未纳入租金、工程条件及 15 分钟外卖配送等时圈。

<details>
<summary>展开查看高德 API 高密瓦片截断明细</summary>

- 对 80 个 2 km × 2 km 瓦片（640 次缓存调用）核查显示，部分核心商业与办公瓦片触发接口返回上限：
  - Tile 38 `office`：实际返回 `225 / 287` 条
  - Tile 31 `cafe_all`：实际返回 `50 / 53` 条
  - 其余高位瓦片：Tile 50 `office`（207 条）、Tile 51 `office`（204 条）、Tile 37 `residential`（201 条）

</details>

---

## 五、复现与测试

```bash
# 1. 安装依赖（Python 3.9+）
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. 配置本地高德 API Key（切勿提交 .env）
cp .env.example .env

# 3. 阶段 0：边界校验与研究框架图
.venv/bin/python src/00_fetch_boundary.py
.venv/bin/python src/00_make_framework_diagram.py

# 4. 阶段 1：高德 POI 分片预演与采集
.venv/bin/python src/01_fetch_amap_pois.py --dry-run
.venv/bin/python src/01_fetch_amap_pois.py

# 5. 阶段 2：构建 1 km 网格、人口分配与 SQLite 数仓
.venv/bin/python src/02_build_sqlite_and_grids.py
# 人工步骤：核验并填写 data/manual/dianping_samples.csv

# 6. 阶段 3：500 m 回归建模、动态 Excel、专题图与交互地图
.venv/bin/python src/03_model_and_excel.py
.venv/bin/python src/04_visualize_and_maps.py

# 7. 可选本地构建：14 页报告（仅本地留存）与 17 页原生 PPTX
.venv/bin/python src/05_build_report.py
.venv/bin/python src/06_build_ppt_master_deck.py

# 8. 运行自动化测试
.venv/bin/pytest -v
```
