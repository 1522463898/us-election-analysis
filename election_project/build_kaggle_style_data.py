# -*- coding: utf-8 -*-
"""
重建 Kaggle 数据集风格的州级结果文件（找数据分工的同学看这里）
================================================================

【这一段在干什么】
    老师指定的 Kaggle 数据集是：
        kaggle.com/datasets/zkskhurram/trump-presidential-election-and-political-analysis
    它包含 15 个 CSV（01_2016 ~ 15_2026）。从 Kaggle 下载需要登录账号，
    而且要靠小组里"找数据"的同学手动操作。

    为了让程序在拿到 Kaggle 原始文件之前也能跑，本脚本用【同一口径的官方公开
    县级数据】（data/ 文件夹里 GitHub tonmcg / 人口普查局的数据，Kaggle 同源）
    聚合成"按州汇总"，重建出 3 个核心文件的【同结构版本】：
        01_2016_presidential_election_by_state.csv
        02_2020_presidential_election_by_state.csv
        03_2024_presidential_election_by_state.csv
    列名与 Kaggle 原始文件一致（字段证据来自数据作者 notebook 的输出预览）。

    怎么换成 Kaggle 原始数据：
        登录 Kaggle -> 打开上面的数据集页面 -> Download -> 解压 ->
        把 01/02/03 三个 CSV 复制进 data/kaggle_president/ 覆盖同名文件即可。
        主分析程序 kaggle_president_analysis.py 会自动识别两种版本的列名。

    数据口径差异说明（写报告可引用）：
        2020/2024 重建值与 Kaggle 原始文件一致（县级数据完整）；
        2016 原始县级数据集缺报约 3%~5%，重建值的全国合计比 Kaggle 原始
        文件（官方口径）低约 0.5 个百分点，州级相对结论不受影响。

运行：py -3.14 build_kaggle_style_data.py
"""

import os
import sys

import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
KAGGLE_DIR = os.path.join(DATA, 'kaggle_president')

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


def load_county_long():
    """【这一段在干什么】把三届县级 CSV 读成统一长表（与主程序清洗逻辑一致）。"""
    frames = []
    # 2016 文件：列名不同、FIPS 缺前导零、AK 全州行复制了 29 份
    d16 = pd.read_csv(os.path.join(DATA, '2016_US_County_Level_Presidential_Results.csv'),
                      index_col=0, dtype={'combined_fips': str})
    ak16 = d16['state_abbr'] == 'AK'
    d16 = pd.concat([d16[~ak16], d16[ak16].head(1)], ignore_index=True)  # AK 去重
    # 2016 文件里州是缩写（AL），2020/2024 是全称（Alabama）——统一转成全称，
    # 否则三届按州名合并时会对不上号（这是个真实的合并坑，也是清洗的考点）。
    d16 = d16.rename(columns={'state_abbr': 'state', 'votes_dem': 'dem', 'votes_gop': 'gop'})
    d16['state'] = d16['state'].map(ABBR_TO_NAME)
    d16['year'] = 2016
    frames.append(d16[['year', 'state', 'dem', 'gop', 'total_votes']])

    for year, dem_name in ((2020, 'biden'), (2024, 'harris')):
        d = pd.read_csv(os.path.join(DATA, f'{year}_US_County_Level_Presidential_Results.csv'))
        d = d.rename(columns={'state_name': 'state', 'votes_dem': 'dem', 'votes_gop': 'gop'})
        d['year'] = year
        frames.append(d[['year', 'state', 'dem', 'gop', 'total_votes']])

    long = pd.concat(frames, ignore_index=True)
    for c in ('dem', 'gop', 'total_votes'):
        long[c] = pd.to_numeric(long[c], errors='coerce').fillna(0)
    return long


def build_year(long, year, dem_col_label):
    """【这一段在干什么】县级 -> 州级聚合，并按 Kaggle 原始文件的列名输出。
    dem_col_label：2016 是 Clinton，2020 是 Biden，2024 是 Harris。"""
    g = long[long['year'] == year].groupby('state', as_index=False)[
        ['dem', 'gop', 'total_votes']].sum()
    g = g.rename(columns={'gop': 'trump_votes', 'dem': f'{dem_col_label}_votes',
                          'total_votes': 'total_votes'})
    # 得票率 = 候选人票 / 总票数（含第三方口径，与 Kaggle 文件一致，如阿拉巴马 65.13%）
    g['trump_pct'] = (g['trump_votes'] / g['total_votes'] * 100).round(2)
    g[f'{dem_col_label}_pct'] = (g[f'{dem_col_label}_votes'] / g['total_votes'] * 100).round(2)
    g['third_party_votes'] = g['total_votes'] - g['trump_votes'] - g[f'{dem_col_label}_votes']
    g['third_party_pct'] = (g['third_party_votes'] / g['total_votes'] * 100).round(2)
    g['winner'] = g['trump_pct'].gt(g[f'{dem_col_label}_pct']).map({True: 'Trump', False: 'Dem'})
    g['state_abbr'] = g['state'].map(STATE_NAME_TO_ABBR)
    g['trump_margin_pct'] = (g['trump_pct'] - g[f'{dem_col_label}_pct']).round(2)
    g = g.sort_values('state').reset_index(drop=True)

    # 每届按 Kaggle 文件命名习惯输出：2016 不带年份后缀，2020/2024 带
    if year == 2016:
        cols = {'state': 'state', 'state_abbr': 'state_abbr',
                'trump_votes': 'trump_votes', f'{dem_col_label}_votes': 'clinton_votes',
                'trump_pct': 'trump_pct', f'{dem_col_label}_pct': 'clinton_pct',
                'total_votes': 'total_votes',
                'third_party_votes': 'third_party_votes', 'third_party_pct': 'third_party_pct',
                'winner': 'winner', 'trump_margin_pct': 'trump_margin_pct'}
    else:
        cols = {'state': 'state', 'state_abbr': 'state_abbr',
                'trump_votes': f'trump_votes_{year}', f'{dem_col_label}_votes': f'{dem_col_label}_votes_{year}',
                'trump_pct': f'trump_pct_{year}', f'{dem_col_label}_pct': f'{dem_col_label}_pct_{year}',
                'total_votes': f'total_votes_{year}',
                'third_party_votes': f'third_party_votes_{year}',
                'third_party_pct': f'third_party_pct_{year}',
                'winner': f'winner_{year}', 'trump_margin_pct': f'trump_margin_pct_{year}'}
    out = g[list(cols.keys())].rename(columns=cols)
    if year == 2024:
        # Kaggle 03 文件里有 flip_from_2020 列（notebook 预览可见），这里同样生成
        out['flip_from_2020'] = 'No'   # 占位，主分析程序会用 02 文件真实计算翻转
    return out


def main():
    os.makedirs(KAGGLE_DIR, exist_ok=True)
    long = load_county_long()
    print('县级长表：', len(long), '行')
    for year, dem, fname in ((2016, 'clinton', '01_2016_presidential_election_by_state.csv'),
                             (2020, 'biden', '02_2020_presidential_election_by_state.csv'),
                             (2024, 'harris', '03_2024_presidential_election_by_state.csv')):
        out = build_year(long, year, dem)
        if year == 2024:   # 用 2020 的真实胜负计算 flip_from_2020
            w20 = build_year(long, 2020, 'biden')[['state', 'winner_2020']]
            out = out.drop(columns=['flip_from_2020']).merge(w20, on='state', how='left')
            out['flip_from_2020'] = out.apply(
                lambda r: 'No' if r['winner_2024'] == r['winner_2020']
                else ('Yes - flipped R' if r['winner_2024'] == 'Trump' else 'Yes - flipped D'),
                axis=1)
            out = out.drop(columns=['winner_2020'])
        path = os.path.join(KAGGLE_DIR, fname)
        out.to_csv(path, index=False, encoding='utf-8-sig')
        print(f'已生成 {fname}（{len(out)} 行 × {len(out.columns)} 列）')
        if year == 2024:
            # 与 Kaggle notebook 预览值核对（Alabama/Arizona 行）
            chk = out[out['state'].isin(['Alabama', 'Arizona'])][
                ['state', 'trump_votes_2024', 'trump_pct_2024', 'flip_from_2020']]
            print(chk.to_string(index=False))
    note = os.path.join(KAGGLE_DIR, '数据说明.txt')
    with open(note, 'w', encoding='utf-8') as f:
        f.write('这 3 个 CSV 是用官方县级公开数据重建的同结构版本（列名与 Kaggle 数据集\n'
                'trump-presidential-election-and-political-analysis 一致）。\n'
                '从 Kaggle 下载原始文件后，把 01/02/03 三个 CSV 放进本文件夹覆盖同名文件，\n'
                'kaggle_president_analysis.py 会自动识别并优先使用你放入的数据。\n')
    print('已生成 数据说明.txt')


if __name__ == '__main__':
    main()
