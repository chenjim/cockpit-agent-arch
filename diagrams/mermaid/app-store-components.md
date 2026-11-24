# 应用商城组件图

```mermaid
flowchart LR
  Cloud[云端商城服务] -->|包信息与下载| Store[车端商城应用]
  User[用户确认<br/>付费或敏感权限] --> Store
  Store --> DL[下载器<br/>白名单 https]
  DL --> Verify[SHA-256 与签名校验]
  Verify --> Compat[兼容性检查<br/>API / ABI / 车型]
  Compat --> PM[系统包管理器]
  PM --> Perm[权限展示与授权]
  Perm --> Reg[能力注册]
  Reg -.必须有同名契约.-> Contract[工具契约]
  Reg --> Agent[Agent Runtime]
```

商城的职责在“可信交付”结束：安装成功不等于能力可用。应用声明的能力必须存在同名工具契约，并经用户授权后才会注册进 Agent Runtime。
