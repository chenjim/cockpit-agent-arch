# 04 端云协议

端侧只认一个入口：`POST /v1/agent/invoke`。信封、幂等、超时、降级都收在这条链路上，第三方差异留在网关内部。OpenAPI 定义见 [interfaces/cloud-gateway/openapi.yaml](../interfaces/cloud-gateway/openapi.yaml)，信封 Schema 见 [envelope.schema.json](../interfaces/cloud-gateway/envelope.schema.json)。

## 1 消息信封

请求与响应共用一套追踪字段，业务字段不提升到信封。`requestId` 与 `confirmToken` 留在 `params` 里，与工具契约保持同一处定义。

### 1.1 请求字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `envelopeVersion` | 是 | 主.次版本，当前 `1.0` |
| `messageId` | 是 | 本条消息唯一标识；重发换新值，重试复用 `requestId` |
| `sessionId` | 是 | 会话标识，跨多轮对话保持 |
| `deviceId` | 是 | 设备标识，与设备证书绑定 |
| `traceId` | 是 | 贯穿一次用户意图，跨重试不变 |
| `issuedAt` | 是 | 端侧发出时间，ISO 8601 带时区 |
| `deadlineMs` | 是 | 端到端等待上限，200–60000 ms |
| `capability` | 是 | 与工具契约 `name` 一致 |
| `toolVersion` | 是 | 端侧持有的契约版本，网关据此路由 |
| `params` | 是 | 工具业务参数，结构以契约为准 |
| `clientState` | 否 | `online` / `degraded` / `offline`，仅供观测，不参与鉴权 |

### 1.2 响应字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `messageId` / `replyTo` | 是 | 响应自身 ID 与对应请求 ID，用于配对去重 |
| `sessionId` / `traceId` | 是 | 原样回传，便于串联日志 |
| `status` | 是 | `OK` / `ERROR` / `UNKNOWN` |
| `code` | 是 | `OK` 恒为 0；`ERROR` 非 0；`UNKNOWN` 恒为 1001 |
| `result` | 条件 | 仅 `OK` 时为对象，其余为 `null` |
| `error` | 条件 | `ERROR` / `UNKNOWN` 必填，结构和错误码登记表一致 |
| `serverTime` | 是 | 服务端时间，供端侧校正时钟偏差 |
| `nextCheckAfterMs` | 条件 | `UNKNOWN` 必填，建议多久后查单；**不是**重发间隔 |

三种状态互斥，由 Schema 的 `if/then` 强制：`OK` 不允许带 `error`，`ERROR` 不允许带 `result`，`UNKNOWN` 不允许带 `result` 且必须给查单间隔。端侧只按 `status` 分支，不看 HTTP 状态码判断业务结果。

### 1.3 版本号规则

- 传输路径用 `/v1/`，破坏性变更升 `/v2/`；主版本并存一个发布周期。
- `envelopeVersion` 主版本不兼容才升；次版本只允许新增可选字段。
- 工具契约版本独立在 `toolVersion`，与信封版本解耦；网关保留 `N` 与 `N-1` 两个版本。
- JSON 解析**忽略未知字段**，与 AIDL parcelable 跳过未知尾部字段的方向一致：新增字段不要求老客户端同步升级。
- 枚举扩展视为不兼容：先发客户端，再放开服务端。

## 2 幂等与超时查单

- 幂等键是 `params.requestId`，由端侧生成，重试必须复用。HTTP 头 `Idempotency-Key` 是冗余通道，两者不一致按 `2001` 拒绝，以 body 为准。
- 网关按键去重：重复请求返回首次结果，不重复产生副作用。
- `deadlineMs` 到期仍未确定结果时，服务端返回 `status=UNKNOWN`、`code=1001`，而不是继续占着连接。
- 端侧收到 `UNKNOWN` 后**只能查单**：`GET /v1/operations/{requestId}`。
- 查到 `SUCCEEDED` / `FAILED` 推进本地状态；查到 `PENDING` / `UNKNOWN` 按 `nextCheckAfterMs` 继续查；返回 `2004` 才允许用原键重试。
- 查单本身失败按 `RETRYABLE` 退避重查，不转为重发；连续失败进人工对账。

| 查单结果 | 端侧动作 |
|---|---|
| `PENDING` | 按间隔继续查，界面显示“处理中”，不宣称成功 |
| `SUCCEEDED` | 用 `resultDigest` 核对两次查单一致，再播报成功 |
| `FAILED` | 读取错误码，按四层错误处理 |
| `UNKNOWN` | 继续查，禁止重发 |
| `2004` 查无此单 | 允许用原 `requestId` 重试一次 |

## 3 弱网状态机与降级矩阵

端侧连接状态只有四个，迁移由网络探测与请求结果共同驱动，模型不参与决策。

```mermaid
stateDiagram-v2
  [*] --> ONLINE
  ONLINE --> DEGRADED: 连续失败或 P95 超预算
  DEGRADED --> ONLINE: 探测连续成功
  DEGRADED --> OFFLINE: 无网络
  OFFLINE --> PROBING: 网络恢复
  PROBING --> ONLINE: 鉴权与探测通过
  PROBING --> DEGRADED: 探测成功但时延超标
  PROBING --> OFFLINE: 探测失败
```

| 状态 | 新请求 | 已发出的请求 | 队列 |
|---|---|---|---|
| `ONLINE` | 正常 | 正常等待 | 后台补发 |
| `DEGRADED` | S2/S3 拒绝，S0/S1 降级 | 缩短 `deadlineMs` | 只补发幂等写操作 |
| `OFFLINE` | 只走本地能力 | 直接 `3004` | 入队，不发送 |
| `PROBING` | 仅探测请求 | 查单优先 | 暂停补发 |

### 3.1 降级矩阵

| 依赖缺失 | 降级策略 | 禁止 |
|---|---|---|
| 无网络 | 车控与本地原生全可用；S2/S3 提示离线 | 静默失败、假装成功 |
| 云端模型超时 | 端侧模型给降级回答 | 无限等待 |
| 支付通道不可用 | 保留充电会话，置 `PAY_PENDING`，转待补付 | 取消已完成的充电 |
| 三方接口 5xx | 熔断，按服务分级降级，最多重试 2 次 | 逐层透传重试 |
| 定位不可用 | 找桩降级为手动输入地址 | 用上一次定位冒充当前 |
| 确认令牌服务不可用 | R2/R3 一律拒绝 | 用缓存令牌放行 |

降级必须可回切：恢复联网后队列按 `enqueuedAt` 从旧到新补发，支付类先查单再提交。服务分级 S0–S3 的定义与可用性目标见 [03-cloud-side](03-cloud-side.md)。

## 4 离线队列与断点续传

### 4.1 入队条件

只允许两类请求入队：

1. 请求未提交（`3004`），补发不会产生二次副作用；
2. 已提交但结果未知（`1001`），此时只允许查单，**不允许重新提交**。

R2/R3 不入队：离线拿不到确认令牌，弱网下令牌也可能在补发前过期。离线时直接拒绝，联网后重新发起并重新确认。

### 4.2 队列条目与生命周期

结构见 [offline-queue.schema.json](../interfaces/cloud-gateway/offline-queue.schema.json)，只存参数摘要，不存令牌与原始参数。

| 项 | 默认值 | 说明 |
|---|---|---|
| 容量 | 50 条 | 超出按 `enqueuedAt` 淘汰最旧条目并提示用户，不静默丢弃 |
| 过期 | 24 小时 | 过期置 `EXPIRED`，明确告知“未执行”，不补发 |
| 重试 | 2 次 | 间隔 2s、8s，带抖动；`attempts=2` 后置 `DROPPED` |
| 并发 | 1 条 | 串行补发，避免恢复瞬间打满网关 |

状态流转：

```mermaid
stateDiagram-v2
  [*] --> QUEUED
  QUEUED --> SENDING: 网络可用
  SENDING --> DONE: code=0
  SENDING --> QUEUED: 可重试错误且未达上限
  SENDING --> UNKNOWN: 1001 超时未知
  UNKNOWN --> DONE: 查单确认成功
  UNKNOWN --> DROPPED: 查单确认失败或查单不可用
  QUEUED --> EXPIRED: 超过 expiresAt
  SENDING --> DROPPED: 不可重试错误
  DONE --> [*]
  DROPPED --> [*]
  EXPIRED --> [*]
```

### 4.3 断点续传

断点续传只用于资源下载（地图包、离线模型、OTA 包），不用于业务请求。业务请求靠幂等键与查单，不做分块重放。

- 资源按分块传输，条目记录 `chunkIndex`、`totalChunks`、整包 `sha256`；
- 恢复后先校验已落盘分块的序号连续性，缺块重下，不从头开始；
- 整包校验失败一律丢弃重下，不做局部修补；
- 下载完成前不对外宣称可用，避免半包被加载。

## 5 错误码

四层错误码与工具契约共用一张登记表（[error-codes.json](../interfaces/tool-contract/_meta/error-codes.json)），网关只做厂商错误到四层的映射，不把厂商码透给模型。

| 层 | 含义 | 端侧处理 |
|---|---|---|
| `RETRYABLE` | 暂时性失败 | 退避重试或查单，最多 2 次 |
| `INVALID_INPUT` | 参数不合法 | 修正参数或追问，不重试 |
| `UNAVAILABLE` | 能力不可用 | 降级提示，不空等 |
| `FATAL` | 不可恢复 | 终止并上报，禁用该工具 |

`2004`（查无此单）与 `3003`（已下发不可撤销）只出现在查单与取消的返回值，不作为工具错误码。

## 6 校验

```bash
python3 scripts/check_end_cloud.py
```

校验项：三份 Schema 与示例、OpenAPI 路径与错误响应、检索上限两处一致、S0–S3 完整性、状态图与迁移表逐条一致、文档必备小节。
