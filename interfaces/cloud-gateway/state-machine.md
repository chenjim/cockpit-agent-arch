# 交易链路状态机

以“找桩 → 预约 → 充电 → 支付”为例。状态只能由编排层推进，模型只能查询；每条迁移都必须落库，包括“已提交、结果未知”这种中间态。

## 状态

| 状态 | 含义 | 是否终态 |
|---|---|---|
| `CREATED` | 会话已创建，尚未提交预约 | 否 |
| `SUBMIT_PENDING` | 已提交，结果未知（超时或断链） | 否 |
| `RESERVED` | 预约成功，等待到站 | 否 |
| `CHARGING` | 已插枪，充电中 | 否 |
| `CHARGE_DONE` | 充电结束，待支付 | 否 |
| `PAY_PENDING` | 已发起支付，结果未知 | 否 |
| `PAID` | 支付成功 | 否 |
| `CLOSED` | 正常结束 | 是 |
| `FAILED` | 明确失败 | 是 |
| `RECONCILING` | 自动对账失败，等人工结论 | 否 |

`SUBMIT_PENDING` 与 `PAY_PENDING` 是正式的“结果未知”状态，不是一个短暂动画。任何“不知道对方做没做”的情况都必须落在这两个状态上，不允许凭猜测直接置为成功或失败。

## 迁移表

| 当前 | 事件 | 目标 | 动作 |
|---|---|---|---|
| `CREATED` | `reserve.timeout` | `SUBMIT_PENDING` | 记录已提交，保留 requestId，转查单 |
| `CREATED` | `reserve.ok` | `RESERVED` | 记录 reservationId 与保留截止时间 |
| `CREATED` | `reserve.fail` | `FAILED` | 记录错误码，不产生占位费用 |
| `SUBMIT_PENDING` | `query.found` | `RESERVED` | 按查单结果补写 reservationId |
| `SUBMIT_PENDING` | `query.not_found` | `SUBMIT_PENDING` | 允许按原 requestId 重试，不得换新键 |
| `SUBMIT_PENDING` | `query.failed` | `RECONCILING` | 停止自动重试，进人工对账队列 |
| `RESERVED` | `plug_in` | `CHARGING` | 记录开始时间与起始电量 |
| `RESERVED` | `reserve.expire` | `CLOSED` | 释放预约，通知用户 |
| `CHARGING` | `charge.stop` | `CHARGE_DONE` | 记录电量、费用与服务商单据号 |
| `CHARGE_DONE` | `pay.start` | `PAY_PENDING` | 提交支付，金额取自编排层 |
| `CHARGE_DONE` | `pay.ok` | `PAID` | 免密或即时支付成功 |
| `PAY_PENDING` | `query.found` | `PAID` | 查单确认已扣款 |
| `PAY_PENDING` | `query.failed` | `RECONCILING` | 支付结果无法确认，保留充电会话 |
| `PAID` | `settle.ok` | `CLOSED` | 结算完成，会话关闭 |
| `PAID` | `settle.mismatch` | `RECONCILING` | 金额或单据不一致，人工核对 |
| `RECONCILING` | `manual.paid` | `PAID` | 人工确认已支付 |
| `RECONCILING` | `manual.fail` | `FAILED` | 人工确认失败，走退款或补付 |

不在表内的迁移一律拒绝并告警，不做“尽力而为”。`CLOSED` 与 `FAILED` 没有出边。

## 幂等键与事件序号

- `requestId` 由端侧生成，整条链路复用。重试只允许在 `SUBMIT_PENDING` 且查单确认“不存在”后发生，且必须用原键。
- 支付使用独立的 `paymentRequestId`，与预约键分开；令牌与幂等键同时绑定，避免“确认一次、扣两次”。
- 回调带 `eventSeq`，只接受大于当前值的序号；旧序号直接丢弃并计入指标，防止“充电结束”晚于“充电开始”到达时状态回退。
- 状态机归编排层所有。模型可以查 `status`，不能设置 `status`。

## 查单规则

| 场景 | 动作 |
|---|---|
| 写请求超时 | 不重试，按 `requestId` 查单 |
| 查到成功 | 推进状态机，补写外部单据号 |
| 查到不存在 | 允许用原 `requestId` 重试一次 |
| 查单本身失败 | 指数退避重查；超过上限进 `RECONCILING`，不向用户宣称成功或失败 |
| 重复回调 | 按 `eventSeq` 丢弃，只记录不迁移 |
| 部分失败（已充电、支付失败） | 保留充电会话，进 `PAY_PENDING` 或“待补付”，不整体回滚 |

## 上线前五类演练

| 场景 | 期望 |
|---|---|
| 正常成功 | 走到 `CLOSED`，金额与订单一致 |
| 明确失败 | 无副作用，用户收到明确提示 |
| 超时未知 | 经查单收敛，最终状态与对账一致 |
| 重复点击或重复语音 | 只产生一次实际扣款 |
| 网络中断或切后台 | 恢复后状态可追平，无中间态残留 |

每一类都要有日志断言与对账校验，纳入回归；只“跑一遍看看”不算演练。

状态图见 [charging-state-machine](../../diagrams/mermaid/charging-state-machine.md)。
