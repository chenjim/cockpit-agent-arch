# 车控调用时序

```mermaid
sequenceDiagram
  participant U as 用户
  participant A as Agent
  participant P as 策略引擎
  participant V as VCS
  participant E as ECU

  U->>A: 打开主驾车窗
  A->>A: 参数校验，生成 requestId
  A->>P: 行车锁 / 确认等级 / 车辆状态
  P-->>A: 允许，附 confirmToken（R2/R3）
  A->>V: execute(command, callback) 异步
  V->>V: 权限 / 白名单 / 令牌校验
  V->>E: 写属性
  V->>V: 回读同一 signalId，300ms
  V-->>A: onResult(code + verified)
  alt code == 0 且 verified
    A-->>U: 播报成功
  else 超时或未确认
    A->>V: cancel(requestId)
    V-->>A: 0 已取消 / 3003 已下发 / 2004 不存在
    A-->>U: 说明原因，不报成功
  end
```
