# 充电交易状态机

状态定义与迁移规则见 [state-machine.md](../../interfaces/cloud-gateway/state-machine.md)。`SUBMIT_PENDING` 与 `PAY_PENDING` 是正式状态，表示“结果未知”，不是过渡动画。

```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> SUBMIT_PENDING: reserve.timeout
  CREATED --> RESERVED: reserve.ok
  CREATED --> FAILED: reserve.fail
  SUBMIT_PENDING --> RESERVED: query.found
  SUBMIT_PENDING --> SUBMIT_PENDING: query.not_found
  SUBMIT_PENDING --> RECONCILING: query.failed
  RESERVED --> CHARGING: plug_in
  RESERVED --> CLOSED: reserve.expire
  CHARGING --> CHARGE_DONE: charge.stop
  CHARGE_DONE --> PAY_PENDING: pay.start
  CHARGE_DONE --> PAID: pay.ok
  PAY_PENDING --> PAID: query.found
  PAY_PENDING --> RECONCILING: query.failed
  PAID --> CLOSED: settle.ok
  PAID --> RECONCILING: settle.mismatch
  RECONCILING --> PAID: manual.paid
  RECONCILING --> FAILED: manual.fail
  CLOSED --> [*]
  FAILED --> [*]
```
