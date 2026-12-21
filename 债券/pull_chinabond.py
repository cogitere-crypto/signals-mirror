# -*- coding: utf-8 -*-
"""拉取中债国债收益率曲线（逐年），落本地 CSV"""
import sys, io, time, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import akshare as ak
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
frames = []
for y in range(2012, 2027):
    try:
        df = ak.bond_china_yield(start_date=f"{y}0101", end_date=f"{y}1231")
        g = df[df['曲线名称'] == '中债国债收益率曲线'].copy()
        g['日期'] = pd.to_datetime(g['日期'])
        n30 = g['30年'].notna().sum()
        print(f"{y}: rows={len(g)} 30Y_nonnull={n30} 10Y_nonnull={g['10年'].notna().sum()}")
        frames.append(g)
    except Exception as e:
        print(f"{y}: ERR {type(e).__name__} {str(e)[:120]}")
    time.sleep(0.8)

if frames:
    d = pd.concat(frames).sort_values('日期').drop_duplicates('日期')
    cols = ['日期', '3月', '6月', '1年', '3年', '5年', '7年', '10年', '30年']
    d = d[cols]
    d.to_csv(os.path.join(OUT, 'raw_chinabond_cgb_yield.csv'), index=False, encoding='utf-8-sig')
    print('saved rows', len(d), d['日期'].min(), d['日期'].max())
