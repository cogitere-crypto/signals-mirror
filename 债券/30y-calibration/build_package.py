# -*- coding: utf-8 -*-
"""打包三口径 CSV + 逐月/逐日诊断（全部原始数据，不插值不估算）"""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'package')
os.makedirs(OUT, exist_ok=True)

# ---------- 1. 中证 931080 ----------
idx = pd.read_csv(os.path.join(HERE, 'idx931080_daily.csv'), encoding='utf-8-sig')
idx['date'] = pd.to_datetime(idx['date'])
wk = idx['date'].dt.weekday >= 5
n_wk = int(wk.sum())
idx = idx[~wk].copy()
idx['value'] = idx['close']
idx['source'] = '中证指数官方API index-perf(931080)'
idx = idx[['date', 'value', 'source']].sort_values('date')
idx.to_csv(os.path.join(OUT, 'csindex_931080_daily.csv'), index=False, encoding='utf-8-sig',
           date_format='%Y-%m-%d')
print('[931080] 全样本', len(idx), '剔除周末行', n_wk, idx['date'].min().date(), idx['date'].max().date())

w = idx[(idx['date'] >= '2014-01-01') & (idx['date'] <= '2016-12-31')].copy()
print('[931080] 2014-2016 交易日数', len(w))

# ---------- 2. 中债 30Y 曲线 ----------
cur = pd.read_csv(os.path.join(HERE, 'raw_chinabond_cgb_yield.csv'), encoding='utf-8-sig')
cur.columns = ['date', 'm3', 'm6', 'y1', 'y3', 'y5', 'y7', 'y10', 'y30']
cur['date'] = pd.to_datetime(cur['date'])
cur = cur.dropna(subset=['y30']).sort_values('date')
c30 = cur[['date', 'y30']].rename(columns={'y30': 'value'})
c30['source'] = '中债国债收益率曲线(到期收益率,30年)｜中债官网 yield.chinabond.com.cn'
c30.to_csv(os.path.join(OUT, 'chinabond_30y_curve_daily.csv'), index=False, encoding='utf-8-sig',
           date_format='%Y-%m-%d')
print('[曲线] 全样本', len(c30), c30['date'].min().date(), c30['date'].max().date())

cw = c30[(c30['date'] >= '2014-01-01') & (c30['date'] <= '2016-12-31')]
print('[曲线] 2014-2016 交易日数', len(cw))

# ---------- 3. 140025 ----------
b = pd.read_csv(os.path.join(HERE, 'bond_140025_yield_daily.csv'), encoding='utf-8-sig')
b['date'] = pd.to_datetime(b['date'])
b.to_csv(os.path.join(OUT, 'bond_140025_yield_daily.csv'), index=False, encoding='utf-8-sig',
         date_format='%Y-%m-%d')
print('[140025]', len(b), b['date'].min().date(), b['date'].max().date())

# ---------- 4. 诊断 ----------
m = idx.merge(c30, on='date', suffixes=('_idx', '_cur')).sort_values('date')
m['r'] = m['value_idx'].pct_change() * 100          # 指数日收益 %
m['dy'] = m['value_cur'].diff()                      # 曲线日变动 bp
m = m.dropna(subset=['r', 'dy'])
for tag, s, e in [('2014-2016', '2014-01-01', '2016-12-31'),
                  ('2017-2019', '2017-01-01', '2019-12-31'),
                  ('2020-2022', '2020-01-01', '2022-12-31'),
                  ('2023-04后', '2023-04-21', '2026-12-31')]:
    x = m[(m['date'] >= s) & (m['date'] <= e)]
    if len(x) < 50:
        continue
    beta = np.polyfit(x['dy'], x['r'], 1)
    r2 = np.corrcoef(x['dy'], x['r'])[0, 1] ** 2
    print('[窗口] %s n=%d 久期=%.1f R2=%.3f 指数日波动=%.3f%% 曲线隐含(17x)=%.3f%%'
          % (tag, len(x), -beta[0] * 100, r2, x['r'].std(), (x['dy'] * 17).std()))

# 逐月对照（2014-01~2016-12）
wi = w.copy(); wi['ym'] = wi['date'].dt.to_period('M')
wc = c30.copy(); wc['ym'] = wc['date'].dt.to_period('M')
mi = wi.groupby('ym')['value'].agg(['first', 'last'])
mc = wc.groupby('ym')['value'].agg(['first', 'last'])
mon = pd.DataFrame({'idx_first': mi['first'], 'idx_last': mi['last'],
                    'c_first': mc['first'], 'c_last': mc['last']}).dropna()
mon['idx_ret_pct'] = mon['idx_last'] / mon['idx_first'] - 1
mon['idx_ret_pct'] = mon['idx_ret_pct'] * 100
mon['dy_bp'] = (mon['c_last'] - mon['c_first']) * 100
mon['dur_impl'] = -mon['idx_ret_pct'] / (mon['dy_bp'] / 100) / 100
mon['dur_syn_14_6'] = -14.6 * mon['dy_bp'] / 100
mon['dur_syn_0_7'] = mon['dur_syn_14_6'] * 0.7
mon = mon.reset_index()
mon['ym'] = mon['ym'].astype(str)
mon.round(4).to_csv(os.path.join(OUT, 'diag_monthly_2014_2016.csv'), index=False, encoding='utf-8-sig')
print('\n[逐月] 2015-03 / 2015-05 对照：')
print(mon[mon['ym'].isin(['2015-03', '2015-05'])].round(4).to_string(index=False))
print('\n[逐月] 全期 指数累计 %.2f%%  合成(14.6) %.2f%%  合成x0.7 %.2f%%'
      % ((mon['idx_last'].iloc[-1] / mon['idx_first'].iloc[0] - 1) * 100,
         mon['dur_syn_14_6'].sum(), mon['dur_syn_0_7'].sum()))
print('[逐月] 指数月收益 vs 合成(14.6) 相关 %.3f；回归斜率 %.3f'
      % (np.corrcoef(mon['idx_ret_pct'], mon['dur_syn_14_6'])[0, 1],
         np.polyfit(mon['dur_syn_14_6'], mon['idx_ret_pct'], 1)[0]))
print('[逐月] 残差绝对值最大的 5 个月：')
mon['resid'] = mon['idx_ret_pct'] - mon['dur_syn_14_6']
print(mon.reindex(mon['resid'].abs().sort_values(ascending=False).index).head(5)[
    ['ym', 'idx_ret_pct', 'dy_bp', 'dur_syn_14_6', 'resid']].round(3).to_string(index=False))

# 140025 vs 曲线
mb = b.merge(c30, on='date', suffixes=('_b', '_cur')).dropna()
mb['spread_bp'] = (mb['value_b'] - mb['value_cur']) * 100
print('\n[140025 vs 曲线] n=%d 均值 %.2fbp 标准差 %.2fbp 最小 %.2f 最大 %.2f'
      % (len(mb), mb['spread_bp'].mean(), mb['spread_bp'].std(),
         mb['spread_bp'].min(), mb['spread_bp'].max()))
mb['db'] = mb['value_b'].diff() * 100
mb['dc'] = mb['value_cur'].diff() * 100
print('[140025 vs 曲线] 日变动相关 %.3f' % mb[['db', 'dc']].dropna().corr().iloc[0, 1])
mb.round(4).to_csv(os.path.join(OUT, 'diag_140025_vs_curve_daily.csv'), index=False,
                   encoding='utf-8-sig', date_format='%Y-%m-%d')
