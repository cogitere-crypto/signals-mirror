# -*- coding: utf-8 -*-
"""月末对月末口径的逐月核对 + 覆盖率统计（覆盖 package/ 下 CSV 不改数据）"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, 'package')

idx = pd.read_csv(os.path.join(PKG, 'csindex_931080_daily.csv'), encoding='utf-8-sig')
idx['date'] = pd.to_datetime(idx['date'])
cur = pd.read_csv(os.path.join(PKG, 'chinabond_30y_curve_daily.csv'), encoding='utf-8-sig')
cur['date'] = pd.to_datetime(cur['date'])

# 月末值（取该月最后一个交易日）
def month_end(df, col):
    d = df.copy()
    d['ym'] = d['date'].dt.to_period('M')
    return d.groupby('ym')[col].last()

me_i = month_end(idx, 'value')
me_c = month_end(cur, 'value')
tab = pd.DataFrame({'idx': me_i, 'c': me_c}).dropna()
tab = tab.loc['2013-12':'2016-12']
tab['idx_ret'] = tab['idx'].pct_change() * 100
tab['dy_bp'] = tab['c'].diff() * 100
tab['syn_14_6'] = -14.6 * tab['dy_bp'] / 100
tab['resid'] = tab['idx_ret'] - tab['syn_14_6']
tab['dur_impl'] = -tab['idx_ret'] / (tab['dy_bp'] / 100) / 100
w = tab.loc['2014-01':'2016-12'].copy()
w.index = w.index.astype(str)

print('[累计 2014-01~2016-12，月末对月末]')
print('  指数      %.2f%%' % ((w['idx'].iloc[-1] / tab.loc['2013-12', 'idx'] - 1) * 100))
print('  价格合成  %.2f%%' % w['syn_14_6'].sum())
print('  差额      %.2f pp' % (((w['idx'].iloc[-1] / tab.loc['2013-12', 'idx'] - 1) * 100) - w['syn_14_6'].sum()))
print('  月度回归斜率 %.3f  相关 %.3f' % (np.polyfit(w['syn_14_6'], w['idx_ret'], 1)[0],
                                     np.corrcoef(w['syn_14_6'], w['idx_ret'])[0, 1]))
print('\n[关键月份]')
print(w.loc[['2015-03', '2015-04', '2015-05']][['idx_ret', 'dy_bp', 'syn_14_6', 'resid', 'dur_impl']].round(3).to_string())
print('\n[残差绝对值Top6]')
print(w.reindex(w['resid'].abs().sort_values(ascending=False).index).head(6)[
    ['idx_ret', 'dy_bp', 'syn_14_6', 'resid']].round(3).to_string())
w.round(4).to_csv(os.path.join(PKG, 'diag_monthly_2014_2016.csv'), encoding='utf-8-sig',
                  index_label='ym')

# 覆盖率：以中债曲线的交易日历为基准
print('\n[覆盖率] 以中债曲线交易日为基准')
cal = set(cur['date'])
for nm in ['bond_130025_yield_daily.csv', 'bond_140025_yield_daily.csv',
           'bond_150017_yield_daily.csv', 'bond_160019_yield_daily.csv']:
    b = pd.read_csv(os.path.join(PKG, nm), encoding='utf-8-sig')
    b['date'] = pd.to_datetime(b['date'])
    s, e = b['date'].min(), b['date'].max()
    need = {d for d in cal if s <= d <= e}
    have = set(b['date'])
    miss = sorted(need - have)
    print('  %-30s %s~%s 应有%d 实有%d 缺%d' % (nm, s.date(), e.date(),
                                                len(need), len(have & need), len(miss)))
    if miss:
        print('    缺失日: ' + ', '.join(pd.Timestamp(m).strftime('%Y-%m-%d') for m in miss))
