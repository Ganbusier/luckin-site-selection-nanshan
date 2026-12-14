# 瑞幸咖啡选址开发模型研究（深圳 · 南山区）

> [English Version](README.en.md) · **状态：✅ Phase 1–5 全链路完成（4 大核心公开交付物已全部落盘并通过自动化核验）**

![瑞幸咖啡选址开发模型研究框架](outputs/figures/00_research_framework.png)

---

## 一、核心交付物与技术资产导航

| 交付模块 | 文件链接 | 核心内容与量化指标 |
|---|---|---|
| **交付一：17 页原生可编辑汇报 PPT** | [17 页图文解耦 PPTX](outputs/report/Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx) | 17 页 16:9 图文解耦原生可编辑 PPTX，内置原生表格/图表、Office Math（OMML）公式与全页演讲者备注，覆盖执行摘要、竞争格局、大小位置双模型、残差归因与 90 天迭代路线图 |
| **交付二：5-Sheet 动态模型工作簿** | [动态 Excel 模型](outputs/excel/Nanshan_Luckin_Site_Selection_Model.xlsx) | 嵌入 **2,870 条原生 Excel 公式**（0 报错），支持 Sheet 1 调参实时重算 240 格 S/A/B/C 分级，Sheet 5 内置新址销量预估模拟器（`NS_G147` 预估 `129.40`） |
| **交付三：交互式地图与 5 张专题图** | [Folium 交互式选址地图](outputs/maps/nanshan_luckin_site_selection_map.html) | 8 街道边界、240 格 S/A/B/C 分层热力、413 家 4 品牌门店与 Top 5 蓝海网格联动钻取；另含 5 张 300-DPI 出版级高清分析图（见下文嵌入） |
| **交付四：SQLite 空间数仓与 SQL** | [建库 Schema](sql/01_schema.sql) · [5 套业务 SQL](sql/02_exploratory_queries.sql) | `data/processed/luckin_nanshan.db`（7 张规范化表）及街道份额、分级覆盖校验、蓝海筛选、Top 3 残差复盘与候选环境明细查询 |

---

## 二、项目背景与 JD 五大职责精准对齐

本项目严格对标咖啡连锁品牌**「选址开发 / 模型研究方向」**岗位的五大核心职责，形成“数据底座 → 双层空间建模 → 业务工具闭环 → 偏差复盘落地”的全栈实战方案：

| 岗位核心职责 | 本项目实现模块（脚本 / 资产） | 关键业务与量化产出 |
|---|---|---|
| **1. 商圈扫描与竞对对标** | [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`02_exploratory_queries.sql`](sql/02_exploratory_queries.sql) | 在南山 8 街道（`203.88 km²`）采得 **413 家**连锁门店（瑞幸 **193** / 星巴克 **111** / Manner **64** / 库迪 **45**），量化科技园—后海—蛇口带与桃源大学城（瑞幸占 66.7%）空间错位 |
| **2. 合规多源数据融合** | [`00_fetch_boundary.py`](src/00_fetch_boundary.py) · [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`dianping_samples.csv`](data/manual/dianping_samples.csv) | 80 个 2km 分片发起 **640 次**高德查询沉淀 **6,256 条**环境 POI；七普 **1,795,826** 人口按住宅 POI 占比精准落格；**零爬虫**手工采集 30 家样本（23 点评 + 7 高德兜底） |
| **3. 双层级空间建模（大/小位置）** | [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`03_model_and_excel.py`](src/03_model_and_excel.py) | **大位置**：240 个 `1km × 1km` 网格四维加权评出 S(25)/A(48)/B(84)/C(83)，筛出 **17 个 A 级蓝海网格**；**小位置**：500m 缓冲区 6 特征 `ols_30_log1p` 建模与口径敏感性验证 |
| **4. 工具栈闭环落地** | [`excel_builder.py`](src/excel_builder.py) · [`map_builder.py`](src/map_builder.py) · [`05_build_report.py`](src/05_build_report.py) · [`06_build_ppt_master_deck.py`](src/06_build_ppt_master_deck.py) | SQLite 单一事实源打通 Python 空间引擎、**2,870 条公式** 5-Sheet 动态 Excel 模拟器、Folium 交互地图与 17 页原生可编辑汇报 PPTX（并支持本地按需导出 14 页顾问报告） |
| **5. 偏差复盘与拓店建议** | [`charts_micro.py`](src/charts_micro.py) · [`report_pages_part2.py`](src/report_pages_part2.py) | 拆解正残差 Top 3（科兴北门 `+411.19`、宝能太古城 `+248.48`、文化广场 `+195.88`）反哺特征工程；输出 Top 5 蓝海店型建议与 Proxy 边界声明 |

---

## 三、核心实证结果与建模发现

### 3.1 数据底座与大位置 1km 网格分布

- **门店与环境 POI 全量基数**：`coffee_stores` 共 **413 家**（瑞幸 **193** 占 46.7%、星巴克 **111** 占 26.9%、Manner **64** 占 15.5%、库迪 **45** 占 10.9%）；`pois_raw` 共 **6,256 条**（写字楼 `office` **2,474**、住宅 `residential` **2,149**、全量咖啡 `cafe_all` **1,167**、地铁出入口 `metro` **466**）。
- **七普人口守恒与分级验证**：全区 240 个 `1km × 1km` 网格（`EPSG:32649`）严格守恒七普常住人口 **1,795,826 人**。按写字楼 30% + 人口密度 25% + 地铁可达性 25% + 竞品密度 20% 评分切分后：**S 级 25 格**（均分 `0.5603`，瑞幸 96 家、0 空白）、**A 级 48 格**（均分 `0.3094`，瑞幸 77 家、17 个空白）、**B 级 84 格**（均分 `0.1410`，瑞幸 20 家）、**C 级 83 格**（均分 `0.0427`，瑞幸 0 家）。**S+A 合计 73 格承载全区 77.8% 人口并命中 89.6%（173/193 家）瑞幸实有门店**，验证了宏观测评的高效度。
- **Top 5 A 级蓝海推荐网格**（17 个 A 级 `luckin_count = 0` 网格：沙河 8 格、南山 4 格、桃源 2 格、蛇口 2 格、南头 1 格）：
  1. **`NS_G149`**（南山街道 · `0.3968` · 人口 49,104 / 64 住宅 / 24 写字楼 / 1 竞品）→ 社区+办公复合快取店
  2. **`NS_G163`**（南山街道 · `0.3923` · 人口 59,079 / 77 住宅 / 0 竞品）→ 纯空白高密居住外送店
  3. **`NS_G147`**（南山街道 · `0.3028` · 34 写字楼 / 10 地铁口 199.5m / 0 竞品）→ 前海地铁枢纽办公快取店（Sheet 5 预估热度 `129.40`）
  4. **`NS_G101`**（沙河街道 · `0.2791` · 31 写字楼 / 11 全量咖啡 / 2 连锁竞品）→ 华侨城高写字楼精品档口
  5. **`NS_G103`**（南头街道 · `0.2768` · 5 地铁口 203.5m / 2 连锁竞品）→ 南头地铁 204m 社区补点

![南山区 1km 网格分级与四品牌竞争格局](outputs/figures/01_nanshan_grid_competition.png)

![南山区 17 个 A 级蓝海网格与 Top 5 候选推荐](outputs/figures/02_blue_ocean_candidates.png)

### 3.2 小位置 500m OLS 回归、敏感性检验与正残差 Top 3 复盘

- **模型选型（`ols_30_log1p`）**：30 家分层抽样门店评论数呈显著右偏（范围 `4–517` 条，中位数 `46.0`、均值 `83.7`，偏度 `2.6119`）。原始线性模型 `ols_30_raw` 残差严重非正态（`R²=0.2033`, `Adj-R²=-0.0046`, JB `p=0.0002`, MAE=`66.84`）；主模型 **`ols_30_log1p`** 显著修复正态性与预测误差（**`R²=0.2167`**, `Adj-R²=0.0124`, **JB `p=0.4654`**, **MAE=`61.58` 条**），且 `expm1()` 保证预测恒正。
- **混合口径敏感性对照（`ols_30_dummy_log1p`）**：30 家样本中包含 23 家大众点评与 7 家因未收录采用的高德 App 兜底样本。引入 `is_amap_fallback` 哑变量后，模型 **`R²` 升至 `0.3727`**（**`Adj-R²=0.1731`**, JB `p=0.6375`, MAE=`57.32`），其中 **`is_amap_fallback` 系数为 `-1.1778`（`p=0.0288`）**，统计学上精准量化并剥离了高德兜底样本的系统性低估；外推模拟器则沿用无哑变量主模型以对齐点评口径。
- **正残差 Top 3 超预期门店归因**：
  1. **瑞幸咖啡(科兴科学园北门店)**（南头街道 · S 级 · 实测 `517` vs 预测 `105.81` → **残差 `+411.19`**）：超级 IT 园区数万高黏性工位客流与老店口碑累积，未被静态写字楼个数捕获。
  2. **瑞幸咖啡(宝能太古城店)**（蛇口街道 · A 级 · 实测 `299` vs 预测 `50.52` → **残差 `+248.48`**）：标杆商业综合体“工作日+周末”双峰目的性客流弥补周边写字楼少（7 个）的静态假象。
  3. **瑞幸咖啡(科技园文化广场店)**（南头街道 · S 级 · 实测 `275` vs 预测 `79.12` → **残差 `+195.88`**）：紧邻高新园地铁（`67.95m`, 13 口）与 67 栋写字楼的枢纽首排高曝光与快取效率红利。

![500m 微区位相关性与 OLS 回归敏感性](outputs/figures/03_micro_correlation_ols.png)

![正残差 Top 3 超预期门店归因诊断](outputs/figures/04_residual_top3_diagnosis.png)

---

## 四、坐标系、合规红线与数据边界透明披露

- **统一空间基准（CRS）**：高德 API 原始响应 `GCJ-02` → 统一纠偏为 `WGS-84`（`EPSG:4326`）入库与制图 → 1km 网格切分、面积与 500m 欧氏缓冲区统一在 `UTM Zone 49N`（`EPSG:32649`）精确运算。
- **数据合规红线**：
  - **严格零爬虫**：严禁抓取大众点评或任何商户平台；[`dianping_samples.csv`](data/manual/dianping_samples.csv) 全部由人工逐店核验录入。
  - **密钥与沙箱隔离**：`.env` 严格列入 `.gitignore` 永不入库（仅提交 `.env.example`）；全部自动化测试（`pytest`）的合成夹具严格运行于 `tmp_path`，零污染生产数据。
- **方法与数据局限透明声明**：
  1. **高德 API 高密分片返回上限**：80 个 2km 分片（640 次调用）缓存核查显示，极高密度核心区仍触发单域返回上限——如 **Tile 38 写字楼实返 `225 / 287` 条**、**Tile 31 全量咖啡实返 `50 / 53` 条**（另有 Tile 50 写字楼 207、Tile 51 写字楼 204、Tile 37 住宅 201），后续生产迭代建议对该区块加密为 500m 子瓦片。
  2. **评论数 Proxy 与店龄累积偏差**：点评评论数为累计曝光代理指标，不直接等同于门店日均杯量或营收；老店长期累积放大正残差，新店天然处于评论冷启动低位。
  3. **边界近似与商业约束缺失**：公开 DataV 区界及基于街道办锚点/文本匹配辅助的 Voronoi 街道划分在边缘格存在轻微近似；当前模型尚未接入铺位租金、工程条件及 15 分钟外卖骑行等时圈。

---

## 五、全流程复现与自动化测试命令

```bash
# 1. 创建并激活虚拟环境（兼容 Python 3.9+）
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. 配置高德 Web 服务 API Key（仅本地，切勿提交 .env）
cp .env.example .env
# 在 .env 中填入 AMAP_API_KEY=...

# 3. 阶段 0：获取验证南山边界 & 生成研究框架图
.venv/bin/python src/00_fetch_boundary.py
.venv/bin/python src/00_make_framework_diagram.py

# 4. 阶段 1：高德分片预演（零网络请求）与全量 POI 采集
.venv/bin/python src/01_fetch_amap_pois.py --dry-run
.venv/bin/python src/01_fetch_amap_pois.py

# 5. 阶段 2：构建 1km 网格、Dasymetric 人口分配、SQLite 数仓与手工采样模板
.venv/bin/python src/02_build_sqlite_and_grids.py
# （人工步）在 data/manual/dianping_samples.csv 填妥 30 家分层抽样样本（零爬虫）

# 6. 阶段 3：500m 微区位特征、OLS 回归、5-Sheet 动态 Excel 与可视化/交互地图
.venv/bin/python src/03_model_and_excel.py
.venv/bin/python src/04_visualize_and_maps.py

# 7. 阶段 4（本地可选）：构建 14 页 16:9 顾问咨询版面报告（含 Playwright DOM 零溢出审计，产物仅本地留存）
.venv/bin/python src/05_build_report.py

# 8. 阶段 5（本地可选重绘）：构建 17 页 16:9 图文解耦原生可编辑 PPTX（含原生表格/图表、OMML 公式与全页备注）
.venv/bin/python src/06_build_ppt_master_deck.py

# 9. 运行全量自动化验收测试（Phase 1 + Phase 3 + Phase 4 + Phase 5；未生成本地中间产物时对应条目自动 skip）
.venv/bin/pytest -v
```

> **项目进度总览**：
> - [x] **Phase 1**：项目脚手架、研究框架图与 SQLite / 1km 网格空间底座（已完成）
> - [x] **Phase 2**：80 分片 640 次高德 POI 实采与 30 家零爬虫手工样本录入（已完成）
> - [x] **Phase 3**：500m 特征工程、6 组 OLS 敏感性回归、2,870 条公式 5-Sheet 动态 Excel、4 张 300-DPI 专题图与 Folium 交互地图（已完成）
> - [x] **Phase 4**：14 页顾问报告自动化构建引擎（Playwright DOM 零溢出审计）、双语 README 与合规安全验收（已完成）
> - [x] **Phase 5**：17 页 16:9 图文解耦原生可编辑汇报 PPTX（内置原生表格/图表、OMML 公式与全页演讲者备注）及全量 `pytest` 验收（已完成）
