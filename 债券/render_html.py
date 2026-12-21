# -*- coding: utf-8 -*-
"""把 README.md 渲染为自包含、无横滑的 index.html（GitHub Pages 阅读版）"""
import os, re
import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
md_text = open(os.path.join(HERE, 'README.md'), encoding='utf-8').read()
body = markdown.markdown(md_text, extensions=['tables', 'fenced_code', 'sane_lists'])

CSS = """
:root{--ink:#1d232b;--muted:#5c6b7a;--line:#e3e8ee;--accent:#0b5fa5;--bg:#fbfcfd;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font:16px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",system-ui,sans-serif;}
main{max-width:860px;margin:0 auto;padding:48px 22px 96px;}
h1{font-size:30px;line-height:1.35;margin:0 0 6px;letter-spacing:-.3px}
h2{font-size:21px;margin:44px 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line)}
h3{font-size:17px;margin:28px 0 8px}
p{margin:12px 0}
blockquote{margin:18px 0;padding:14px 18px;background:#f2f6fa;border-left:3px solid var(--accent);
 color:var(--muted);border-radius:0 6px 6px 0;font-size:15px}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:14.5px;table-layout:fixed}
th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;vertical-align:top;
 word-break:break-word;overflow-wrap:anywhere}
th{background:#f1f5f9;font-weight:600;white-space:nowrap}
tr:nth-child(even) td{background:#fcfdfe}
code{background:#eef2f6;padding:1.5px 5px;border-radius:4px;font-size:13.5px;
 font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}
pre{background:#0f1720;color:#dfe7ef;padding:16px 18px;border-radius:8px;overflow:auto;font-size:13.5px;line-height:1.6}
pre code{background:none;color:inherit;padding:0}
ul,ol{padding-left:22px;margin:12px 0}
li{margin:7px 0}
strong{font-weight:650}
hr{border:0;border-top:1px solid var(--line);margin:36px 0}
a{color:var(--accent)}
footer{margin-top:60px;padding-top:18px;border-top:1px solid var(--line);
 color:var(--muted);font-size:13px}
@media(max-width:640px){main{padding:28px 14px 60px}h1{font-size:24px}table{font-size:13px}th{white-space:normal}}
"""

html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>30 年期国债：三口径拼接数据包</title>
<style>{CSS}</style></head>
<body><main>
{body}
<footer>由 <code>render_html.py</code> 从 <code>README.md</code> 自动生成，请勿手改本页；改规则请改 README 后重跑。</footer>
</main></body></html>
"""

open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html', len(html), 'bytes')
