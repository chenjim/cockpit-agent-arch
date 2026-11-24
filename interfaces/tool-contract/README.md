# 工具契约

一个能力一个文件，文件名 `<name>.schema.json`，结构与 `_meta/tool-definition.schema.json` 一致。工具定义是**模型能看到的全部内容**：入参、出参、策略、错误码缺一不可。

## 六要素

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | 是 | 命名空间.动作，如 `vehicle.window.open`，与文件名一致 |
| `version` | 是 | 语义化版本；删除字段或改类型必须升主版本 |
| `inputSchema` | 是 | 入参 JSON Schema，枚举必须封闭，禁止自由文本代替枚举 |
| `outputSchema` | 是 | 成功时的出参结构；失败走错误通道，不在成功结构里混 `code` |
| `policy` | 是 | 确认等级、行车锁、超时、幂等、所需权限 |
| `errors` | 是 | 该工具可能返回的错误码子集，层级与登记表一致 |
| `examples` | 是 | 一进一出，校验脚本会用它们回放 Schema |

## 四类样例

| 类别 | 工具 | 文件 | 执行位置 |
|---|---|---|---|
| 车控 | `vehicle.window.open` | [vehicle.window.open.schema.json](vehicle.window.open.schema.json) | 车端 VCS → ECU |
| 车控 | `hvac.set_temperature` | [hvac.set_temperature.schema.json](hvac.set_temperature.schema.json) | 车端 VCS → ECU |
| 车机原生 | `hmi.navigation.set_destination` | [hmi.navigation.set_destination.schema.json](hmi.navigation.set_destination.schema.json) | 车机导航 |
| 第三方 | `charging.reserve_slot` | [charging.reserve_slot.schema.json](charging.reserve_slot.schema.json) | 云端网关 → 服务商 |
| 云信息 | `info.weather.current` | [info.weather.current.schema.json](info.weather.current.schema.json) | 云端 |

五个样例覆盖 R0（天气）、R1（车窗、空调）、R2（导航、充电）；R3 涉及身份校验，等权限模块一起补。

## 通用约定

- **字段命名**：一律 camelCase，与 AIDL、云端 OpenAPI 保持一致
- **幂等键**：有副作用（`policy.idempotent=true`）必须必填 `requestId`，重试复用同一值；无副作用工具不得声明该字段
- **确认令牌**：R2/R3 必须必填 `confirmToken`，由云端签发并绑定参数摘要；R0/R1 不得必填
- **金额**：`{amount, currency, minorUnit}`，`amount` 是最小货币单位整数，禁止浮点；CNY 的 `minorUnit` 为 2
- **时间**：ISO 8601 带时区（`2026-12-03T19:00:00+08:00`），时长一律用秒或分钟的整数字段
- **成功语义**：工具出参只描述成功结构；失败由错误通道返回 `code`，不返回“部分成功”的混合结构
- **回读确认**：车控类工具出参的 `verified` 恒为 true；未确认生效走 `1001`/`4002`，不返回部分成功
- **空值语义**：`null`、`""`、字段缺失三者不同义，按 [docs/05](../../docs/05-tool-contract.md) 的约定写进契约
- **枚举封闭**：新增取值视为不兼容变更，必须升主版本

## 错误码

登记表在 [_meta/error-codes.json](_meta/error-codes.json)，工具里只能引用已登记的组合。

| code | 层 | 名称 | 含义 | 端侧动作 |
|---|---|---|---|---|
| 0 | — | OK | 受理且已确认生效 | 播报成功 |
| 1001 | RETRYABLE | TIMEOUT_UNKNOWN | 超时，结果未知 | 回读或查单，不重发 |
| 1002 | RETRYABLE | BUSY | 服务忙或队列满 | 退避重试，最多 2 次 |
| 2001 | INVALID_INPUT | INVALID_ARGUMENT | 参数不合法 | 修正参数或追问 |
| 2002 | INVALID_INPUT | NOT_ALLOWED | 不在白名单 | 告知不支持 |
| 2003 | INVALID_INPUT | CONFIRM_TOKEN_INVALID | 令牌缺失、过期或不匹配 | 重新确认 |
| 2004 | INVALID_INPUT | NOT_FOUND_OR_DONE | 请求不存在或已完成 | 按已有结果对账 |
| 3001 | UNAVAILABLE | VEHICLE_STATE_DENIED | 车辆状态不允许 | 说明原因，不重试 |
| 3002 | UNAVAILABLE | CAPABILITY_NOT_READY | 能力未就绪 | 降级提示 |
| 3003 | UNAVAILABLE | ALREADY_DISPATCHED | 已下发，不可撤销 | 查单确认最终状态 |
| 3004 | UNAVAILABLE | CLOUD_UNREACHABLE | 云端不可达，请求未提交 | 入队补发并明确告知未成功 |
| 4001 | FATAL | CONFIG_MISSING | 配置或数据缺失 | 终止并上报 |
| 4002 | FATAL | EXECUTION_FAILED | 执行失败或回读不一致 | 终止并上报 |

`3003` 与 `2004` 只出现在 `cancel` 的返回值，不会作为工具错误码；工具错误通道只返回其余码。

## 校验

```bash
python3 scripts/check_contracts.py
```

校验项：元 Schema、name 与文件名一致、错误码已登记且层级/名称一致、幂等与确认令牌约束、示例输入输出能过各自 Schema。

## 相关样例

- R3：`vehicle.door.unlock.schema.json`，含身份凭证与确认令牌双要素
- 缓存与检索规则见 [docs/05](../../docs/05-tool-contract.md)

工具检索与多版本共存的规则已在 [05-tool-contract](../docs/05-tool-contract.md) 定稿，端侧不再整库注入 schema。
