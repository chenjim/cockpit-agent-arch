# 四类校验与确认令牌时序

```mermaid
sequenceDiagram
  participant U as 用户
  participant A as Agent
  participant P as 策略引擎
  participant C as 云端签发
  participant V as 执行端

  U->>A: "去公司，路上顺便充电"
  A->>P: 意图 + 参数 + 调用方 + 车辆状态
  P->>P: 意图 / 授权 / 车辆状态 / 风险 四类校验
  P-->>A: effect + reasonCode + confirmLevel

  alt effect = deny
    A-->>U: 说明原因，不执行（离线时 R2/R3 一律走这里）
  else effect = require_confirm
    A->>U: 确认文案（目的地 / 时段 / 金额）
    U-->>A: 确认
    A->>C: 请求签发（capability + paramsDigest）
    C-->>A: confirmToken（≤120s，单次）
    A->>V: 执行 + token
    V->>V: 校验签名 / 摘要 / 时效 / 未用 / 身份
    alt 校验失败
      V-->>A: 2003 拒绝，记审计
    else 校验通过
      V-->>A: 结果 + 审计事件
    end
  else effect = allow
    A->>V: 执行（R0/R1 不带令牌）
    V-->>A: 结果 + 审计事件
  end
```
