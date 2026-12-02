# 2016 / 2020 / 2024 美国总统大选数据分析

用 Python + pandas + matplotlib 对比特朗普参加的三届美国总统大选：县级得票率、州级摆动、翻转州、选举人票、人口增长与投票率。

## 项目内容

- `election_project/election_analysis.py`：县级得票对比（摆动、翻转县、人口相关）
- `election_project/kaggle_president_analysis.py`：州级数据对比（摆动、翻转州、选举人票）
- `election_project/data/`：离线数据（县级得票、人口普查、按州 CSV）
- `election_project/output/`：运行生成的 8 张图、CSV 和 Excel
- `election_project/一键运行.bat`：Windows 双击运行两个程序
- `election_project/美国大选小组汇报PPT.pptx`：课程汇报 PPT
- 详细说明：[election_project/README.md](election_project/README.md)

## 快速开始

```bash
cd election_project
py -3.14 -m pip install -r requirements.txt
py -3.14 election_analysis.py
py -3.14 kaggle_president_analysis.py
```

Windows 也可以直接双击 `election_project/一键运行.bat`。不想弹图表窗口时加 `--no-show`。

环境：Python 3.10 ~ 3.14（实测 3.14.6），依赖 pandas / numpy / matplotlib / openpyxl。

## 数据来源

- 县级选举结果：[tonmcg/US_County_Level_Election_Results_08-24](https://github.com/tonmcg/US_County_Level_Election_Results_08-24)
- 人口普查：U.S. Census Bureau Vintage 2020 / 2024
- Kaggle 州级数据：[Trump Presidential Election & Political Analysis](https://www.kaggle.com/datasets/zkskhurram/trump-presidential-election-and-political-analysis)
- `data/kaggle_president/` 为按同一口径重建的版本，原始 Kaggle 数据需登录下载；详见子目录 README

## 说明

- 本项目为课程小组作业，代码和文档用于学习与研究。
- 代码以 MIT 协议开源；`data/` 下的原始数据版权与使用条款归各自来源所有。
- 参考 notebook 与原始 FEC 数据未随仓库分发，以控制体积和第三方许可。

## 许可

MIT License，详见 [LICENSE](LICENSE)。

Copyright (c) 2026 XZ·OS
