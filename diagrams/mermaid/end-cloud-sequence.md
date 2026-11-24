# 端云请求时序

```mermaid
sequenceDiagram
  participant A as 端侧 Agent
  participant G as 能力网关
  participant S as 业务服务
  participant T as 第三方

  A->>G: 请求 + 幂等键 + 确认令牌
  G->>G: 鉴权 / 限流 / 幂等查重
  G->>S: 路由
  S->>T: 调用外部接口
  T-->>S: 结果
  S-->>G: 结果
  G-->>A: 结构化结果 / 错误码
  Note over A,G: 超时后查单，不盲目重发
```
