# 美国总统大选数据分析项目（2016 / 2020 / 2024）

> 小组课程项目：用 Kaggle 公开数据对比特朗普参加的三届大选（2016 胜希拉里、2020 负拜登、2024 胜哈里斯）。
> **两个分析程序 + 数据 + 一键运行脚本**，在 Windows 11 + Python 3.14.6 实测通过
> （pandas 3.1.1 / numpy 2.5.5 / matplotlib 3.11.2 / openpyxl 3.1.5）。
> 所有程序带详细中文注释（每段标明"这一段在干什么"），控制台分步打印，方便录屏讲解。

---

## 一、怎么运行

**方式 A（最简单）：双击 `一键运行.bat`** —— 自动检测并安装依赖（首次约 1~3 分钟，需联网），然后一次跑完两个程序，窗口不闪退。

**方式 B（命令行）：**

```bat
cd election_project
py -3.14 -m pip install -r requirements.txt
py -3.14 election_analysis.py
py -3.14 kaggle_president_analysis.py
```

- **要跑的是两个主程序**：`election_analysis.py`（县级得票对比）和 `kaggle_president_analysis.py`（Kaggle 按州对比）。`download_data.py`、`build_kaggle_style_data.py` 是数据辅助脚本，数据齐全时不用跑。
- 一定要用 `py -3.14`：直接敲 `python` 可能命中另一个没装 pandas 的 Python——这是"跑不起来"的头号原因。
- 不想弹图表窗口：加 `--no-show`。
- 运行时间各约 10~15 秒，所有结果自动保存到 `output/`。
- **每次运行的完整输出（含报错）都会写进 `output/运行日志.txt`**：程序跑不起来时，把这个文件发给 AI 助手即可远程诊断，不用截图。

## 二、文件结构

| 文件 | 说明 |
|---|---|
| `election_analysis.py` | **主程序 1**：三届县级得票对比（摆动/翻转/人口，两党口径） |
| `kaggle_president_analysis.py` | **主程序 2**：Kaggle 数据集按州对比（摆动/翻转州/选举人票） |
| `一键运行.bat` | 双击运行两个程序（自动选 Python、窗口不闪退） |
| `build_kaggle_style_data.py` | 重建 Kaggle 同构数据文件的辅助脚本 |
| `download_data.py` | 重新下载县级数据/人口数据的辅助脚本 |
| `requirements.txt` | 依赖清单 |
| `data/` | 原始数据（县级得票 ×3、人口普查 ×2，离线可跑） |
| `data/kaggle_president/` | Kaggle 数据集的三个按州 CSV（当前为重建版，可替换为 Kaggle 原版） |
| `output/` | 运行产物：8 张图 + 若干 CSV + 2 个 Excel + 运行日志 |

## 三、数据来源（找数据的同学看这里）

### 数据集 1：县级得票（主程序 1 用）
- GitHub：[tonmcg/US_County_Level_Election_Results_08-24](https://github.com/tonmcg/US_County_Level_Election_Results_08-24)（Kaggle 搜索 `US County Level Presidential Results` 可找到同源数据集）
- 人口普查：[Vintage 2020](https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/co-est2020-alldata.csv)、[Vintage 2024](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv)

### 数据集 2：Kaggle "president" 数据集（主程序 2 用）⭐ 老师点名的那个
- Kaggle：[Trump Presidential Election & Political Analysis](https://www.kaggle.com/datasets/zkskhurram/trump-presidential-election-and-political-analysis)（作者 zkskhurram；在 Kaggle 搜 `president` 排名靠前的就是它）
- 共 15 个 CSV（01_2016 ~ 15_2026），本项目读取其中三个按州文件：
  `01_2016_presidential_election_by_state.csv`、`02_2020_...`、`03_2024_...`
  （字段：州、特朗普票数、民主党候选人票数、得票率、总票数、第三方票数、胜者、翻转标记）
- **下载需要登录 Kaggle 账号**：数据集页面 → Download → 解压 → 把 01/02/03 三个 CSV
  复制到 `data/kaggle_president/` 覆盖同名文件即可。程序自动识别列名，原版/重建版都能跑。
- 当前文件夹里是**重建版**（用官方县级公开数据按同一口径聚合、列名一致，见
  `build_kaggle_style_data.py`）：2020/2024 与原版基本一致；2016 原始县级数据缺报
  3%~5%，重建版全国合计比官方口径低约 0.5 个百分点（程序会自动提示当前读的是哪个版本）。
- 想扩展报告：该数据集还有特朗普支持率时间线（05）、人口组别（07）、2018 中期（04/10）、
  2026 中期（11~15）等文件，都可以作为第二组数据。

### 数据质量说明（写报告/答辩必备）
把县级数据按州加总，与官方认证结果对比：

| 届 | 数据集总和 | 官方认证 | 误差 |
|---|---|---|---|
| 2020 特朗普 | 74,208,196 | 74,223,975 | −0.02% |
| 2024 特朗普 | 77,294,799 | 77,303,568 | −0.01% |
| 2016 特朗普 | 61,195,256 | 62,984,828 | **−2.8%** |

**2016 这个 Kaggle/GitHub 老数据集本身缺报约 3%~5% 的票**（缺报集中在民主党票仓）。
结论：2020/2024 的绝对数字可信；2016 看相对趋势，不看绝对值。两个程序都有
"全国汇总 vs 官方数字"的自动核对步骤，答辩时可以直接演示。

## 四、分析流程（录屏的同学按步骤讲）

**主程序 1（election_analysis.py）第 0~7 步**：
环境准备 → 读数据（FIPS 按字符串读、保住前导零）→ 清洗（票数转数值、FIPS 补零、
缺失值处理、AK 全州复制行去重、自检）→ 合并人口 → 算指标（州级/县级摆动、翻红翻蓝、
人口相关）→ 画图 4 张 → 导出 → 结论。

**主程序 2（kaggle_president_analysis.py）第 0~7 步**：
环境准备 → 读 Kaggle 三个按州 CSV（**列名自动映射**，兼容原版/重建版）→ 清洗
（百分比转数值、胜者规范化、51 行校验）→ 指标（三届摆动、翻转州追踪、**选举人票计分**）→
合并人口（人口增长率、投票率）→ 画图 4 张 → 导出 → 结论。

每个小节代码里都有 `【这一段在干什么】`注释，照着讲即可。

## 五、主要结果（写报告的同学直接引用）

**主程序 1（县级，两党口径）**
1. 全国特朗普两党得票率：2016 **49.5%** → 2020 **47.7%** → 2024 **50.8%**。
2. 七个摇摆州（PA/GA/WI/MI/NC/AZ/NV）：2020 全部跌破 50%（全输），2024 全部回到 50% 以上（全赢）。
3. 2016→2024：向特朗普摆动最多 **Florida +6.0pp**，摆离最多 **Colorado −4.1pp**。
4. 2020→2024 县级**翻红 86 个、翻蓝 0 个**；红移前三是 Maverick(TX) +14.1pp、Imperial(CA) +12.9pp、Webb(TX) +12.9pp——拉美裔边境县右转，与媒体广泛报道一致。
5. 县级人口增长率 vs 摆动：r = −0.066（弱相关）→ 右移是全国普遍现象，不是个别县带动。

**主程序 2（Kaggle 按州，含第三方口径）**
1. 选举人票（州级胜者通吃口径）：特朗普 **305 → 232 → 312**（官方认证 304/232/312，差异来自缅因/内布拉斯加选区拆分与 2016 年失信选举人）——这就是"输了一届又大胜"的直观体现。
2. **翻蓝又翻红的州（2016特朗普→2020民主党→2024特朗普）：Arizona、Georgia、Michigan、Pennsylvania、Wisconsin**；Nevada 是 2016 民主党赢→2024 才翻红（D-D-R）。
3. 缅因州级三届都是民主党赢（notebook 里说"缅因翻红"指的是 ME-02 国会选区，州级口径没翻）。
4. 2016→2024 摆动最大：**Utah +13.5pp**——注意这是口径效应：2016 年麦卡林（McMullin）在家乡犹他拿走 21% 独立选票，压低了特朗普当年份额，答辩要能解释。
5. 州级人口增长率 vs 摆动：r = **+0.155**（弱正相关：增长越快的州越偏向特朗普）。
6. 2024 投票率（总票数/总人口）最高：Maine 59.2%、New Hampshire 58.3%、Wisconsin 57.3%。

以上数字全部由程序自动打印并导出，可在 `output/` 的 CSV 和 Excel 里核对。

## 六、五个分工怎么用本项目

| 分工 | 用法 |
|---|---|
| 找数据 | 讲 `data/` 数据来源（第三节），演示从 Kaggle 下载原版替换 `data/kaggle_president/`，运行 `download_data.py` / `build_kaggle_style_data.py` |
| 写程序 | 按第 0~7 步逐段讲两个主程序（注释就是讲稿） |
| 录屏 | 双击 `一键运行.bat` 边跑边讲；或 `--no-show` 模式讲完再展示 `output/` 图片 |
| Word 报告 | 引用第五节结论 + `output/` 的 CSV 表格 + 第三节数据质量说明 |
| PPT | 直接放 `output/` 八张 PNG + 第五节结论 |

## 七、方法口径（答辩防身用）

- **两党得票率**（程序 1）= 特朗普票 / (特朗普 + 民主党候选人票)，剔除第三方干扰（2016 年 Johnson 约 3%）。
- **含第三方得票率**（程序 2）= 候选人票 / 总票数，即 Kaggle 文件自带的口径（如亚利桑那 2024 特朗普 51.8%）。
  同一现象两种口径数字不同（如亚利桑那两党口径 52.2%），报告里必须写清用的是哪种。
- **摆动（swing）** = 后一届得票率 − 前一届得票率（百分点 pp），正值 = 向特朗普移动。
- **选举人票**按"全州胜者通吃"简化：缅因/内布拉斯加实际按国会选区拆票（所以 2016 算出 305、官方认证 304）；程序已注明。
- **县级对比剔除 AK、CT**：AK 的"县"行不是真县（2016 全州复制行、2020/2024 选区编号）；CT 2024 起改用规划区 FIPS。两州州级统计正常。
- 图2 的 Y 轴从 40% 开始（截断坐标轴），看清 1~3 个百分点的差异；引用时注明。

## 八、Python 3.14 / Windows 11 兼容性

- 实测：Windows 11，`py -3.14`（3.14.6），pandas 3.1.1 / numpy 2.5.5 / matplotlib 3.11.2 / openpyxl 3.1.5。
- 代码不使用任何已废弃 API（如 pandas 3 已删除的 `fillna(method=...)`、`df.append`），
  同一份代码在 pandas 2.x（旧电脑）也能跑。
- Windows 三个经典坑已处理：matplotlib 中文方框（指定微软雅黑）、CSV 中文乱码
  （导出用 utf-8-sig）、人口普查文件编码（cp1252 自动尝试）。
- 顺手记录的两个真实数据坑（答辩加分点）：`dtype=str` 时 `groupby.sum()` 是字符串
  拼接不是求和；2016 年 AK 的县级数据是全州总数复制了 29 份。

## 九、跑不起来？三步定位

1. **看日志**：`output/运行日志.txt` 记录了每次运行的解释器路径、版本和完整报错；
   出错时程序自动暂停窗口防止闪退，并给出中文修复指引。
2. **三大常见原因**：

| 现象 | 原因 | 解决 |
|---|---|---|
| `ModuleNotFoundError: No module named 'pandas'`（明明装过库） | 依赖装到了非标准目录（比如在设过 `PYTHONUSERBASE` 环境变量的终端里 pip 安装的，双击运行时看不到） | 双击新版 `一键运行.bat` 自动检测安装；或手动 `py -3.14 -m pip install --user -r requirements.txt`（--user 装到所有窗口都能看到的标准用户目录） |
| `ModuleNotFoundError`（从没装过库） | 没装依赖 | 双击 `一键运行.bat` 会自动安装；或手动 `py -3.14 -m pip install -r requirements.txt` |
| 双击 .py 一闪就没了 | 控制台跑完自动关闭 | 双击 `一键运行.bat`，或在命令行里跑 |
| `FileNotFoundError` 找不到 CSV | data/ 文件夹被移动/删除 | 先运行 `py -3.14 download_data.py` 和 `py -3.14 build_kaggle_style_data.py` |

3. **还是不行**：把 `output/运行日志.txt` 整个文件发给 AI 助手，可以远程定位。

## 十、与参考项目的关系

> 以下参考项目与 notebook 未随本仓库分发，仅作方法参考。

- `pandas--main/美国选民总统.ipynb`（FEC 捐款分析）：借鉴"多表 merge + 缺失值填充 +
  groupby 聚合 + 柱状图/饼图"套路；其 `fillna(method=...)` 等写法在 pandas 3 已失效，本项目用了新写法。
- `us-presendential-polls.ipynb`（Kaggle 民调分析）：借鉴"特朗普 vs 对手、按州对比"思路，
  从两届扩展到三届、从民调换成正式得票。
- Kaggle notebook [Donald Trump Presidential Election (2016–2026)](https://www.kaggle.com/code/zkskhurram/donald-trump-presidential-election-2016-2026)：
  老师展示的数据集来源，本项目主程序 2 使用同款数据，但用 matplotlib 静态图替代
  plotly 交互图、聚焦三届对比，并补充了选举人票计分与人口关联。
