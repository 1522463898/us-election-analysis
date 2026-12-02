# -*- coding: utf-8 -*-
"""
数据下载辅助脚本（小组分工里"找数据"的同学用）
================================================

【这一段在干什么】
    把本项目需要的 5 个原始数据文件重新下载到 data/ 文件夹。
    正常情况下 data/ 里已经带了全套数据（离线可跑），这个脚本用于：
      1) 换电脑时快速重建数据；
      2) "找数据"的同学演示数据来源、写数据说明时使用。

【数据来源清单】
    县级得票（2016/2020/2024）：
        github.com/tonmcg/US_County_Level_Election_Results_08-24
        （Kaggle 上搜 "US County Level Presidential Results" 可找到同源数据集）
    人口普查估计：
        www2.census.gov 人口估计项目（co-est2020 / co-est2024）
    失业率（BLS，可选）：本机实测返回 HTTP 403（BLS 拒绝程序直接下载），
        需要的话在浏览器里打开 https://download.bls.gov/pub/time.series/la/
        手动下载 laucnty16.txt / laucnty20.txt / laucnty24.txt

运行：py -3.14 download_data.py
"""

import os
import sys
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')   # 保证重定向时中文输出不乱码

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

# 文件名 -> 下载地址（浏览器打不开 census 的地址时，直接把 URL 贴进浏览器也行）
FILES = {
    '2016_US_County_Level_Presidential_Results.csv':
        'https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2016_US_County_Level_Presidential_Results.csv',
    '2020_US_County_Level_Presidential_Results.csv':
        'https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2020_US_County_Level_Presidential_Results.csv',
    '2024_US_County_Level_Presidential_Results.csv':
        'https://raw.githubusercontent.com/tonmcg/US_County_Level_Election_Results_08-24/master/2024_US_County_Level_Presidential_Results.csv',
    'co-est2020-alldata.csv':
        'https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/co-est2020-alldata.csv',
    'co-est2024-alldata.csv':
        'https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv',
}

# 有些网站拒绝"爬虫"请求，这里把请求伪装成普通浏览器（加 User-Agent 头）
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0'}


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    for name, url in FILES.items():
        target = os.path.join(DATA_DIR, name)
        if os.path.exists(target) and os.path.getsize(target) > 10_000:
            print(f'已存在，跳过：{name}（{os.path.getsize(target):,} 字节）')
            continue
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as resp, open(target, 'wb') as f:
                f.write(resp.read())
            print(f'下载成功：{name}（{os.path.getsize(target):,} 字节）')
        except Exception as e:                       # 网络失败不中断，继续下一个
            print(f'下载失败：{name} -> {e}')
    print('\n完成。主程序读取的就是 data/ 里这 5 个文件。')


if __name__ == '__main__':
    main()
