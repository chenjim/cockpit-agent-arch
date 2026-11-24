# 云端组件关系

端侧只认一个入口；网关内部再分四类职责——检索、规划、交易状态机、权威校验。模型与状态机都不直接碰第三方凭据。

```mermaid
flowchart LR
  subgraph EDGE["端侧"]
    A["端侧 Agent"]
  end
  subgraph CLOUD["云端"]
    GW["能力网关<br/>鉴权 · 限流 · 路由 · 幂等"]
    TR["Tool Retrieval<br/>按意图召回 5–8 个"]
    O["Orchestrator<br/>规划 · 多轮 · 结果解释"]
    WF["Workflow Engine<br/>交易状态机"]
    SC["Safety Checker<br/>权威校验 · 签发令牌"]
    D["领域服务"]
  end
  A -->|信封 + 幂等键| GW
  GW --> TR
  GW --> O
  GW --> WF
  GW --> SC
  O --> D
  WF --> D
  SC -.->|confirmToken| O
  D --> M["地图"]
  D --> C["充电"]
  D --> B["预订"]
  D --> P["支付"]
```

- **Tool Retrieval**：只召回候选，不执行；返回 `name`、`version`、`score`，端侧据此拼上下文。
- **Workflow Engine**：交易类确定性状态机，状态与迁移见 [state-machine](../../interfaces/cloud-gateway/state-machine.md)。
- **Safety Checker**：权威校验的唯一签发方，令牌结构与校验顺序见 [06-safety-policy](../../docs/06-safety-policy.md)。
