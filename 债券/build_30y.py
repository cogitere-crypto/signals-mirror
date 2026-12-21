# -*- coding: utf-8 -*-
"""
30 年期国债三口径拼接：构建月度面板
输入：raw_chinabond_cgb_yield.csv（中债国债收益率曲线，日频）
      index_931080_monthly.csv（30 年国债指数 931080 月末收盘，2013-12 起）
输出：30y_cgb_panel_monthly.csv / 30y_cgb_curve_daily.csv / summary.json
"""
import os, json, io, sys
import pandas as pd
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CURVE = os.path.join(HERE, 'raw_chinabond_cgb_yield.csv')
IDX = os.path.join(HERE, 'index_931080_monthly.csv')

d = pd.read_csv(CURVE, parse_dates=['日期']).sort_values('日期').reset_index(drop=True)
d = d.rename(columns={'日期': 'date', '1年': 'y1', '3年': 'y3', '5年': 'y5', '7年': 'y7', '10年': 'y10', '30年': 'y30'})
d['slope'] = d['y30'] - d['y10']

# 斜率法：用 t-1 及之前的 250 个交易日斜率均值，不引入未来信息
d['slope_ma'] = d['slope'].shift(1).rolling(250, min_periods=60).mean()
d['y30_syn'] = d['y10'] + d['slope_ma']
d['syn_err_bp'] = (d['y30_syn'] - d['y30']) * 100

# 月末取点：每月最后一个有曲线数据的交易日
d['ym'] = d['date'].dt.to_period('M')
me = d.groupby('ym').tail(1).set_index('ym')
me = me[me.index >= pd.Period('2014-01', 'M')]

# 指数
if os.path.exists(IDX):
    idx = pd.read_csv(IDX, parse_dates=['date'])
    idx['ym'] = idx['date'].dt.to_period('M')
    idx = idx.set_index('ym')['close']
else:
    idx = pd.Series(dtype=float)

panel = pd.DataFrame({
    'month': [str(p) for p in me.index],
    'month_end_date': me['date'].dt.strftime('%Y-%m-%d'),
    'y1': me['y1'].values, 'y5': me['y5'].values, 'y10': me['y10'].values, 'y30': me['y30'].values,
    'slope_30_10_bp': (me['slope'] * 100).round(1).values,
    'y30_syn': me['y30_syn'].round(4).values,
    'y30_syn_err_bp': me['syn_err_bp'].round(1).values,
})
panel['idx_931080'] = [idx.get(p, np.nan) for p in me.index]
panel['idx_ret_m_pct'] = panel['idx_931080'].pct_change() * 100
# 总收益近似：价格收益 + 当月票息（y30/12，按月末收益率计）
panel['tr_est_m_pct'] = panel['idx_ret_m_pct'] + panel['y30'] / 12

# 来源标记
src = []
for m in panel['month']:
    p = pd.Period(m, 'M')
    tags = ['cgb_curve']
    if not np.isnan(panel.loc[panel['month'] == m, 'idx_931080']).all():
        tags.append('idx931080')
    if p >= pd.Period('2023-04', 'M'):
        tags.append('tl_available')
    src.append('+'.join(tags))
panel['sources'] = src

panel.to_csv(os.path.join(HERE, '30y_cgb_panel_monthly.csv'), index=False, encoding='utf-8-sig')
d[['date', 'y1', 'y3', 'y5', 'y7', 'y10', 'y30', 'slope']].to_csv(
    os.path.join(HERE, '30y_cgb_curve_daily.csv'), index=False, encoding='utf-8-sig')

# 误差统计
def stat(sub):
    s = sub['y30_syn_err_bp'].dropna()
    if len(s) == 0:
        return None
    return {'n': int(len(s)), 'mean_bp': round(float(s.mean()), 1),
            'mae_bp': round(float(s.abs().mean()), 1),
            'p95_abs_bp': round(float(s.abs().quantile(0.95)), 1),
            'max_abs_bp': round(float(s.abs().max()), 1)}

summary = {
    'panel_rows': int(len(panel)),
    'range': [panel['month'].iloc[0], panel['month'].iloc[-1]],
    'y30_full': {'start': panel['y30'].first_valid_index() and panel.loc[panel['y30'].notna(), 'month'].iloc[0],
                 'end': panel.loc[panel['y30'].notna(), 'month'].iloc[-1],
                 'min': round(float(panel['y30'].min()), 3), 'max': round(float(panel['y30'].max()), 3)},
    'slope_err_by_year': {},
}
for y in [2014, 2015, 2016, 2017, 2021, 2024, 2025, 2026]:
    sub = panel[panel['month'].str.startswith(str(y))]
    st = stat(sub)
    if st:
        summary['slope_err_by_year'][str(y)] = st
allst = stat(panel)
summary['slope_err_all'] = allst

# 指数口径自检：用月度指数收益对 Δy30 回归，反推隐含修正久期
sub = panel.dropna(subset=['idx_ret_m_pct', 'y30']).copy()
if len(sub) > 6:
    sub['dy'] = sub['y30'].diff()
    s2 = sub.dropna(subset=['dy'])
    beta = np.polyfit(s2['dy'], s2['idx_ret_m_pct'], 1)[0]
    resid = s2['idx_ret_m_pct'] - (np.polyval(np.polyfit(s2['dy'], s2['idx_ret_m_pct'], 1), s2['dy']))
    summary['index_check'] = {
        'window': [sub['month'].iloc[0], sub['month'].iloc[-1]],
        'implied_modified_duration': round(float(-beta), 2),
        'r2': round(float(1 - resid.var() / s2['idx_ret_m_pct'].var()), 3),
        'n': int(len(s2)),
    }
summary['bond_anchor_check'] = {
    'date': '2014-10-31', 'bond': '140025.IB 14附息国债25',
    'bond_ytm': 4.3077, 'curve_y30': 4.2552, 'diff_bp': 5.2,
    'note': '新券中债估值高于曲线点，属正常新老券溢价（流动性/票息结构）',
}
summary['tl_first_trading_day'] = '2023-04-21'

# 年度级别的久期自检（年末 vs 上年末，避开月度时间戳错配）
ann = {}
for y in [2014, 2015, 2016]:
    for prev_end, cur_end in [(f'{y-1}-12-31', f'{y}-12-31')]:
        pa = d[d['date'] <= pd.Timestamp(prev_end)]
        pb = d[d['date'] <= pd.Timestamp(cur_end)]
        ia = idx[idx.index <= pd.Period(f'{y-1}-12', 'M')]
        ib = idx[idx.index <= pd.Period(f'{y}-12', 'M')]
        if len(pa) and len(pb) and len(ia) and len(ib):
            pr = float(ib.iloc[-1]) / float(ia.iloc[-1]) - 1
            dy = float(pb['y30'].iloc[-1] - pa['y30'].iloc[-1])
            ann[str(y)] = {'price_return_pct': round(pr * 100, 2),
                           'dy30_bp': round(dy * 100, 1),
                           'implied_duration': round(-pr * 100 / dy, 1) if dy else None}
summary['annual_duration_check'] = ann
with open(os.path.join(HERE, 'summary.json'), 'w', encoding='utf-8') as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)

print('panel rows:', len(panel), panel['month'].iloc[0], '->', panel['month'].iloc[-1])
print(panel.head(6).to_string(index=False))
print(panel.tail(3).to_string(index=False))
print(json.dumps(summary, ensure_ascii=False, indent=1))
