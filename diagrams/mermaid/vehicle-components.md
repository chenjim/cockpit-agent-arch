# 车上组件关系

```mermaid
flowchart TB
  U["车内用户"] --> V["语音入口 / HMI"]
  V --> A["Agent 运行时"]
  A --> P["策略引擎"]
  A --> VCS["车控服务 VCS"]
  A --> NA["车机原生能力"]
  A --> GW["端云通道"]
  VCS --> F["CarService / VHAL"]
  F --> E["ECU"]
  GW -.-> C["云端能力网关"]
```
