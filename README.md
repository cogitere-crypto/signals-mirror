# daily-report

投前报告，每个出刊日一份，内容已加密（AES-256-CBC，PBKDF2-SHA256 20 万次，base64）。口令不在本仓库，向报告主人索取。

- `daily/YYYY-MM-DD.md.enc`：纯文本版（给大模型读）
- `daily/YYYY-MM-DD.html.enc`：网页版（含图）
- `daily/latest.md.enc`：最新一期纯文本版
- `daily/latest.html.enc`：最新一期网页版
- `archive/YYYY-MM-DD_HHMM.md.enc`、`archive/YYYY-MM-DD_HHMM.html.enc`：每次出刊的存档，只增不改（同一天重出会多一份，文件名里的 HHMM 是北京时间）

解密（把口令存成本地文件 pass.txt）：

```
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -a -in latest.md.enc -out latest.md -pass file:pass.txt
```
