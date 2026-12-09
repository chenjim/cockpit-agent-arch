# cockpit-agent-arch

座舱 Agent 架构设计稿：车上应用分层、云端服务与端云接口、能力契约与安全策略。以图为主、接口为准，供方案评审与后续实现参考。

## 范围

- **车上侧**：HMI / 语音助手、Agent 运行时、场景引擎、车控服务（VCS）、应用商城、Framework 与 HAL、三方应用接入
- **云端**：Orchestrator、能力网关、业务服务（导航 / 充电 / 预订 / 支付）
- **端云之间**：认证与会话、幂等与重试、错误码、弱网降级
- **不含**：具体车型参数、供应商报价、内部项目排期

## 阅读顺序

1. [01-context](docs/01-context.md)：角色、边界、术语
2. [02-vehicle-side](docs/02-vehicle-side.md)：车上组件与调用关系
3. [03-cloud-side](docs/03-cloud-side.md)：云端组件与职责
4. [04-end-cloud](docs/04-end-cloud.md)：端云协议
5. [05-tool-contract](docs/05-tool-contract.md)：能力契约
6. [06-safety-policy](docs/06-safety-policy.md)：安全与策略
7. [07-open-questions](docs/07-open-questions.md)：未定项

## 首批完善范围

| 模块 | 落点 | 交付物 |
|---|---|---|
| A 车控接口层 | `interfaces/vehicle-control/`、`docs/02` | 车控与信号订阅 AIDL、属性白名单、回读确认、版本兼容 |
| B 权限与安全 | `interfaces/safety/`、`docs/06` | 权限登记、确认令牌、策略规则、审计事件 |
| C 工具契约 | `interfaces/tool-contract/`、`docs/05` | 四类能力 Schema 样例、四层错误码、版本规则 |
| D 端云协议 | `docs/04`、`interfaces/cloud-gateway/` | 信封与版本规则、OpenAPI、幂等与超时查单、弱网状态机、离线队列 |

架构总览见 [SVG 源](diagrams/src/architecture-overview.svg) 与 [PNG 导出](diagrams/png/architecture-overview.png)，PNG 按 2x 导出。

## 图表约定

| 类型 | 位置 | 用途 |
|---|---|---|
| Mermaid | `diagrams/mermaid/*.md` | 组件关系、时序、状态机；GitHub 原生渲染 |
| SVG 源 | `diagrams/src/*.svg` | 需要精细排版的架构图、封面 |
| PNG 导出 | `diagrams/png/*.png` | 2x 导出，供 README 与站外引用 |

选择判据：**要被审阅、会反复改**的关系图与时序用 Mermaid（文本可 diff、GitHub 直接渲染、自动排版）；**要对外发布、需要精确排版**的图用 SVG（像素可控、可导出 PNG）。一张图只保留一个源，禁止同一张图用两种格式各维护一份。

Mermaid 必须写在 **Markdown 文件**的 ` ```mermaid ` 代码块里，单独的 `.mmd` 文件在 GitHub 上只显示源码。图型只用 `flowchart`、`sequenceDiagram`、`stateDiagram-v2` 这类稳定语法，GitHub 用自己的 mermaid 版本渲染，实验图型可能整张不显示。

## 接口目录

| 目录 | 内容 |
|---|---|
| `interfaces/vehicle-control/` | 车控 AIDL 接口与版本说明 |
| `interfaces/voice-assistant/` | 语音会话、识别事件与播报 AIDL |
| `interfaces/app-store/` | 应用包查询、安装、卸载与校验 AIDL |
| `interfaces/scene-engine/` | 场景注册、触发仲裁与执行记录 AIDL |
| `interfaces/tool-contract/` | 工具契约 JSON Schema（入参 / 出参 / 策略 / 错误码），元 Schema 与错误码登记在 `_meta/` |
| `interfaces/safety/` | 权限登记、确认令牌、策略规则、审计事件 |
| `interfaces/cloud-gateway/` | 端云信封、OpenAPI 3.1、离线队列、交易状态机 |
| `interfaces/examples/` | 端到端场景样例：车窗写后回读、充电超时查单、场景触发 |

## 约定

- 所有示例值均为虚构，不含真实域名、密钥、车型代号、公司名。
- 接口改动先改 `interfaces/`，再改文档描述，最后改图。
- 文档编号固定，正文互相引用用相对路径。

## 状态

设计稿。四模块、组件图与架构总览已交付，四个校验脚本全绿；GitHub 公开，Gitea 保留镜像。

## 许可

本仓库文档、接口定义与图采用 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 许可：可署名引用、转载与改编，禁止商业使用。全文见 [LICENSE](LICENSE)。
