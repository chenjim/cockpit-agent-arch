# 云端网关接口

端云之间只有一个入口：`POST /v1/agent/invoke`。本目录放信封、OpenAPI、离线队列与交易状态机的定义。

## 文件

| 文件 | 作用 |
|---|---|
| `openapi.yaml` | OpenAPI 3.1：调用、查单、工具检索、服务状态 |
| `envelope.schema.json` | 请求 / 响应 / 错误 / 查单结果的 JSON Schema |
| `offline-queue.schema.json` | 端侧离线队列条目与状态约束 |
| `charging-session.schema.json` | 充电交易会话结构与状态枚举 |
| `state-machine.md` | 状态定义、迁移表、幂等与查单规则 |

## 约定

- 路径前缀 `/v1/`，破坏性变更升 `/v2/`；信封 `envelopeVersion` 单独计版本。
- 有副作用的能力必填 `params.requestId`；HTTP 头 `Idempotency-Key` 是冗余通道，两者不一致按 `2001` 拒绝。
- HTTP 状态码只表达传输层结果，业务结果看信封里的 `status` 与 `code`。
- 业务错误统一返回信封，`error` 结构与错误码登记表一致。
- 超时返回 `status=UNKNOWN`、`code=1001`，端侧只能查单，不能重发。
- 示例域名为 `example.com`，不含真实地址、密钥与车型代号。

## 查单

`GET /v1/operations/{requestId}` 是超时与断链后唯一的恢复入口：

| 返回 | 含义 | 端侧动作 |
|---|---|---|
| `PENDING` | 仍在处理 | 按 `nextCheckAfterMs` 继续查 |
| `SUCCEEDED` | 已成功 | 核对 `resultDigest` 后播报 |
| `FAILED` | 已明确失败 | 按错误码处理 |
| `UNKNOWN` | 仍未知 | 继续查，禁止重发 |
| `404` + `2004` | 查无此单 | 允许用原 `requestId` 重试一次 |

## 交易状态机

状态与迁移表见 [state-machine.md](state-machine.md)，状态图见 [charging-state-machine](../../diagrams/mermaid/charging-state-machine.md)。`SUBMIT_PENDING` 与 `PAY_PENDING` 是正式的“结果未知”状态；`CLOSED`、`FAILED` 是终态，没有出边。

## 离线队列

只允许“未提交”与“结果未知”两类请求入队；R2/R3 不入队。`UNKNOWN` 条目只能查单，`nextRetryAt` 必须为 `null`。默认 50 条、24 小时过期，均为设计默认值，待台架校准。

## 校验

```bash
python3 scripts/check_end_cloud.py
```

校验项：三份 Schema 与示例、OpenAPI 路径与错误响应引用、检索上限两处一致、服务分级覆盖 S0–S3、状态图与迁移表逐条一致、相关文档必备小节。
