# 02 车上侧

## 分层

| 层 | 组件 | 职责 |
|---|---|---|
| 交互 | 语音助手、HMI | 唤醒与识别、播报、采集请求与展示 |
| Agent | 编排、策略引擎、会话与记忆、场景引擎 | 意图路由、工具选择、结果解释；场景引擎只是意图来源 |
| 能力 | 车控服务 VCS、车机原生、三方接入 | 语义化能力实现 |
| 平台 | Framework（CarService / CarPropertyManager）、应用商城与包管理器、HAL | 属性读写、可信包装卸与硬件抽象 |
| 硬件 | ECU、网关 | 最终执行 |

关系图见 [vehicle-components](../diagrams/mermaid/vehicle-components.md)。

## 进程与权限模型

五个独立进程，均以 platform 签名安装，SELinux 各自独立域，只通过 Binder 通信：

| 进程 | 职责 | 关键权限 |
|---|---|---|
| Agent Runtime | 编排、策略引擎、会话与记忆 | 无 `car.*`，只能绑定 VCS 与工具接口 |
| VCS | 车控执行与回读 | 独占 `car.*`，按属性白名单授权 |
| 语音服务 | 唤醒、VAD、ASR/TTS、音频焦点 | 音频采集与播放，无车控权限 |
| 应用商城 | 包下载、校验、安装卸载 | 包管理权限，无车控权限 |
| 场景引擎 | 信号/时间/位置事件转意图 | 只读订阅信号，无直接执行权限 |

跨进程不共享文件与数据库，共享状态一律通过 AIDL 查询。任一进程崩溃不得影响 VCS；语音与 Agent 可独立重启，重连后按接口重新订阅。

## 车控调用链

1. Agent 选中工具、校验参数，生成幂等键 `requestId`
2. 策略引擎检查行车锁、确认等级、车辆状态；R2/R3 需带 `confirmToken`
3. `IVehicleControl.execute` 异步提交，client 侧按 `timeoutMs` 计时；VCS 校验权限、白名单与确认令牌后经 CarService 写属性
4. VCS 按同一 signalId 回读，容差内置 `verified=true`；未确认返回 `1001`（`RETRYABLE`，先查单或回读，不重发），回读不一致返回 `4002`（`FATAL`）
5. 结果经 `IVehicleControlCallback.onResult` 回来，`code=0` 且 `verified=true` 才播报成功；超时先 `cancel` 再查单，不直接重发

接口与错误码见 [`interfaces/vehicle-control/`](../interfaces/vehicle-control/README.md)，信号白名单见 [vehicle-signals](../interfaces/vehicle-control/vehicle-signals.md)，序列图见 [vehicle-control-sequence](../diagrams/mermaid/vehicle-control-sequence.md)。

VCS 只对外提供 AIDL，不额外发布 SDK：AIDL 是唯一的版本真源，多一层 Java 封装会引入第二条版本轨道。需要便捷调用的 client 自行包装，兼容性以 `getApiVersion()` 为准。

信号读取走 `IVehicleSignal`，与写操作分离：首次订阅立即回一次当前值，冷启动或重连用 `getSnapshot` 补齐，回调是单向调用。

## 语音助手

语音助手负责唤醒、VAD、ASR/TTS 路由、播报与音频焦点，**不做意图决策**。识别 `FINAL` 文本交给 Agent Runtime，播报文本由 Agent 回传；唤醒与打断判定始终本地。接口见 [`interfaces/voice-assistant/`](../interfaces/voice-assistant/README.md)，组件图见 [voice-assistant-components](../diagrams/mermaid/voice-assistant-components.md)。

时延目标：唤醒与打断反馈 <100ms；首字上屏本地 <300ms、云端 <800ms；整句完成本地 <1s、云端 <2s。这些是目标值，由台架实测校准，不写进接口契约。

## 应用商城

商城负责包的可信交付：白名单下载、SHA-256 与签名校验、兼容性检查、安装卸载。安装成功不等于能力可用，应用声明的 Agent 能力仍须有同名工具契约并单独授权。接口见 [`interfaces/app-store/`](../interfaces/app-store/README.md)，组件图见 [app-store-components](../diagrams/mermaid/app-store-components.md)。

## 场景引擎

场景引擎把信号、时间、位置等事件转成工具意图，带防抖、冷却与优先级仲裁。它不是特权通道，命中后仍走 Agent 与策略引擎；被抑制的触发保留执行记录。接口见 [`interfaces/scene-engine/`](../interfaces/scene-engine/README.md)，组件图见 [scene-engine-components](../diagrams/mermaid/scene-engine-components.md)。

## 验收（仓库外）

- VCS 未就绪、属性写入超时的端到端演练，需台架环境，不在本仓范围
