# -*- coding: utf-8 -*-
"""
第二个分析程序：Kaggle "president" 数据集版——按州对比特朗普三届大选（2016/2020/2024）
====================================================================================

【对应老师的要求】
    老师说"从 Kaggle 找，用 president"。本程序使用 Kaggle 数据集：
        Trump Presidential Election & Political Analysis
        （作者 zkskhurram，kaggle.com/datasets/zkskhurram/trump-presidential-election-and-political-analysis）
    该数据集包含 15 个 CSV，本程序读取其中最核心的三个"按州"文件：
        01_2016_presidential_election_by_state.csv（51 行 × 15 列）
        02_2020_presidential_election_by_state.csv（51 行 × 12 列）
        03_2024_presidential_election_by_state.csv（51 行 × 12 列）
    字段：州、特朗普票数、民主党候选人（希拉里/拜登/哈里斯）票数、得票率、总票数、
         第三方票数、获胜者、（2024 还有 flip_from_2020 翻转标记）——满足作业要求的
         "州、候选人得票、人口或经济指标"（人口在 data/ 的普查文件里，第 4 步合并）。

【数据文件放哪】
    data/kaggle_president/ 文件夹。
    当前文件夹里的 3 个 CSV 是用官方县级公开数据重建的同结构版本（见
    build_kaggle_style_data.py 与 数据说明.txt）；小组"找数据"的同学从 Kaggle
    下载原始文件覆盖同名文件后，本程序读的就是 Kaggle 原版——列名自动识别，
    两种版本都能跑。程序会打印"数据指纹"（全国特朗普总票数），一眼分清读的哪个版本。

【本程序与第一个程序（election_analysis.py）的分工】
    第一个程序：县级得票（GitHub/Kaggle 同源）→ 县级摆动、人口关联（两党口径）。
    本程序    ：Kaggle 按州数据 → 州级三届对比、翻蓝/翻红州追踪、
               选举人票（Electoral Votes）计分、人口增长关联（全票口径）。
    口径注意：Kaggle 文件的得票率是"含第三方"口径（如亚利桑那 2024 特朗普 51.8%），
             第一个程序用的是"两党"口径（52.2%），所以数字不完全一样，报告里要说明。

【运行环境】Windows 11 + Python 3.14 实测通过（同第一个程序）。
    运行：py -3.14 kaggle_president_analysis.py          （弹窗显示图表）
          py -3.14 kaggle_president_analysis.py --no-show （只存 PNG 不弹窗）

【日志】所有输出（含报错）自动写入 output/运行日志.txt，出问题把该文件发给 AI 助手。
"""

# ============================================================
# 第 0 步：环境准备（与第一个程序相同的套路）
# 【这一段在干什么】解析 --no-show 参数；开启日志（控制台+文件双写）；
#   检查依赖库（缺库给中文修复指引）；设置 matplotlib 中文字体。
# ============================================================
import argparse
import sys
import traceback
from datetime import datetime
from pathlib import Path

parser = argparse.ArgumentParser(description='Kaggle president 数据集：按州对比特朗普三届大选')
parser.add_argument('--no-show', action='store_true', help='不弹窗显示图表，只保存 PNG')
args = parser.parse_args()

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
KAGGLE_DIR = DATA / 'kaggle_president'      # Kaggle 数据集的 CSV 放这里
OUT = BASE / 'output'
OUT.mkdir(exist_ok=True)
LOG_PATH = OUT / '运行日志.txt'


class _Tee:
    """把同一份文本同时写到多个流：控制台 + 日志文件。"""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for s in self.streams:
            try:
                s.write(text)
            except Exception:
                pass
        return len(text)

    def flush(self):
        for s in self.streams:
            try:
                s.flush()
            except Exception:
                pass


_console_out, _console_err = sys.stdout, sys.stderr
_logfile = open(LOG_PATH, 'a', encoding='utf-8')
_logfile.write('\n\n' + '=' * 70
               + f'\n本次运行：{datetime.now():%Y-%m-%d %H:%M:%S}'
               + f'\nPython 解释器：{sys.executable}（版本 {sys.version.split()[0]}）'
               + '\n' + '=' * 70 + '\n')
_logfile.flush()
sys.stdout = _Tee(_console_out, _logfile)
sys.stderr = _Tee(_console_err, _logfile)


def check_dependencies():
    """【这一段在干什么】先检查 pandas/matplotlib 装没装，没装给中文修复指引。"""
    missing = []
    for mod in ('numpy', 'pandas', 'matplotlib'):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if not missing:
        print(f'[环境] Python {sys.version.split()[0]}（{sys.executable}）依赖齐全')
        return True
    print('[错误] 缺少第三方库：' + '、'.join(missing))
    print('[修复] 在本项目文件夹里执行：py -3.14 -m pip install -r requirements.txt')
    print('[修复] 然后用 py -3.14 kaggle_president_analysis.py 运行，或双击 一键运行.bat')
    print(f'[日志] 本次信息已写入：{LOG_PATH}')
    return False


if not check_dependencies():
    try:
        input('\n按回车键关闭窗口...')
    except EOFError:
        pass
    sys.exit(1)

import numpy as np
import pandas as pd
import matplotlib

if args.no_show:
    matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
pd.set_option('display.width', 200)
pd.set_option('display.max_columns', 60)

YEARS = [2016, 2020, 2024]
DEM_CANDIDATE = {2016: 'Clinton', 2020: 'Biden', 2024: 'Harris'}

# 官方认证全国总数（Kaggle notebook 摘要里打印的同一组数字，来源为各州认证结果）
OFFICIAL = {2016: (62_984_827, 65_853_520),   # (特朗普, 希拉里)
            2020: (74_223_975, 81_268_924),   # (特朗普, 拜登)
            2024: (77_303_568, 75_019_230)}   # (特朗普, 哈里斯)

# ============================================================
# 选举人票（Electoral Votes）对照表
# 【这一段在干什么】美国大选胜负不看全国总票数，看各州选举人票（共 538 张，
# 拿到 270 张就赢）。缅因/内布拉斯加按国会选区拆分，本程序按"全州胜者通吃"
# 简化计算，和官方认证差 1~2 票（程序会注明）。2016/2020 用 2010 年人口
# 配置，2024 用 2020 年人口普查后的新配置（TX+2、CA-1、NY-1 等）。
# ============================================================
EV_2016_2020 = {
    'AL': 9, 'AK': 3, 'AZ': 11, 'AR': 6, 'CA': 55, 'CO': 9, 'CT': 7, 'DE': 3,
    'DC': 3, 'FL': 29, 'GA': 16, 'HI': 4, 'ID': 4, 'IL': 20, 'IN': 11, 'IA': 6,
    'KS': 6, 'KY': 8, 'LA': 8, 'ME': 4, 'MD': 10, 'MA': 11, 'MI': 16, 'MN': 10,
    'MS': 6, 'MO': 10, 'MT': 3, 'NE': 5, 'NV': 6, 'NH': 4, 'NJ': 14, 'NM': 5,
    'NY': 29, 'NC': 15, 'ND': 3, 'OH': 18, 'OK': 7, 'OR': 7, 'PA': 20, 'RI': 4,
    'SC': 9, 'SD': 3, 'TN': 11, 'TX': 38, 'UT': 6, 'VT': 3, 'VA': 13, 'WA': 12,
    'WV': 5, 'WI': 10, 'WY': 3}
EV_2024 = dict(EV_2016_2020)      # 复制一份再改变化的州，保证两套表互相独立
EV_2024.update({'CA': 54, 'TX': 40, 'FL': 30, 'NY': 28, 'PA': 19, 'IL': 19,
                'OH': 17, 'MI': 15, 'WV': 4, 'CO': 10, 'MT': 4, 'OR': 8, 'NC': 16})


def banner(n, title):
    print('\n' + '=' * 64)
    print(f'第 {n} 步：{title}')
    print('=' * 64)


# ============================================================
# 第 1 步：读取 Kaggle 数据集的三个"按州"文件
# 【这一段在干什么】
#   1) 在 data/kaggle_president/ 里找文件名带 presidential_election_by_state
#      的 CSV，从文件名解析出届数（2016/2020/2024）；
#   2) 列名自动映射：Kaggle 原始文件和重建文件的列名不完全一样
#      （例如 2016 文件用 trump_votes，2024 文件用 trump_votes_2024），
#      classify_columns 按"关键字规则"自动认列，认不出的列会打印出来；
#   3) 三届各生成一张标准表（state/state_abbr/票数/得票率/胜者）。
# ============================================================
def classify_columns(df):
    """【这一段在干什么】把原始列名自动分类成标准字段（兼容不同版本文件）。"""
    mapping = {}
    used = set()

    def pick(predicate):
        for c in df.columns:
            if c in used:
                continue
            s = str(c).lower()
            if predicate(s):
                used.add(c)
                return c
        return None

    pct = lambda s: ('pct' in s) or ('percent' in s) or ('share' in s) or ('%' in s)
    dem = lambda s: any(k in s for k in ('biden', 'clinton', 'harris', 'dem'))
    is_t = lambda s: ('trump' in s) or ('gop' in s) or ('rep' in s)
    # 注意顺序：先认 margin（含 trump+pct，必须先截住），再认百分比和票数
    mapping['trump_margin_pct'] = pick(lambda s: 'margin' in s and is_t(s))
    mapping['third_party_votes'] = pick(lambda s: ('third' in s or 'other' in s) and 'vote' in s)
    mapping['third_party_pct'] = pick(lambda s: ('third' in s or 'other' in s) and pct(s))
    mapping['trump_pct'] = pick(lambda s: is_t(s) and pct(s))
    mapping['dem_pct'] = pick(lambda s: dem(s) and pct(s))
    mapping['trump_votes'] = pick(lambda s: is_t(s) and 'vote' in s)
    mapping['dem_votes'] = pick(lambda s: dem(s) and 'vote' in s)
    mapping['total_votes'] = pick(lambda s: 'total' in s and 'vote' in s)
    mapping['winner'] = pick(lambda s: 'winner' in s)
    mapping['flip'] = pick(lambda s: 'flip' in s)
    mapping['state'] = pick(lambda s: s in ('state', 'state_name'))
    mapping['state_abbr'] = pick(lambda s: 'abbr' in s or s in ('st', 'state_code', 'state_po'))
    return mapping


def to_percent(series):
    """【这一段在干什么】把百分比列统一转成数值：先去掉 % 号，再转数字；
    如果发现数值都在 0~1 之间（小数比例），乘 100 变成百分数。"""
    s = series
    if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
        s = s.astype(str).str.replace('%', '', regex=False).str.strip()
    s = pd.to_numeric(s, errors='coerce')
    med = s.dropna().median()
    if pd.notna(med) and med < 1.5:      # 0.6513 这种是比例，65.13 这种是百分数
        s = s * 100
    return s


def load_year(year):
    """读某一年的按州文件并标准化。"""
    matches = sorted(KAGGLE_DIR.glob('*presidential_election_by_state*.csv'))
    hit = [p for p in matches if str(year) in p.name]
    if not hit:
        raise FileNotFoundError(
            f'找不到 {year} 届的数据文件！在 {KAGGLE_DIR} 里只找到：'
            + '、'.join(p.name for p in matches)
            + '。请让小组"找数据"的同学从 Kaggle 下载数据集 '
              'trump-presidential-election-and-political-analysis，'
              '把 01/02/03 三个 CSV 放进该文件夹（或先运行 build_kaggle_style_data.py 重建）。')
    path = hit[0]
    raw = pd.read_csv(path)
    m = classify_columns(raw)
    print(f'  {path.name}（{len(raw)} 行）列名映射：')
    for std, col in m.items():
        if col is not None:
            print(f'      {std:<18} <- {col}')
    missed = [c for c in raw.columns if c not in used_cols(m)]
    if missed:
        print(f'      （未使用的列：{missed}）')
    if m['state'] is None:
        raise KeyError(f'{path.name} 里认不出"州"这一列！实际列名：{list(raw.columns)}')

    std = pd.DataFrame({'year': year, 'state': raw[m['state']].astype(str).str.strip()})
    std['state_abbr'] = (raw[m['state_abbr']].astype(str).str.strip()
                         if m['state_abbr'] else None)
    # 票数列：转数值；缺失值后面统计处理
    for std_name in ('trump_votes', 'dem_votes', 'total_votes', 'third_party_votes'):
        std[std_name] = (pd.to_numeric(raw[m[std_name]], errors='coerce')
                         if m[std_name] else np.nan)
    # 得票率列：统一成百分数
    for std_name in ('trump_pct', 'dem_pct', 'third_party_pct'):
        std[std_name] = to_percent(raw[m[std_name]]) if m[std_name] else np.nan
    # 胜者/翻转标记原样保留
    for std_name in ('winner', 'flip'):
        std[std_name] = raw[m[std_name]] if m[std_name] else np.nan
    std['dem_candidate'] = DEM_CANDIDATE[year]
    return std


def used_cols(m):
    return [c for c in m.values() if c is not None]


def step1_read():
    banner(1, '读取 Kaggle 数据集三个按州文件（01/02/03）')
    frames = [load_year(y) for y in YEARS]
    long = pd.concat(frames, ignore_index=True)
    print(f'  合并后长表 {len(long)} 行（三届各 51 行 = 50 州 + 华盛顿特区）')
    return long


# ============================================================
# 第 2 步：数据清洗
# 【这一段在干什么】
#   a) 缺失值统计：先看每列缺多少；
#   b) 票数缺失 -> 填 0（未报告视为 0 票）；得票率缺失但票数齐全 -> 用票数重算
#      （"缺什么补什么"比一股脑填同一个数更合理，这是缺失值处理的常用思路）；
#   c) 州名规范化：缩写列缺失 -> 用州名对照表补；两个州名写法统一；
#   d) 胜者规范化：把 'Trump'/'Republican' 归为 Trump，民主党候选人归为 Dem，
#      缺失 -> 用得票率推；
#   e) 每届行数校验：应该是 51 行（50 州 + DC），不是就警告。
# ============================================================
def step2_clean(long):
    banner(2, '数据清洗：缺失值处理 + 州名/胜者规范化')
    key_cols = ['trump_votes', 'dem_votes', 'total_votes', 'trump_pct', 'dem_pct']
    miss = long[key_cols].isna().sum()
    print('  [2.1] 各列缺失值数量：')
    print(miss.to_string().replace('\n', '\n        '))

    n_votes_na = int(long[['trump_votes', 'dem_votes']].isna().sum().sum())
    long[['trump_votes', 'dem_votes']] = long[['trump_votes', 'dem_votes']].fillna(0)
    if n_votes_na:
        print(f'  [2.2] 票数缺失共 {n_votes_na} 个，已填 0')

    # 得票率缺失但票数齐全 -> 重算（含第三方口径）
    need_pct = long['trump_pct'].isna() & (long['total_votes'] > 0)
    long.loc[need_pct, 'trump_pct'] = long.loc[need_pct, 'trump_votes'] / long.loc[need_pct, 'total_votes'] * 100
    need_pct2 = long['dem_pct'].isna() & (long['total_votes'] > 0)
    long.loc[need_pct2, 'dem_pct'] = long.loc[need_pct2, 'dem_votes'] / long.loc[need_pct2, 'total_votes'] * 100
    print(f'  [2.3] 用票数重算补齐缺失得票率：特朗普 {int(need_pct.sum())} 个、'
          f'民主党 {int(need_pct2.sum())} 个')

    # 两党口径得票率（与第一个程序可比）
    tp = long['trump_votes'] + long['dem_votes']
    long['trump_share_tp'] = np.where(tp > 0, long['trump_votes'] / tp * 100, np.nan)

    # 胜者规范化
    def norm_winner(row):
        w = row['winner']
        if isinstance(w, str):
            s = w.lower()
            if 'trump' in s or 'rep' in s or s == 'r':
                return 'Trump'
            if any(k in s for k in ('biden', 'clinton', 'harris', 'dem')):
                return 'Dem'
        if pd.notna(row['trump_pct']) and pd.notna(row['dem_pct']):
            return 'Trump' if row['trump_pct'] > row['dem_pct'] else 'Dem'
        return 'Unknown'
    long['winner_std'] = long.apply(norm_winner, axis=1)
    n_unknown = int((long['winner_std'] == 'Unknown').sum())
    print(f'  [2.4] 胜者规范化完成，无法判断的 {n_unknown} 个')

    # 每届行数校验
    cnt = long.groupby('year')['state'].nunique().to_dict()
    print(f'  [2.5] 各届州数：{cnt}（应为 51 = 50 州 + DC）')
    return long


# ============================================================
# 第 3 步：对比指标
# 【这一段在干什么】
#   3.1 三届摆成宽表：每州一行，特朗普得票率 2016/2020/2024 并排 + 三组摆动；
#   3.2 全国汇总并与官方认证数字核对（"数据指纹"：2016 届如果全国总票数明显
#       偏低，说明读的是重建版而不是 Kaggle 原版）；
#   3.3 翻转州追踪：R/D 胜者三届组合，找出"2020 翻蓝、2024 又翻红"的州；
#   3.4 选举人票计分：用 EV 表把每届的州级胜负折算成选举人票（这是决定胜负的
#       指标——2016 特朗普 306 张，2020 只有 232 张输掉，2024 又拿到 312 张）。
# ============================================================
def step3_metrics(long):
    banner(3, '对比指标：州级摆动 / 翻转州 / 选举人票')

    def year_frame(y):
        d = long[long['year'] == y][['state', 'state_abbr', 'trump_pct', 'trump_share_tp',
                                     'trump_votes', 'dem_votes', 'total_votes', 'winner_std']].copy()
        return d.rename(columns={'trump_pct': f'trump_pct_{y}', 'trump_share_tp': f'trump_share_tp_{y}',
                                 'trump_votes': f'trump_votes_{y}', 'dem_votes': f'dem_votes_{y}',
                                 'total_votes': f'total_votes_{y}', 'winner_std': f'winner_{y}'})

    wide = year_frame(2016)
    for y in (2020, 2024):
        wide = wide.merge(year_frame(y).drop(columns='state_abbr'), on='state', how='inner')
    for y1, y2 in [(2016, 2020), (2020, 2024), (2016, 2024)]:
        wide[f'swing_{y1}_{y2}'] = wide[f'trump_pct_{y2}'] - wide[f'trump_pct_{y1}']

    # --- 3.2 全国汇总 + 官方核对 ---
    print('  [3.2] 全国汇总（重建/原始数据 vs 官方认证）：')
    fingerprints = {}
    for y in YEARS:
        t = long.loc[long['year'] == y, 'trump_votes'].sum()
        d = long.loc[long['year'] == y, 'dem_votes'].sum()
        ot = OFFICIAL[y]
        fingerprints[y] = t
        flag = '一致' if abs(t - ot[0]) / ot[0] < 0.005 else '偏低（2016 数据源缺报，重建版特征）'
        print(f'      {y}: 特朗普 {t:,.0f} vs 官方 {ot[0]:,}（{flag}）；'
              f'民主党 {d:,.0f} vs 官方 {ot[1]:,}')
        if abs(d - ot[1]) / ot[1] >= 0.005:
            print(f'      {y}: 民主党票数与官方也有偏差，说明数据版本与官方口径略有差异')
    return wide, fingerprints


def step3_flip_and_ev(long):
    """3.3 翻转州追踪 + 3.4 选举人票计分。"""
    # --- 3.3 胜者三届组合 ---
    # pivot（不是 pivot_table）：每个州每届只有一行，直接透视即可，
    # 避免 pandas 3 里 pivot_table 对文本列的聚合坑。
    piv = long.pivot(index='state', columns='year', values='winner_std')
    piv = piv[[2016, 2020, 2024]]
    pattern = piv[2016] + '-' + piv[2020] + '-' + piv[2024]
    combos = pattern.value_counts()
    # 显示时把 Trump/Dem 缩写成 R/D，一眼能看清胜负组合
    combo_show = pattern.str.replace('Trump', 'R', regex=False).str.replace('Dem', 'D', regex=False)
    print('  [3.3] 三届胜负组合分布（R=特朗普胜，D=民主党胜）：')
    for combo, n in combo_show.value_counts().items():
        print(f'      {combo}: {n} 个州')
    # 2020 翻蓝、2024 又翻红的州（老师课堂最经典的案例；胜者列的值是 Trump/Dem）
    back = piv[(piv[2016] == 'Trump') & (piv[2020] == 'Dem') & (piv[2024] == 'Trump')]
    print('  [3.3] 2016特朗普 -> 2020民主党 -> 2024特朗普（翻蓝又翻红）的州：'
          + '、'.join(back.index.tolist()))
    flipped_to_d_2020 = piv[(piv[2016] == 'Trump') & (piv[2020] == 'Dem')]
    print('  [3.3] 2020 年翻蓝的州共 '
          + str(len(flipped_to_d_2020)) + ' 个：' + '、'.join(flipped_to_d_2020.index.tolist()))

    # --- 3.4 选举人票 ---
    abbr = long.dropna(subset=['state_abbr']).drop_duplicates('state').set_index('state')['state_abbr']
    ev_table = {}
    for y in YEARS:
        w = piv[y]
        trump_ev = sum(YEAR_EV[y].get(abbr.get(st), 0) for st in w.index if w[st] == 'Trump')
        dem_ev = sum(YEAR_EV[y].get(abbr.get(st), 0) for st in w.index if w[st] == 'Dem')
        ev_table[y] = (trump_ev, dem_ev)
    print(f'  [3.4] EV 表合计：2016/2020 配置 {sum(EV_2016_2020.values())} 张，'
          f'2024 配置 {sum(EV_2024.values())} 张（都应为 538）')
    print('  [3.4] 选举人票（州级胜者通吃口径，缅因/内布拉斯加不拆选区）：')
    official_ev = {2016: (304, 227), 2020: (232, 306), 2024: (312, 226)}
    for y in YEARS:
        t, d = ev_table[y]
        print(f'      {y}: 特朗普 {t} 张 / 民主党 {d} 张'
              f'（官方认证 {official_ev[y][0]}/{official_ev[y][1]}，'
              f'差异来自 ME/NE 选区拆分与 2016 年失信选举人）')
    return piv, ev_table


YEAR_EV = {2016: EV_2016_2020, 2020: EV_2016_2020, 2024: EV_2024}


# ============================================================
# 第 4 步：人口普查合并（人口/经济指标）
# 【这一段在干什么】读人口普查局的两份县级文件，按州汇总出 2020/2024 人口，
#   算各州人口增长率（2020->2024）和近似投票率（总票数/总人口），
#   并检验"人口增长快的州是否更偏向特朗普"（皮尔逊相关系数）。
# ============================================================
def read_census(path, value_col, out_name):
    """读人口普查 CSV（SUMLEV=050 是县级行），按州名汇总。多编码自动尝试。"""
    df = None
    for enc in ('utf-8', 'utf-8-sig', 'cp1252', 'gbk'):
        try:
            df = pd.read_csv(path, encoding=enc, dtype=str)
            break
        except UnicodeDecodeError:
            continue
    if df is None:
        raise RuntimeError(f'{path.name} 读取失败（编码问题）')
    df = df[df['SUMLEV'] == '050'].copy()
    # 先转数值再汇总！dtype=str 时直接 groupby.sum() 会变成字符串拼接，
    # 人口会变成天文数字（这是一个真实的坑：dtype=str + sum = 拼接）。
    df[out_name] = pd.to_numeric(df[value_col], errors='coerce')
    g = df.groupby('STNAME', as_index=False)[out_name].sum()
    return g[['STNAME', out_name]].rename(columns={'STNAME': 'state'})


def step4_population(wide):
    banner(4, '合并人口普查数据：人口增长率 / 投票率 / 相关性')
    pop = read_census(DATA / 'co-est2020-alldata.csv', 'POPESTIMATE2020', 'pop_2020') \
        .merge(read_census(DATA / 'co-est2024-alldata.csv', 'POPESTIMATE2024', 'pop_2024'),
               on='state', how='outer')
    wide = wide.merge(pop, on='state', how='left')
    wide['pop_growth_pct'] = (wide['pop_2024'] - wide['pop_2020']) / wide['pop_2020'] * 100
    wide['turnout_2020'] = wide['total_votes_2020'] / wide['pop_2020'] * 100
    wide['turnout_2024'] = wide['total_votes_2024'] / wide['pop_2024'] * 100
    n_na = int(wide['pop_2020'].isna().sum())
    print(f'  [4.1] 州级人口合并完成，缺人口的州 {n_na} 个（正常应为 0）')
    sub = wide.dropna(subset=['pop_2020', 'pop_2024'])
    r = float(np.corrcoef(sub['pop_growth_pct'], sub['swing_2020_2024'])[0, 1])
    print(f'  [4.2] 州级人口增长率 vs 特朗普摆动(2020->2024)：r = {r:.3f}（n={len(sub)} 州）')
    top_t = wide.nlargest(3, 'turnout_2024')[['state', 'turnout_2024']]
    print('  [4.3] 2024 年投票率（总票数/总人口）最高的 3 个州：')
    print(top_t.round(1).to_string(index=False))
    return wide, r


# ============================================================
# 第 5 步：画图（有图有真相）
# 【这一段在干什么】四张图保存为 PNG（图K 前缀，不与第一个程序重名）：
#   图K1 全国普选票三届对比；图K2 选举人票三届对比（270 张当选线）；
#   图K3 翻转州三届得票率走势；图K4 州级人口增长率 vs 摆动散点。
# ============================================================
def step5_charts(wide, ev_table, piv):
    banner(5, '画图：四张对比图（PNG 保存到 output/ 文件夹）')

    # ---- 图K1：全国普选票数 ----
    fig1, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(3)
    w = 0.35
    t = [wide[f'trump_votes_{y}'].sum() / 1e6 for y in YEARS]
    d = [wide[f'dem_votes_{y}'].sum() / 1e6 for y in YEARS]
    b1 = ax.bar(x - w / 2, t, w, label='特朗普（共和党）', color='#C0392B')
    b2 = ax.bar(x + w / 2, d, w, label='民主党候选人', color='#2B6CB0')
    ax.bar_label(b1, fmt='%.1f', fontsize=9)
    ax.bar_label(b2, fmt='%.1f', fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels([f'{y}年\n(对阵 {DEM_CANDIDATE[y]})' for y in YEARS])
    ax.set_title('图K1：三届全国普选票数对比（百万票）')
    ax.set_ylabel('普选票数（百万）')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    fig1.tight_layout()
    fig1.savefig(OUT / '图K1_全国普选票对比.png', dpi=150, bbox_inches='tight')

    # ---- 图K2：选举人票（决定胜负的指标）----
    fig2, ax = plt.subplots(figsize=(10, 6))
    t_ev = [ev_table[y][0] for y in YEARS]
    d_ev = [ev_table[y][1] for y in YEARS]
    b1 = ax.bar(x - w / 2, t_ev, w, label='特朗普', color='#C0392B')
    b2 = ax.bar(x + w / 2, d_ev, w, label='民主党', color='#2B6CB0')
    ax.bar_label(b1, fmt='%d', fontsize=10)
    ax.bar_label(b2, fmt='%d', fontsize=10)
    ax.axhline(270, ls='--', color='gray', lw=1)
    ax.text(2.45, 274, '270 张当选线', fontsize=9, color='gray')
    ax.set_xticks(x)
    ax.set_xticklabels([f'{y}年' for y in YEARS])
    ax.set_title('图K2：三届选举人票对比（州级胜者通吃口径，共 538 张）')
    ax.set_ylabel('选举人票（张）')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    fig2.tight_layout()
    fig2.savefig(OUT / '图K2_选举人票对比.png', dpi=150, bbox_inches='tight')

    # ---- 图K3：翻转州三届得票率走势 ----
    pattern = piv[2016] + '-' + piv[2020] + '-' + piv[2024]
    major = pattern.mode().iloc[0]
    flip_states = pattern[pattern != major].index.tolist()
    combo_show = pattern.str.replace('Trump', 'R', regex=False).str.replace('Dem', 'D', regex=False)
    fig3, ax = plt.subplots(figsize=(11, 7))
    for st in flip_states:
        row = wide[wide['state'] == st].iloc[0]
        ys = [row[f'trump_pct_{y}'] for y in YEARS]
        ax.plot(YEARS, ys, marker='o', label=f"{st} ({combo_show[st]})")
    nat_share = [wide[f'trump_votes_{y}'].sum() / wide[f'total_votes_{y}'].sum() * 100
                 for y in YEARS]
    ax.plot(YEARS, nat_share, 'k--', lw=2, label='全国（全票口径）')
    ax.set_xticks(YEARS)
    ax.set_xticklabels([f'{y}年' for y in YEARS])
    ax.set_title('图K3：翻转州特朗普得票率三届走势（含第三方口径，%）')
    ax.set_ylabel('特朗普得票率（%）')
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig3.tight_layout()
    fig3.savefig(OUT / '图K3_翻转州三届走势.png', dpi=150, bbox_inches='tight')

    # ---- 图K4：州级人口增长率 vs 摆动 ----
    fig4, ax = plt.subplots(figsize=(10, 7))
    sub = wide.dropna(subset=['pop_2020', 'pop_2024'])
    r = float(np.corrcoef(sub['pop_growth_pct'], sub['swing_2020_2024'])[0, 1])
    ax.scatter(sub['pop_growth_pct'], sub['swing_2020_2024'], s=30, alpha=0.5, color='#444444')
    ax.axhline(0, color='gray', lw=1)
    ax.axvline(0, color='gray', lw=1)
    xlo, xhi = np.nanpercentile(sub['pop_growth_pct'], [1, 99])
    ax.set_xlim(max(-8, xlo - 1), min(15, xhi + 1))
    ax.set_title(f'图K4：州级人口增长率 vs 特朗普摆动（2020->2024），r={r:.3f}')
    ax.set_xlabel('人口增长率（%）')
    ax.set_ylabel('特朗普摆动（百分点，含第三方口径）')
    ax.grid(alpha=0.3)
    fig4.tight_layout()
    fig4.savefig(OUT / '图K4_州级人口增长与摆动.png', dpi=150, bbox_inches='tight')

    print('  已保存 4 张图：', *(f.name for f in sorted(OUT.glob('图K*.png'))), sep='\n    ')


# ============================================================
# 第 6 步：导出结果
# 【这一段在干什么】列名翻译成中文后导出 CSV（utf-8-sig，Excel 打开不乱码）
#   和 Excel 汇总（4 个工作表），写报告/PPT 直接引用。
# ============================================================
def step6_export(wide, piv, ev_table):
    banner(6, '导出结果：CSV + Excel 汇总（output/ 文件夹）')
    cn = wide.rename(columns={
        'state': '州', 'state_abbr': '州缩写',
        'trump_pct_2016': '特朗普得票率%_2016', 'trump_pct_2020': '特朗普得票率%_2020',
        'trump_pct_2024': '特朗普得票率%_2024',
        'trump_share_tp_2016': '特朗普两党得票率%_2016',
        'trump_share_tp_2020': '特朗普两党得票率%_2020',
        'trump_share_tp_2024': '特朗普两党得票率%_2024',
        'trump_votes_2016': '特朗普票数_2016', 'trump_votes_2020': '特朗普票数_2020',
        'trump_votes_2024': '特朗普票数_2024',
        'dem_votes_2016': '民主党票数_2016', 'dem_votes_2020': '民主党票数_2020',
        'dem_votes_2024': '民主党票数_2024',
        'total_votes_2016': '总票数_2016', 'total_votes_2020': '总票数_2020',
        'total_votes_2024': '总票数_2024',
        'winner_2016': '2016胜者', 'winner_2020': '2020胜者', 'winner_2024': '2024胜者',
        'swing_2016_2020': '摆动pp_2016-2020', 'swing_2020_2024': '摆动pp_2020-2024',
        'swing_2016_2024': '摆动pp_2016-2024',
        'pop_2020': '2020人口', 'pop_2024': '2024人口', 'pop_growth_pct': '人口增长率%',
        'turnout_2020': '投票率%_2020', 'turnout_2024': '投票率%_2024'}).round(2)
    cn.to_csv(OUT / 'Kaggle版州级三届对比.csv', index=False, encoding='utf-8-sig')

    pv = piv.copy()
    pv.columns = [f'winner_{y}' for y in YEARS]
    pv['三届组合'] = pv['winner_2016'] + '-' + pv['winner_2020'] + '-' + pv['winner_2024']
    pv = pv.reset_index().rename(columns={'state': '州', 'winner_2016': '2016胜者',
                                          'winner_2020': '2020胜者', 'winner_2024': '2024胜者'})
    pv.to_csv(OUT / '翻转州统计_Kaggle版.csv', index=False, encoding='utf-8-sig')

    evdf = pd.DataFrame([{'届': y, '特朗普选举人票': ev_table[y][0],
                          '民主党选举人票': ev_table[y][1]} for y in YEARS])
    evdf.to_csv(OUT / '选举人票统计_Kaggle版.csv', index=False, encoding='utf-8-sig')

    try:
        with pd.ExcelWriter(OUT / '大选对比汇总_Kaggle版.xlsx') as xw:
            cn.to_excel(xw, sheet_name='州级三届对比', index=False)
            pv.to_excel(xw, sheet_name='翻转州', index=False)
            evdf.to_excel(xw, sheet_name='选举人票', index=False)
        print('  已生成 大选对比汇总_Kaggle版.xlsx（3 个工作表）')
    except ImportError:
        print('  未安装 openpyxl，跳过 Excel 汇总')
    print('  已生成 3 个 CSV：Kaggle版州级三届对比 / 翻转州统计 / 选举人票统计')


# ============================================================
# 第 7 步：结论摘要（可直接写进报告/PPT）
# ============================================================
def step7_conclusions(wide, ev_table, r):
    banner(7, '结论摘要（可直接写进课程报告 / PPT）')
    nat_pct = {y: wide[f'trump_votes_{y}'].sum() / wide[f'total_votes_{y}'].sum() * 100
               for y in YEARS}
    print(f"1) 全国特朗普得票率（含第三方口径）：2016 {nat_pct[2016]:.1f}% -> "
          f"2020 {nat_pct[2020]:.1f}% -> 2024 {nat_pct[2024]:.1f}%；"
          f"若用 Kaggle 原始文件（官方口径）则是 46.1% -> 46.8% -> 49.8%")
    print(f"2) 选举人票（州级口径）：2016 特朗普 {ev_table[2016][0]} 张 -> "
          f"2020 {ev_table[2020][0]} 张（输）-> 2024 {ev_table[2024][0]} 张（大胜）；"
          f"官方认证为 304 / 232 / 312 张")
    up = wide.loc[wide['swing_2016_2024'].idxmax()]
    down = wide.loc[wide['swing_2016_2024'].idxmin()]
    print(f"3) 2016->2024 摆动最大：{up['state']}（+{up['swing_2016_2024']:.1f}pp），"
          f"摆离最多：{down['state']}（{down['swing_2016_2024']:.1f}pp）（含第三方口径）")
    if r > 0.15:
        print(f'4) 人口关联：r={r:.3f}，人口增长越快的州越偏向特朗普。')
    elif r < -0.15:
        print(f'4) 人口关联：r={r:.3f}，人口增长越快的州越偏向民主党。')
    else:
        print(f'4) 人口关联：r={r:.3f}，州级人口增长与摆动关系较弱（|r|<0.15）。')
    print('5) 口径提醒：本程序用 Kaggle 文件的含第三方口径；第一个程序用两党口径；'
          '同一现象两种口径数字不同，报告里必须写清楚。')


# ============================================================
# 主流程
# ============================================================
def main():
    print('项目根目录：', BASE)
    matches = list(KAGGLE_DIR.glob('*presidential_election_by_state*.csv')) if KAGGLE_DIR.exists() else []
    if len(matches) < 3:
        print('[提示] data/kaggle_president/ 里缺少三个按州数据文件！')
        print('[提示] 解决办法 1：先运行  py -3.14 build_kaggle_style_data.py  生成重建版；')
        print('[提示] 解决办法 2：让找数据的同学从 Kaggle 下载 trump-presidential-'
              'election-and-political-analysis 数据集，把 01/02/03 三个 CSV 放进该文件夹。')
        sys.exit(1)
    long = step1_read()
    long = step2_clean(long)
    wide, fingerprints = step3_metrics(long)
    piv, ev_table = step3_flip_and_ev(long)
    wide, r = step4_population(wide)
    step5_charts(wide, ev_table, piv)
    step6_export(wide, piv, ev_table)
    step7_conclusions(wide, ev_table, r)
    if not args.no_show:
        plt.show()
    print('\n全部完成！结果文件都在：', OUT)
    print(f'本次运行日志已保存：{LOG_PATH}（如有问题，把这个文件发给 AI 助手）')


def _pause():
    """出错时暂停，防止双击运行时窗口一闪而过。"""
    try:
        input('\n[按回车键关闭窗口]（在终端里运行的话，按回车返回命令行）')
    except EOFError:
        pass


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('\n' + '!' * 66)
        print('程序中途出错！完整错误信息如下（已同步写入日志文件）：')
        traceback.print_exc()
        print('!' * 66)
        print(f'[排查提示] 日志文件位置：{LOG_PATH}')
        print('[排查提示] 把整个日志文件发给 AI 助手即可定位问题。')
        print('[排查提示] 最常见原因：')
        print('           1) 没装依赖 -> py -3.14 -m pip install -r requirements.txt')
        print('           2) 用错解释器 -> 用 py -3.14 运行，别用 python')
        print('           3) 缺数据文件 -> 先运行 build_kaggle_style_data.py 或 download_data.py')
        _pause()
        sys.exit(1)
