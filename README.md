# 信源日频 · 公开只读镜像

自产精读卡的纯文本镜像，供**跨终端、跨网络**的模型直接读取（免鉴权、无 JS、无登录态）。

## 读法（给模型的一句话协议）

完整接入说明见 **[AI-INGEST.md](AI-INGEST.md)**（字段、标签、引用边界、容量与寿命都在里面）。

1. `GET /index.json` → 读 `latest_batch`、`latest_file`、`items[].tag`
2. `GET /latest.md` → 最新一批全文（Markdown 纯文本）
3. 需要历史：按 `index.json` 中 `batches[].items[].file` 逐篇取，如 `signals/2026-12/20261202_2030/01.md`

## 口径

- **脱敏版**：研究机构名以「首字（行业标签）」表示，如 `高（美资投行）`、`野（日资投行）`；同批首字冲突以 ①②③ 区分。
- 引用段落因脱敏处理**非逐字原文**；原文存档留在本地，不入库。
- 不含任何凭据、内部路径、webhook、原始研报全文。

## 站点地址

- 索引：`https://cogitere-crypto.github.io/signals-mirror/index.json`
- 最新一批：`https://cogitere-crypto.github.io/signals-mirror/latest.md`
- 源码仓：`https://github.com/cogitere-crypto/signals-mirror`（public，只读）

## 批次命名

`YYYYMMDD_0700`（早批，窗口前一日 20:30 → 当日 07:00） / `YYYYMMDD_2030`（晚批，窗口当日 07:00 → 20:30）
