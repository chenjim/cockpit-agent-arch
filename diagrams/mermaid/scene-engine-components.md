# 场景引擎组件图

```mermaid
flowchart LR
  Signals[车辆信号<br/>VCS 订阅] --> Engine[场景引擎]
  Time[时间与日程] --> Engine
  Location[位置与地理围栏] --> Engine
  AppEvents[应用事件] --> Engine
  Engine --> Match[条件匹配<br/>去抖与冷却]
  Match --> Arb[优先级仲裁]
  Arb -->|命中| Agent[Agent Runtime]
  Arb -->|抑制| History[执行记录<br/>SUPPRESSED]
  Agent --> Policy[策略引擎<br/>权限 / 行车锁 / 确认]
  Policy --> Tools[车控 / 导航 / 三方工具]
  Agent --> History
```

场景只是意图来源，不是特权通道：命中后仍由 Agent Runtime 过策略引擎。冷却、去抖和优先级仲裁在场景引擎内完成，被抑制的触发也要留执行记录。
