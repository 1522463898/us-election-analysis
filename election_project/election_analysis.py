# -*- coding: utf-8 -*-
"""
美国三届总统大选县级数据对比分析（2016 / 2020 / 2024）
====================================================

【项目背景】（对应课程作业要求）
    用 Kaggle 公开的美国总统大选县级得票数据，对比特朗普参加的三届大选：
      2016 特朗普 vs 希拉里（特朗普赢）
      2020 特朗普 vs 拜登（特朗普输）
      2024 特朗普 vs 哈里斯（特朗普赢）
    完整流程：读数据 -> 数据清洗（处理缺失值） -> 计算对比指标 -> 画图 -> 导出结果。

【数据字段】满足老师要求的 "州、县、候选人得票、人口指标"：
      州：state_name / state_abbr
      县：county_name
      候选人得票：votes_dem（民主党候选人票数）、votes_gop（特朗普票数）、total_votes（总票数）
      人口指标：pop_2020 / pop_2024（美国人口普查局县级人口估计），由此派生人口增长率、投票率

【对比指标】
      1. 州级：特朗普两党得票率（%）三届对比 + 同一州两次大选之间的摆动（百分点变化）
      2. 县级：同一县两次大选的特朗普摆动（百分点），找出"红移/蓝移"最大的县、翻红/翻蓝的县
      3. 人口：县级人口增长率与摆动的相关性；各州投票率

【运行环境】
      Windows 11 + Python 3.14（实测 3.14.6 + pandas 3.1.1 + matplotlib 3.11.2 + openpyxl 3.1.5 通过）
      安装依赖：py -3.14 -m pip install -r requirements.txt
      运行方式：py -3.14 election_analysis.py          （弹窗显示图表）
                py -3.14 election_analysis.py --no-show （只保存 PNG，不弹窗，适合自动演示）

【数据来源】（已下载到 data/ 文件夹，离线可跑）
      县级得票：github.com/tonmcg/US_County_Level_Election_Results_08-24（Kaggle 同源数据集）
      人口估计：美国人口普查局 www2.census.gov（co-est2020 / co-est2024 县级人口估计）

【口径说明】
      "两党得票率" = 特朗普票 / (特朗普票 + 民主党候选人票)。
      之所以不用 总票数 作分母，是因为三届大选第三方候选人得票率不同（2016 年约翰逊约 3%、
      2020 年约 1%、2024 年更低），用两党口径对比才能剔除第三方干扰，聚焦"川普 vs 民主党"。

【与两个参考项目的关系】
      参考 pandas--main/美国选民总统.ipynb：借鉴其"合并多张表 + fillna 缺失值处理 +
      groupby 分组聚合 + 柱状图/饼图"的套路（注意：参考项目里 fillna(method='bfill')
      这种写法在 pandas 3.x 已被删除，本项目全部改用新写法）。
      参考 us-presendential-polls.ipynb：借鉴其"同一州/县两届得票率对比"的思路，
      并把对象从"民调"换成"正式得票结果"。
"""

# ============================================================
# 第 0 步：环境准备
# 【这一段在干什么】
#   1) 命令行参数 --no-show：自动演示时只存图不弹窗；
#   2) 设置 matplotlib 显示中文：Windows 上 matplotlib 默认字体不含汉字，
#      必须指定微软雅黑/黑体，否则图上的中文会变成一个个小方框；
#   3) 中文负号：默认字体下负号也会显示异常，这里一并关掉特殊负号渲染。
# ============================================================
import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description='美国三届大选县级数据对比分析')
parser.add_argument('--no-show', action='store_true', help='不弹窗显示图表，只保存 PNG')
args = parser.parse_args()

# ============================================================
# 日志导出（本次新增）
# 【这一段在干什么】
#   程序打印的所有内容（包括报错信息）同时写进 output/运行日志.txt。
#   用处：程序在别人电脑上跑不起来时不用截图——把这个日志文件发给
#   AI 助手（或老师），就能定位问题。每次运行在日志末尾追加，带时间戳。
# ============================================================
import traceback
from datetime import datetime

BASE = Path(__file__).resolve().parent   # 项目根目录（脚本放在哪，哪就是根目录）
DATA = BASE / 'data'                     # 原始数据文件夹
OUT = BASE / 'output'                    # 结果输出文件夹
OUT.mkdir(exist_ok=True)                 # 没有就创建
LOG_PATH = OUT / '运行日志.txt'          # 日志文件（出问题就发这个）


class _Tee:
    """把同一份文本同时写到多个流：控制台 + 日志文件。"""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for s in self.streams:
            try:
                s.write(text)
            except Exception:
                pass          # 某一路写失败（如控制台编码问题）不影响另一路
        return len(text)

    def flush(self):
        for s in self.streams:
            try:
                s.flush()
            except Exception:
                pass


_console_out, _console_err = sys.stdout, sys.stderr      # 记住原来的控制台流
_logfile = open(LOG_PATH, 'a', encoding='utf-8')
_logfile.write('\n\n' + '=' * 70
               + f'\n本次运行：{datetime.now():%Y-%m-%d %H:%M:%S}'
               + f'\nPython 解释器：{sys.executable}（版本 {sys.version.split()[0]}）'
               + '\n' + '=' * 70 + '\n')
_logfile.flush()
sys.stdout = _Tee(_console_out, _logfile)   # print() -> 控制台 + 日志
sys.stderr = _Tee(_console_err, _logfile)   # 报错信息 -> 控制台 + 日志


def check_dependencies():
    """【这一段在干什么】先检查第三方库装没装，没装就给中文修复指引再退出。
    最常见的翻车原因：电脑里有多个 Python，用错了那个（比如敲 python
    结果用的是另一个没装 pandas 的 3.13）。本机正确的运行方式：
    py -3.14 election_analysis.py 或双击 一键运行.bat
    """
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
    print(f'[原因] 当前解释器是 {sys.executable}（版本 {sys.version.split()[0]}），它没装这些库。')
    print('[修复] 第 1 步，安装依赖（在本项目文件夹里执行）：')
    print('           py -3.14 -m pip install -r requirements.txt')
    print('[修复] 第 2 步，用 py -3.14 运行：')
    print('           py -3.14 election_analysis.py')
    print('[修复] 或者直接双击 一键运行.bat（自动选对 Python 并保持窗口不关闭）。')
    print(f'[日志] 本次信息已写入：{LOG_PATH}（把它发给 AI 助手即可远程诊断）')
    return False


if not check_dependencies():
    try:
        input('\n按回车键关闭窗口...')
    except EOFError:
        pass
    sys.exit(1)

# 依赖齐了才继续 import（缺库时给的是上面的中文指引，而不是天书报错）
import numpy as np
import pandas as pd
import matplotlib

if args.no_show:
    matplotlib.use('Agg')  # Agg 后端：不出窗口，直接渲染到文件（服务器/自动脚本用）
import matplotlib.pyplot as plt

# matplotlib 全局中文字体设置（Windows 11 自带微软雅黑和黑体）
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False   # 让负号正常显示

# pandas 打印选项：控制台里看得更全（演示/录屏时更直观）
pd.set_option('display.width', 200)
pd.set_option('display.max_columns', 60)

# 三届大选的候选人对照（votes_gop 是共和党=特朗普，votes_dem 是民主党候选人）
CANDIDATES = {2016: ('Clinton 希拉里', 'Trump 特朗普'),
              2020: ('Biden 拜登', 'Trump 特朗普'),
              2024: ('Harris 哈里斯', 'Trump 特朗普')}
YEARS = [2016, 2020, 2024]

# 老师点名的几个摇摆州（近几年决定胜负的州），画图重点展示
SWING_STATES = ['Pennsylvania', 'Georgia', 'Wisconsin', 'Michigan',
                'North Carolina', 'Arizona', 'Nevada']

# 州名全称 -> 两字母缩写 对照表。
# 【为什么要它】2016 文件里州是缩写（PA），2020/2024 文件里是全称（Pennsylvania），
# 要把三种数据合到一张表里，必须先统一成一种写法。
STATE_NAME_TO_ABBR = {
    'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR',
    'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE',
    'District of Columbia': 'DC', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI',
    'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA',
    'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME',
    'Maryland': 'MD', 'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN',
    'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE',
    'Nevada': 'NV', 'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM',
    'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH',
    'Oklahoma': 'OK', 'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI',
    'South Carolina': 'SC', 'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX',
    'Utah': 'UT', 'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA',
    'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY'}
ABBR_TO_NAME = {v: k for k, v in STATE_NAME_TO_ABBR.items()}


def banner(n, title):
    """打印分步标题，让运行过程一目了然（录屏讲解时按这个顺序讲即可）。"""
    print('\n' + '=' * 64)
    print(f'第 {n} 步：{title}')
    print('=' * 64)


def read_csv_auto(path, **kw):
    """
    【这一段在干什么】自动尝试多种编码读 CSV。
    Windows 下中文环境常见 GBK / UTF-8 混用，人口普查文件里还有西班牙语地名
    （如新墨西哥州 Doña Ana County），一次读不对就会 UnicodeDecodeError，
    所以按常见编码逐个尝试，哪个成功用哪个，并打印出来。
    """
    for enc in ('utf-8', 'utf-8-sig', 'cp1252', 'gbk'):
        try:
            df = pd.read_csv(path, encoding=enc, **kw)
            print(f'  已读取 {path.name}（编码 {enc}，{len(df)} 行）')
            return df
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f'{path.name} 所有常见编码都读取失败')


# ============================================================
# 第 1 步：读取三届县级得票数据
# 【这一段在干什么】
#   把 data/ 里的 2016/2020/2024 三个 CSV 分别读进来。
#   注意两个细节：
#   1) FIPS（联邦信息处理标准代码，一个县一个 5 位编号）必须按"字符串"读！
#      如果按数字读，阿拉巴马州 01001 会变成 1001，前导零丢失后就匹配不上；
#   2) 2016 文件第一列是没有列名的序号列，用 index_col=0 直接跳过它。
# ============================================================
def load_year(year):
    """读某一年的县级结果，并统一改列名。返回统一的 8 列表。"""
    if year == 2016:
        df = read_csv_auto(DATA / '2016_US_County_Level_Presidential_Results.csv',
                           index_col=0, dtype={'combined_fips': str})
        # 2016 的列名和后两届不同：combined_fips -> fips
        df = df.rename(columns={'combined_fips': 'fips'})
        # 2016 只有州缩写，补一列州全称（用上面准备的对照表反查）
        df['state_name'] = df['state_abbr'].map(ABBR_TO_NAME)
    else:
        df = read_csv_auto(DATA / f'{year}_US_County_Level_Presidential_Results.csv',
                           dtype={'county_fips': str})
        # 2020/2024 的列名：county_fips -> fips，state_name 同时补缩写列
        df = df.rename(columns={'county_fips': 'fips'})
        df['state_abbr'] = df['state_name'].map(STATE_NAME_TO_ABBR)

    df['year'] = year  # 打上"届"的标签，后面合并成长表后靠它区分年份
    cols = ['year', 'fips', 'state_name', 'state_abbr', 'county_name',
            'votes_dem', 'votes_gop', 'total_votes']
    return df[cols]


def step1_read():
    banner(1, '读取三届县级得票数据')
    frames = [load_year(y) for y in YEARS]
    for y, f in zip(YEARS, frames):
        dem, gop = CANDIDATES[y]
        print(f'  {y} 年：{len(f)} 行，民主党 {dem} / 共和党 {gop}')
    return pd.concat(frames, ignore_index=True)   # 三届纵向拼成一张"长表"


# ============================================================
# 第 2 步：数据清洗（重点步骤：处理缺失值 + 修正三类数据坑）
# 【这一段在干什么】
#   原始数据"脏"的地方以及我们的处理：
#   a) 2016 文件的票数是小数字符串（"93003.0"），必须转成数值才能加减；
#   b) 2016 文件 FIPS 只有 4 位（如 AK 是 2013），要补齐成 5 位（02013），
#      否则和人口普查表按 FIPS 合并时对不上号；
#   c) 2016 年阿拉斯加的 29 行其实是"全州总数"被复制了 29 份——不是 29 个县
#      的真实结果！县级对比时必须剔除，州级统计只保留一行，否则全州票数会
#      被放大 29 倍；
#   d) 缺失值：先统计各列缺失情况，票数列缺失填 0（未报告视为 0 票），
#      总票数为 0 的县得票率记为缺失，不参与比例计算（避免除零）；
#   e) 2024 年康涅狄格州不再用老县，改用 9 个"规划区"（FIPS 09110~09190），
#      和 2016/2020 的老县码（09001~09015）对不上，县级跨 2024 对比时剔除该州；
#   f) 数据质量自检：用得票数重算比例，和文件自带的 per_gop 对比，
#      误差极小才说明我们解析对了。
# ============================================================
def step2_clean(long):
    banner(2, '数据清洗：统一格式、处理缺失值、修正特殊州')

    # --- 2.1 数值类型转换：票数列都是字符串，转成数值 ---
    # 【这一段在干什么】把 "93003.0" 这样的字符串变成数字 93003.0，
    # errors='coerce' 表示转不了的（脏数据）变成 NaN，交给下一步统一处理。
    for c in ['votes_dem', 'votes_gop', 'total_votes']:
        bad_before = long[c].isna().sum()
        long[c] = pd.to_numeric(long[c], errors='coerce')
        print(f'  [2.1] 列 {c} 转数值：原有缺失/异常 {bad_before} 个')

    # --- 2.2 FIPS 补齐 5 位 ---
    # 【这一段在干什么】zfill(5) 给位数不足的编号前面补 0：
    # '2013' -> '02013'，'9001' -> '09001'。这是县匹配的关键钥匙。
    len_before = long['fips'].str.len().value_counts().to_dict()
    long['fips'] = long['fips'].str.zfill(5)
    print(f'  [2.2] FIPS 补零前位数分布 {len_before} -> 现在全部 5 位')

    # --- 2.3 缺失值统计与处理 ---
    # 【这一段在干什么】先看哪些列缺、缺多少（isna().sum()），
    # 再决定怎么补：票数缺失填 0 是业务上合理的（没有记录=没人投）；
    # 但"得票率"这类比例不能乱填，先算出来，分母为 0 的记 NaN。
    print('  [2.3] 各列缺失值数量：')
    miss = long[['votes_dem', 'votes_gop', 'total_votes']].isna().sum()
    print(miss.to_string().replace('\n', '\n        '))
    n_filled = int(long[['votes_dem', 'votes_gop']].isna().sum().sum())
    long[['votes_dem', 'votes_gop']] = long[['votes_dem', 'votes_gop']].fillna(0)
    print(f'  [2.3] 票数缺失共 {n_filled} 个，已填 0（未报告视为 0 票）')

    # 总票数缺失或为 0 的县：得票率没有意义，记 NaN（之后自动不参与对比）
    zero_votes = (long['total_votes'].fillna(0) <= 0)
    print(f'  [2.3] 总票数为 0/缺失的记录 {int(zero_votes.sum())} 条，得票率记为缺失')

    # --- 2.4 计算得票率（清洗后的派生指标） ---
    # 【这一段在干什么】两种口径都算：
    #   trump_share_tp  两党口径：Trump / (Trump + 民主党) —— 主指标，剔除第三方干扰
    #   trump_share_all 全票口径：Trump / total_votes —— 参考指标，含第三方
    # np.where 是"如果...否则..."的向量化写法，总票数<=0 时给 NaN，避免除零。
    two_party = long['votes_gop'] + long['votes_dem']
    long['trump_share_tp'] = np.where(two_party > 0,
                                      long['votes_gop'] / two_party, np.nan)
    long['trump_share_all'] = np.where(long['total_votes'] > 0,
                                       long['votes_gop'] / long['total_votes'], np.nan)
    # 胜者标记：R=特朗普赢，D=民主党赢，N=无有效数据
    long['winner'] = np.where(long['trump_share_tp'].isna(), 'N',
                              np.where(long['trump_share_tp'] > 0.5, 'R', 'D'))

    # --- 2.5 修正阿拉斯加 2016 的"全州复制行" ---
    # 【这一段在干什么】2016 数据里 AK 的 29 行票数完全一样（都是全州总数），
    # 这是原始数据的缺陷。处理：只留第一行当"州级汇总行"（改名提醒），
    # 其余 28 行删掉。这样：州级合计正确（只算一次），县级对比不受骗。
    ak16 = (long['year'] == 2016) & (long['state_abbr'] == 'AK')
    n_ak_dup = int(ak16.sum())
    if n_ak_dup > 1:
        keep = long[ak16].head(1).copy()          # 留第一行
        keep['county_name'] = 'Alaska 全州汇总行(原数据重复行已去重)'
        long = pd.concat([long[~ak16], keep], ignore_index=True)   # 其余删除
        print(f'  [2.5] 阿拉斯加 2016：原数据把全州总数复制了 {n_ak_dup} 行，'
              f'已去重保留 1 行（县级分析将排除 AK）')

    # --- 2.6 重新检查 2016 年解析质量 ---
    # 【这一段在干什么】自己重算的得票率 vs 文件自带的 per_gop，
    # 两者最大差值只有 1e-6 量级，证明票数解析、补零都没搞错。
    return long


def validate_2016(long):
    """用 2016 文件自带的 per_gop 验证我们的解析（质量自检）。"""
    raw16 = read_csv_auto(DATA / '2016_US_County_Level_Presidential_Results.csv',
                          index_col=0, dtype={'combined_fips': str})
    raw16['fips'] = raw16['combined_fips'].str.zfill(5)
    raw16['votes_gop'] = pd.to_numeric(raw16['votes_gop'], errors='coerce')
    raw16['total_votes'] = pd.to_numeric(raw16['total_votes'], errors='coerce')
    raw16['per_gop_calc'] = raw16['votes_gop'] / raw16['total_votes']
    raw16['per_gop_ref'] = pd.to_numeric(raw16['per_gop'], errors='coerce')
    diff = (raw16['per_gop_calc'] - raw16['per_gop_ref']).abs().max()
    print(f'  [2.6] 2016 自检：重算得票率与文件自带值最大差 {diff:.2e}（应接近 0）')
    return diff


# ============================================================
# 第 3 步：读取并合并人口数据
# 【这一段在干什么】
#   人口普查文件是"州+县"两列编号，先过滤出县级记录（SUMLEV=050），
#   把两列编号拼成 5 位 FIPS，再和得票表按 FIPS 合并（merge）。
#   这里有两处"合并不上"是正常的，属于缺失值处理的一部分：
#   - AK 的选区编号（02901 等）不是真县，人口表里没有 —— 县级指标中排除 AK；
#   - CT 老县（09001~09015）在 2024 人口表中已换成规划区（09110 等），
#     所以老县 2024 人口缺失 —— 人口增长指标自动跳过这些县。
#   合并完统计"没匹配上人口"的县，让大家看到缺失值从哪来、怎么处理。
# ============================================================
def step3_population(long):
    banner(3, '读取人口普查数据并与得票表合并')

    # --- 3.1 读两份人口表，过滤县级行，拼 FIPS ---
    c20 = read_csv_auto(DATA / 'co-est2020-alldata.csv', dtype=str)
    c20 = c20[c20['SUMLEV'] == '050'].copy()      # SUMLEV=050 表示"县"这一级
    c20['fips'] = c20['STATE'].str.zfill(2) + c20['COUNTY'].str.zfill(3)
    pop20 = c20[['fips', 'STNAME', 'CTYNAME', 'POPESTIMATE2020']].rename(
        columns={'STNAME': 'state_name', 'CTYNAME': 'county_name_census',
                 'POPESTIMATE2020': 'pop_2020'})
    pop20['pop_2020'] = pd.to_numeric(pop20['pop_2020'], errors='coerce')

    c24 = read_csv_auto(DATA / 'co-est2024-alldata.csv', dtype=str)
    c24 = c24[c24['SUMLEV'] == '050'].copy()
    c24['fips'] = c24['STATE'].str.zfill(2) + c24['COUNTY'].str.zfill(3)
    pop24 = c24[['fips', 'STNAME', 'POPESTIMATE2024']].rename(
        columns={'STNAME': 'state_name_24', 'POPESTIMATE2024': 'pop_2024'})
    pop24['pop_2024'] = pd.to_numeric(pop24['pop_2024'], errors='coerce')

    # --- 3.2 两份人口表合并成一张：老县口径 2020 + 新口径 2024 ---
    pop = pop20.merge(pop24, on='fips', how='outer')
    # CT 规划区在 2020 表里没有州名，用 2024 表的州名补上（列间缺失值互相填补）
    pop['state_name'] = pop['state_name'].fillna(pop.pop('state_name_24'))
    n_pop = len(pop)
    print(f'  [3.1] 人口表合并后共 {n_pop} 个县级单位'
          f'（含 CT 新规划区 {int(pop["fips"].str.startswith("091").sum())} 个）')

    # --- 3.3 与得票长表合并 ---
    # 【这一段在干什么】left join：得票表是主表，人口表查得到就填，查不到留 NaN。
    # 注意：人口表里也有 state_name 列，这里不带入，避免和得票表的重名列
    # 被自动改写成 state_name_x / state_name_y（合并表列名冲突是新手常兓）。
    before = len(long)
    long = long.merge(pop[['fips', 'county_name_census', 'pop_2020', 'pop_2024']],
                      on='fips', how='left')
    no_pop = long['pop_2020'].isna().sum()
    print(f'  [3.3] 合并后 {len(long)} 行（应等于合并前 {before}），'
          f'其中 {no_pop} 行没有人口（AK 选区编号等，县级指标中排除）')

    # --- 3.4 派生人口指标 ---
    # 【这一段在干什么】
    #   人口增长率(2020->2024) = (pop2024 - pop2020) / pop2020 * 100，后面算相关性用；
    #   投票率(近似) = 总票数 / 人口 —— 用"总人口"不是"合格选民"，是粗略代理指标；
    #   分母用与该届年份匹配的人口估计（2016/2020 用 pop_2020，2024 用 pop_2024）。
    #   2024 人口缺失的县（CT 老县）投票率自然为 NaN，后续计算会自动跳过。
    long['pop_growth_pct'] = (long['pop_2024'] - long['pop_2020']) / long['pop_2020'] * 100
    long['pop_match'] = np.where(long['year'] <= 2020, long['pop_2020'], long['pop_2024'])
    long['turnout'] = np.where(long['pop_match'] > 0,
                               long['total_votes'] / long['pop_match'] * 100, np.nan)
    # AK 的"县"行不是真县（2016 是全州总数、2020/2024 是州众议院选区编号），
    # 拿它算投票率/人口增长会得出荒唐数字，这里直接置为缺失（州级统计不受影响）。
    long.loc[long['state_abbr'] == 'AK', ['turnout', 'pop_growth_pct']] = np.nan
    return long, pop


# ============================================================
# 第 4 步：计算对比指标（本项目的核心）
# 【这一段在干什么】
#   指标 A（州级）：每个州 2016/2020/2024 的特朗普两党得票率，
#        再算三次"两两摆动"：得票率(后一届) - 得票率(前一届)，单位百分点。
#        这就是老师举例的"同一州特朗普得票率的变化"。
#   指标 B（县级）：同一县两届之间的摆动；统计"翻红县/翻蓝县"个数。
#   指标 C（人口）：县级人口增长率 vs 摆动的皮尔逊相关系数；各州投票率。
# ============================================================
COUNTY_PAIR_EXCLUDE = {
    # 县级两届配对时要剔除的州（原因见第 2 步 2.5/2.6 说明）：
    (2016, 2020): {'AK'},          # AK 两届口径完全对不上；CT 两年都是老县，保留
    (2020, 2024): {'AK', 'CT'},    # CT 2024 改用规划区，县级对应不上
    (2016, 2024): {'AK', 'CT'},
}


def step4_state_metrics(long, pop):
    """指标 A：州级三届得票率 + 摆动 + 人口/投票率。"""
    banner(4, '计算对比指标：州级摆动 / 县级摆动 / 人口关联')

    # --- 4.1 县 -> 州 汇总：州级得票就是本州所有县票数之和 ---
    # 【这一段在干什么】groupby(年份+州) 把县级票数加总成州级票数，
    # 命名聚合 agg(新名=('列','函数')) 写法清晰，是 pandas 推荐方式。
    agg = long.groupby(['year', 'state_abbr', 'state_name'], as_index=False).agg(
        votes_dem=('votes_dem', 'sum'),
        votes_gop=('votes_gop', 'sum'),
        total_votes=('total_votes', 'sum'))
    agg['trump_share_tp'] = agg['votes_gop'] / (agg['votes_gop'] + agg['votes_dem']) * 100
    agg['trump_share_all'] = agg['votes_gop'] / agg['total_votes'] * 100

    # 全国行：所有州票数加总（AK 已在第 2 步去重，所以这里不会重复计算）
    nat = agg.groupby('year', as_index=False).agg(
        votes_dem=('votes_dem', 'sum'), votes_gop=('votes_gop', 'sum'),
        total_votes=('total_votes', 'sum'))
    nat['trump_share_tp'] = nat['votes_gop'] / (nat['votes_gop'] + nat['votes_dem']) * 100
    # 数据质量软校验：和公开统计（维基百科认证结果口径）对比，差 2 个百分点内算正常。
    # 实测：2020/2024 的县级总和与官方认证结果只差 0.01%~0.02%，几乎一致；
    # 2016 这个 Kaggle/GitHub 数据集本身缺报了约 3%~5% 的票（见 README 数据质量说明），
    # 所以全国占比偏高约 0.57 个百分点，属数据源问题而非解析错误，报告里要说明。
    ref = {2016: 48.9, 2020: 47.7, 2024: 50.7}
    print('  [4.1] 全国特朗普两党得票率（计算值 vs 公开参考值）：')
    for _, r in nat.iterrows():
        ok = '√' if abs(r['trump_share_tp'] - ref[int(r['year'])]) < 2 else '×偏差过大!'
        print(f'        {int(r["year"])}: {r["trump_share_tp"]:.2f}%  vs 参考 {ref[int(r["year"])]}%  {ok}')

    # --- 4.2 把三届摆成一张"宽表"：每州一行，三届得票率并排 ---
    def year_cols(y):
        d = agg[agg['year'] == y][['state_abbr', 'state_name', 'trump_share_tp',
                                   'trump_share_all', 'total_votes']].copy()
        return d.rename(columns={'trump_share_tp': f'trump_share_{y}',
                                 'trump_share_all': f'trump_share_all_{y}',
                                 'total_votes': f'total_votes_{y}'}).drop(columns='state_name')
    state = year_cols(2016).merge(year_cols(2020), on='state_abbr') \
                          .merge(year_cols(2024), on='state_abbr') \
                          .merge(agg[agg['year'] == 2016][['state_abbr', 'state_name']],
                                 on='state_abbr')
    # --- 4.3 三组摆动（同一州得票率变化，老师要求的对比指标）---
    for y1, y2 in [(2016, 2020), (2020, 2024), (2016, 2024)]:
        state[f'swing_{y1}_{y2}'] = state[f'trump_share_{y2}'] - state[f'trump_share_{y1}']

    # --- 4.4 接上人口指标：人口普查表按州汇总后并入 ---
    # 【这一段在干什么】把县级人口按州加总（50 个州 + DC 都能加总：
    # CT 新老口径的 FIPS 不同但州名相同，按州名分组不受影响），
    # 算出各州人口增长率 2020->2024 和近似投票率（总票数/总人口）。
    pop_st = pop.groupby('state_name', as_index=False).agg(
        pop_2020=('pop_2020', 'sum'), pop_2024=('pop_2024', 'sum'))
    pop_st['pop_growth_pct'] = (pop_st['pop_2024'] - pop_st['pop_2020']) / pop_st['pop_2020'] * 100
    state = state.merge(pop_st, on='state_name', how='left')
    state['turnout_2020'] = state['total_votes_2020'] / state['pop_2020'] * 100
    state['turnout_2024'] = state['total_votes_2024'] / state['pop_2024'] * 100
    print('  [4.3] 2016->2024 摆动最大的 5 个州（百分点，正=向特朗普移动）：')
    top5 = state.nlargest(5, 'swing_2016_2024')[['state_name', 'swing_2016_2024']]
    print(top5.round(2).to_string(index=False))
    return state, nat


def step4_county_metrics(long):
    """指标 B：县级摆动 + 翻转统计。"""
    def one_pair(y1, y2):
        cols = ['fips', 'state_abbr', 'state_name', 'county_name',
                'trump_share_tp', 'winner', 'votes_gop', 'votes_dem', 'total_votes']
        a = long.loc[long['year'] == y1, cols].copy()
        b = long.loc[long['year'] == y2, cols].copy()
        # inner 合并：只保留两届都有结果的县（AK 选区自然对不上而被排除）
        m = a.merge(b, on='fips', suffixes=(f'_{y1}', f'_{y2}'), how='inner')
        excl = COUNTY_PAIR_EXCLUDE[(y1, y2)]
        m = m.loc[~m[f'state_abbr_{y1}'].isin(excl)].copy()
        # 摆动 = 后一届得票率 - 前一届得票率，换算成百分点
        m['swing_pp'] = (m[f'trump_share_tp_{y2}'] - m[f'trump_share_tp_{y1}']) * 100
        # 翻转标记：R->D（翻蓝） / D->R（翻红） / 无翻转
        w1, w2 = m[f'winner_{y1}'], m[f'winner_{y2}']
        m['flip'] = np.select(
            [(w1 == 'R') & (w2 == 'D'), (w1 == 'D') & (w2 == 'R')],
            ['R->D 翻蓝', 'D->R 翻红'], default='未翻转')
        return m

    pairs = {}
    for y1, y2 in [(2016, 2020), (2020, 2024), (2016, 2024)]:
        p = one_pair(y1, y2)
        pairs[(y1, y2)] = p
        n_flip = p['flip'].value_counts()
        flips = int(n_flip.get('D->R 翻红', 0) + n_flip.get('R->D 翻蓝', 0))
        print(f'  [4.4] {y1}->{y2} 县级对比 {len(p)} 县：'
              f'翻红 {n_flip.get("D->R 翻红", 0)} 个 / 翻蓝 {n_flip.get("R->D 翻蓝", 0)} 个'
              f'（共翻转 {flips} 个，剔除州 {sorted(COUNTY_PAIR_EXCLUDE[(y1, y2)])}）')
    print('  [4.4] 2020->2024 红移前 3 县：')
    t = pairs[(2020, 2024)].nlargest(3, 'swing_pp')[['county_name_2024', 'state_abbr_2020', 'swing_pp']]
    print(t.round(2).to_string(index=False))
    print('  [4.4] 2020->2024 蓝移前 3 县：')
    b = pairs[(2020, 2024)].nsmallest(3, 'swing_pp')[['county_name_2024', 'state_abbr_2020', 'swing_pp']]
    print(b.round(2).to_string(index=False))
    return pairs


def step4_population_metrics(long, pairs, pop):
    """指标 C：人口增长率 vs 摆动的相关性。"""
    # 给 2020->2024 县级摆动表接上两届人口（按 FIPS 左连接，AK/CT 缺口保留 NaN）
    m = pairs[(2020, 2024)].merge(pop[['fips', 'pop_2020', 'pop_2024']],
                                  on='fips', how='left')
    # 只保留人口数据齐全的县，再算皮尔逊相关系数（-1~1，越接近 1 越正相关）
    sub = m.dropna(subset=['pop_2020', 'pop_2024']).copy()
    sub['pop_growth_pct'] = (sub['pop_2024'] - sub['pop_2020']) / sub['pop_2020'] * 100
    r = float(np.corrcoef(sub['pop_growth_pct'], sub['swing_pp'])[0, 1])
    print(f'  [4.5] 县级人口增长率(2020->2024) vs 特朗普摆动(2020->2024)：'
          f'皮尔逊相关系数 r = {r:.3f}（n={len(sub)} 县）')
    return r, sub


# ============================================================
# 第 5 步：画图（有图有真相！）
# 【这一段在干什么】
#   四张图全部自动保存为 PNG 到 output/ 文件夹：
#   图1 三届县级得票率分布直方图 —— 看“两极分化”是否加深；
#   图2 摇摆州分组柱状图 —— 老师要求重点关注的 PA/GA/WI/MI/NC/AZ/NV；
#   图3 县级摆动 Top15 —— 哪些县在 2020->2024 大幅倒向特朗普 / 民主党；
#   图4 人口增长率 vs 摆动散点图 —— 回答“增长快的县更红还是更蓝”。
# ============================================================
def step5_charts(long, state, nat, pairs, r, corr_sub):
    banner(5, '画图：四张对比图（PNG 保存到 output/ 文件夹）')

    colors = {2016: '#4C72B0', 2020: '#DD8452', 2024: '#55A868'}

    # ---- 图 1：三届县级得票率分布直方图 ----
    # 【这一段在干什么】把每届每个县的两党得票率画成直方图叠加对比。
    # 剔除 AK（它没有真实县级数据，见第 2 步说明）；50% 线是胜负分界线。
    fig1, ax = plt.subplots(figsize=(10, 6))
    for y in YEARS:
        d = long.loc[(long['year'] == y) & (long['state_abbr'] != 'AK'),
                     'trump_share_tp'].dropna() * 100
        ax.hist(d, bins=np.arange(0, 101, 4), alpha=0.5, color=colors[y], label=f'{y} 年')
    ax.axvline(50, color='gray', ls='--', lw=1)
    ax.set_title('图1：三届大选县级特朗普两党得票率分布（不含 AK）')
    ax.set_xlabel('特朗普两党得票率（%）')
    ax.set_ylabel('县个数')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    fig1.tight_layout()
    fig1.savefig(OUT / '图1_三届县级得票率分布.png', dpi=150, bbox_inches='tight')

    # ---- 图 2：摇摆州三届对比分组柱状图 ----
    # 【这一段在干什么】把 7 个摇摆州 + 全国 的三届得票率放在一起比，
    # 一眼看出哪个州在哪一届被特朗普拿下/丢掉。
    ss = state.loc[state['state_name'].isin(SWING_STATES),
                   ['state_name', 'trump_share_2016', 'trump_share_2020', 'trump_share_2024']]
    ss = ss.sort_values('trump_share_2024', ascending=False)
    nat_map = {y: float(nat.loc[nat['year'] == y, 'trump_share_tp'].iat[0]) for y in YEARS}
    nat_add = pd.DataFrame([{'state_name': '全国 US',
                             'trump_share_2016': nat_map[2016],
                             'trump_share_2020': nat_map[2020],
                             'trump_share_2024': nat_map[2024]}])
    ss = pd.concat([ss, nat_add], ignore_index=True)
    fig2, ax = plt.subplots(figsize=(13, 7))
    x = np.arange(len(ss))
    w = 0.26
    b1 = ax.bar(x - w, ss['trump_share_2016'], w, label='2016', color=colors[2016])
    b2 = ax.bar(x, ss['trump_share_2020'], w, label='2020', color=colors[2020])
    b3 = ax.bar(x + w, ss['trump_share_2024'], w, label='2024', color=colors[2024])
    for bars in (b1, b2, b3):
        ax.bar_label(bars, fmt='%.1f', fontsize=8)
    ax.axhline(50, color='gray', ls='--', lw=1)
    # 坐标轴从 40% 开始而不是 0：三届都在 47~53% 之间，从 0 画看不出差异。
    # 注意：截断坐标轴会放大视觉差异，正式报告里要说明（这也是图表素养考点）。
    ax.set_ylim(40, 62)
    ax.set_xticks(x)
    ax.set_xticklabels(ss['state_name'], fontsize=9)
    ax.set_title('图2：摇摆州特朗普两党得票率三届对比（%），虚线=50% 胜负线')
    ax.set_ylabel('特朗普两党得票率（%）')
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    fig2.tight_layout()
    fig2.savefig(OUT / '图2_摇摆州三届对比.png', dpi=150, bbox_inches='tight')

    # ---- 图 3：县级摆动 Top15（2020 -> 2024） ----
    # 【这一段在干什么】摆动=后一届得票率-前一届得票率（百分点）。
    # 左图红移前 15 名（大幅倒向特朗普），右图蓝移前 15 名（倒向民主党）。
    p = pairs[(2020, 2024)].copy()
    p['label'] = p['county_name_2024'] + ' (' + p['state_abbr_2020'] + ')'
    top = p.nlargest(15, 'swing_pp')
    bot = p.nsmallest(15, 'swing_pp')
    fig3, axes = plt.subplots(1, 2, figsize=(15, 8))
    axes[0].barh(top['label'][::-1], top['swing_pp'][::-1], color='#C0392B')
    axes[0].set_title('红移 Top15（倒向特朗普）')
    axes[1].barh(bot['label'][::-1], bot['swing_pp'][::-1], color='#2B6CB0')
    axes[1].set_title('蓝移 Top15（倒向民主党）')
    for a in axes:
        a.axvline(0, color='gray', lw=1)
        a.grid(axis='x', alpha=0.3)
        a.set_xlabel('摆动（百分点）')
    fig3.suptitle('图3：县级特朗普得票率摆动 2020 -> 2024（百分点）', fontsize=13)
    fig3.tight_layout()
    fig3.savefig(OUT / '图3_县级摆动Top15_2020_2024.png', dpi=150, bbox_inches='tight')

    # ---- 图 4：人口增长率 vs 摆动 散点图 ----
    # 【这一段在干什么】每个点是一个县：横轴=2020->2024 人口增长率，
    # 纵轴=同期特朗普摆动。相关系数 r 标在标题上，回答“增长快的县更红吗”。
    fig4, ax = plt.subplots(figsize=(10, 7))
    ax.scatter(corr_sub['pop_growth_pct'], corr_sub['swing_pp'], s=8, alpha=0.35, color='#444444')
    ax.axhline(0, color='gray', lw=1)
    ax.axvline(0, color='gray', lw=1)
    xlo, xhi = np.nanpercentile(corr_sub['pop_growth_pct'], [1, 99])
    ax.set_xlim(max(-20, xlo - 2), min(40, xhi + 2))   # 掐掉极端县，保证主体可读
    ax.set_title(f'图4：县级人口增长率 vs 特朗普摆动（2020->2024），相关系数 r={r:.3f}')
    ax.set_xlabel('人口增长率（%）')
    ax.set_ylabel('特朗普摆动（百分点）')
    ax.grid(alpha=0.3)
    fig4.tight_layout()
    fig4.savefig(OUT / '图4_人口增长与摆动散点.png', dpi=150, bbox_inches='tight')

    print('  已保存 4 张图：', *(f.name for f in sorted(OUT.glob('图*.png'))), sep='\n    ')


# ============================================================
# 第 6 步：导出结果
# 【这一段在干什么】
#   1) CSV 用 utf-8-sig 编码：这是带 BOM 的 UTF-8，Windows 上双击用 Excel 打开
#      中文不会乱码（用纯 UTF-8 的话 Excel 会按 GBK 猜编码，中文全变乱码）；
#   2) 再用 openpyxl 把几张表合进一个 xlsx 汇总文件（写报告/做 PPT 直接引用）。
# ============================================================
def step6_export(long, state, nat, pairs, r):
    banner(6, '导出结果：CSV + Excel 汇总（output/ 文件夹）')
    nat_map = {y: float(nat.loc[nat['year'] == y, 'trump_share_tp'].iat[0]) for y in YEARS}

    # --- 6.1 州级三届对比表（列名翻译成中文，报告里直接可用）---
    st = state.rename(columns={
        'state_abbr': '州缩写', 'state_name': '州名',
        'trump_share_2016': '特朗普两党得票率%_2016',
        'trump_share_2020': '特朗普两党得票率%_2020',
        'trump_share_2024': '特朗普两党得票率%_2024',
        'trump_share_all_2016': '含第三方得票率%_2016',
        'trump_share_all_2020': '含第三方得票率%_2020',
        'trump_share_all_2024': '含第三方得票率%_2024',
        'total_votes_2016': '总票数_2016', 'total_votes_2020': '总票数_2020',
        'total_votes_2024': '总票数_2024',
        'swing_2016_2020': '摆动pp_2016-2020', 'swing_2020_2024': '摆动pp_2020-2024',
        'swing_2016_2024': '摆动pp_2016-2024',
        'pop_2020': '2020人口估计', 'pop_2024': '2024人口估计',
        'pop_growth_pct': '人口增长率%', 'turnout_2020': '投票率%_2020',
        'turnout_2024': '投票率%_2024'}).round(2)
    st = st.sort_values('摆动pp_2016-2024', ascending=False)
    st.to_csv(OUT / '州级三届对比.csv', index=False, encoding='utf-8-sig')

    # --- 6.2 三组县级摆动表 ---
    pair_cn = {}
    for (y1, y2), p in pairs.items():
        c = p[[f'state_name_{y1}', f'county_name_{y2}', f'trump_share_tp_{y1}',
               f'trump_share_tp_{y2}', 'swing_pp', 'flip']].rename(columns={
            f'state_name_{y1}': '州名', f'county_name_{y2}': '县名',
            f'trump_share_tp_{y1}': f'特朗普两党得票率%_{y1}',
            f'trump_share_tp_{y2}': f'特朗普两党得票率%_{y2}',
            'swing_pp': f'摆动pp_{y1}-{y2}', 'flip': '翻转情况'}).round(2)
        c = c.sort_values(f'摆动pp_{y1}-{y2}', ascending=False)
        pair_cn[(y1, y2)] = c
        c.to_csv(OUT / f'县级摆动_{y1}-{y2}.csv', index=False, encoding='utf-8-sig')

    # --- 6.3 清洗后的县级长表（含人口、投票率），供后续绘图复用 ---
    lg = long[['year', 'state_name', 'state_abbr', 'county_name', 'votes_dem',
               'votes_gop', 'total_votes', 'trump_share_tp', 'trump_share_all',
               'pop_2020', 'pop_2024', 'pop_growth_pct', 'turnout']].copy()
    lg = lg.rename(columns={
        'year': '届', 'state_name': '州', 'state_abbr': '州缩写', 'county_name': '县',
        'votes_dem': '民主党候选人得票', 'votes_gop': '特朗普得票',
        'total_votes': '总票数', 'trump_share_tp': '特朗普两党得票率',
        'trump_share_all': '特朗普含第三方得票率', 'pop_2020': '2020人口估计',
        'pop_2024': '2024人口估计', 'pop_growth_pct': '人口增长率%', 'turnout': '投票率%'}).round(2)
    lg.to_csv(OUT / '清洗后县级长表_三届.csv', index=False, encoding='utf-8-sig')

    # --- 6.4 Excel 汇总（多工作表；没装 openpyxl 就跳过，不影响其它输出）---
    try:
        key = pd.DataFrame([
            ['全国特朗普两党得票率 2016/2020/2024（%）',
             f'{nat_map[2016]:.1f} / {nat_map[2020]:.1f} / {nat_map[2024]:.1f}'],
            ['2020->2024 县级翻红/翻蓝（个）', key_flip(pairs, (2020, 2024))],
            ['2016->2020 县级翻红/翻蓝（个）', key_flip(pairs, (2016, 2020))],
            ['人口增长率 vs 摆动 相关系数 r（2020->2024）', f'{r:.3f}'],
            ['口径说明', '两党得票率=特朗普票/(特朗普+民主党票)；县级对比剔除 AK、CT（原因见 README）'],
        ], columns=['指标', '数值'])
        with pd.ExcelWriter(OUT / '大选对比汇总.xlsx') as xw:
            st.to_excel(xw, sheet_name='州级三届对比', index=False)
            pair_cn[(2016, 2020)].to_excel(xw, sheet_name='县级摆动2016-2020', index=False)
            pair_cn[(2020, 2024)].to_excel(xw, sheet_name='县级摆动2020-2024', index=False)
            pair_cn[(2016, 2024)].to_excel(xw, sheet_name='县级摆动2016-2024', index=False)
            key.to_excel(xw, sheet_name='关键数字', index=False)
        print('  已生成 大选对比汇总.xlsx（5 个工作表）')
    except ImportError:
        print('  未安装 openpyxl，跳过 Excel 汇总（pip install openpyxl 后重跑即可）')
    print('  已生成 4 个 CSV：州级三届对比 / 县级摆动×3 / 清洗后县级长表')


def key_flip(pairs, yrs):
    """取出某届对的翻红/翻蓝县数量，拼成一行文字。"""
    vc = pairs[yrs]['flip'].value_counts()
    return f'{int(vc.get("D->R 翻红", 0))} / {int(vc.get("R->D 翻蓝", 0))}'


# ============================================================
# 第 7 步：打印结论摘要
# 【这一段在干什么】把所有计算结果收敛成几条“人话”结论，
# 课程报告、PPT 和录屏解说可以直接引用这些数字。
# ============================================================
def step7_conclusions(state, nat, pairs, r):
    banner(7, '结论摘要（可直接写进课程报告 / PPT）')
    nat_map = {y: float(nat.loc[nat['year'] == y, 'trump_share_tp'].iat[0]) for y in YEARS}
    print(f"1) 全国特朗普两党得票率：2016 {nat_map[2016]:.1f}% -> 2020 {nat_map[2020]:.1f}%"
          f" -> 2024 {nat_map[2024]:.1f}%（先跌后涨，2024 年达到三届最高）")

    print('2) 七个摇摆州三届变化（2016 -> 2020 -> 2024，%）：')
    ss = state[state['state_name'].isin(SWING_STATES)].sort_values('swing_2020_2024', ascending=False)
    for _, row in ss.iterrows():
        print(f"   {row['state_name']:<15} {row['trump_share_2016']:5.1f} -> "
              f"{row['trump_share_2020']:5.1f} -> {row['trump_share_2024']:5.1f}")

    up = state.loc[state['swing_2016_2024'].idxmax()]
    down = state.loc[state['swing_2016_2024'].idxmin()]
    print(f"3) 2016->2024 八年尺度：向特朗普摆动最多的是 {up['state_name']}"
          f"（+{up['swing_2016_2024']:.1f}pp），"
          f"摆离特朗普最多的是 {down['state_name']}（{down['swing_2016_2024']:.1f}pp）")

    p = pairs[(2020, 2024)]
    t3 = p.nlargest(3, 'swing_pp')
    b3 = p.nsmallest(3, 'swing_pp')
    print('4) 2020->2024 红移前 3 县：'
          + ', '.join(f"{row['county_name_2024']}({row['state_abbr_2020']}) +{row['swing_pp']:.1f}pp"
                      for _, row in t3.iterrows()))
    print('   2020->2024 蓝移前 3 县：'
          + ', '.join(f"{row['county_name_2024']}({row['state_abbr_2020']}) {row['swing_pp']:.1f}pp"
                      for _, row in b3.iterrows()))
    vc = p['flip'].value_counts()
    print(f"5) 2020->2024 县级翻转：翻红 {vc.get('D->R 翻红', 0)} 个，"
          f"翻蓝 {vc.get('R->D 翻蓝', 0)} 个")
    if r > 0.15:
        print(f'6) 人口关联：r={r:.3f}，人口增长越快的县，越明显倒向特朗普。')
    elif r < -0.15:
        print(f'6) 人口关联：r={r:.3f}，人口增长越快的县，越明显倒向民主党。')
    else:
        print(f'6) 人口关联：r={r:.3f}，人口增长与摆动关系较弱（|r|<0.15）。')
    print('7) 口径提醒：全部用两党得票率（剔除第三方干扰）；AK、CT 县级口径特殊，'
          '州级正常、县级对比已剔除。')


# ============================================================
# 主流程：按第 0~7 步顺序执行
# 【这一段在干什么】把上面的步骤串起来跑通：
#   读数据 -> 清洗 -> 合并人口 -> 算指标 -> 画图 -> 导出 -> 打印结论。
#   最后 plt.show() 把四张图一起弹出（--no-show 时不弹）。
# ============================================================
def main():
    print('项目根目录：', BASE)
    long = step1_read()
    long = step2_clean(long)
    validate_2016(long)
    long, pop = step3_population(long)
    state, nat = step4_state_metrics(long, pop)
    pairs = step4_county_metrics(long)
    r, corr_sub = step4_population_metrics(long, pairs, pop)
    step5_charts(long, state, nat, pairs, r, corr_sub)
    step6_export(long, state, nat, pairs, r)
    step7_conclusions(state, nat, pairs, r)
    if not args.no_show:
        plt.show()
    print('\n全部完成！结果文件都在：', OUT)
    print(f'本次运行日志已保存：{LOG_PATH}（如有问题，把这个文件发给 AI 助手）')


def _pause():
    """【这一段在干什么】出错时暂停一下，防止双击运行时窗口一闪而过看不到报错。"""
    try:
        input('\n[按回车键关闭窗口]（在终端里运行的话，按回车返回命令行）')
    except EOFError:
        pass


if __name__ == '__main__':
    try:
        main()
    except Exception:
        # 【这一段在干什么】兑底错误处理：任何没预料到的错误都打印完整堆栈并进日志，
        # 再给三条最常见的排查提示，最后暂停窗口防止闪退。
        print('\n' + '!' * 66)
        print('程序中途出错！完整错误信息如下（已同步写入日志文件）：')
        traceback.print_exc()
        print('!' * 66)
        print(f'[排查提示] 日志文件位置：{LOG_PATH}')
        print('[排查提示] 把整个日志文件发给 AI 助手即可定位问题。')
        print('[排查提示] 最常见原因：')
        print('           1) 没装依赖 -> py -3.14 -m pip install -r requirements.txt')
        print('           2) 用错解释器 -> 用 py -3.14 运行，别用 python')
        print('           3) data/ 数据缺失 -> 先运行 download_data.py 重新下载')
        _pause()
        sys.exit(1)
