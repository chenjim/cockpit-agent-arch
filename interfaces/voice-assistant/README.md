# 语音助手接口

语音助手是**音频与会话组件**，不是决策组件：它产出识别文本、消费播报文本，意图与工具调用都在 Agent Runtime。这样语音链路与车控策略解耦，断网时本地识别照常工作。

## 文件

| 文件 | 作用 |
|---|---|
| `IVoiceService.aidl` | 会话创建、拾音、播报、打断、资源释放 |
| `IVoiceEventListener.aidl` | 唤醒、识别中间/最终结果、播报状态、错误事件 |
| `VoiceEvent.aidl` | 事件结构，带单调时钟便于和车控时序对齐 |
| `SpeechRequest.aidl` | 播报请求，含优先级与是否可打断 |

组件图见 [voice-assistant-components](../../diagrams/mermaid/voice-assistant-components.md)。

## 调用约定

1. 先 `createSession` 再操作，结束必须 `releaseSession`；服务按 `requester` 做权限与审计
2. `startListening` 期间再次调用返回 `1002`；识别结果只通过事件回调，不同步阻塞
3. `FINAL` 之后才允许 Agent 进入意图流程，`PARTIAL` 仅用于 UI 展示
4. 确认问询的播报必须 `interruptible=true`，用户打断后应取消待确认操作而不是继续执行
5. 高优先级播报（`PRIORITY_HIGH`）只用于安全提示与确认，不得用于普通回复

## 错误码

复用 [工具契约错误码表](../tool-contract/README.md#错误码)，语音侧语义如下：

| code | 语音场景 | 处理 |
|---|---|---|
| 1001 | 识别或播报超时 | 结束本轮，提示重说 |
| 1002 | 拾音中或音频通道忙 | 不重复开启，等待当前轮结束 |
| 2001 | sessionId、语言或模式非法 | 修正参数 |
| 3002 | 本地 ASR/TTS 未就绪 | 降级为文字交互 |
| 3004 | 云端 ASR 不可达 | 回退本地识别并提示能力受限 |

## 端云分工

- 唤醒、VAD、打断判定始终本地，保证 <100ms 反馈
- ASR/TTS 按 `ROUTE_*` 选择；离线时只允许本地模型，失败返回 `3002`
- 音频原始数据默认不出车；云端识别只上传当前 utterance，不上传连续环境音

## 多音区与语言

- 多音区：事件带 `sourceZone`（`driver` / `front_passenger` / `rear_left` / `rear_right`），单音区车型为 `null`；声源定位由音频前端完成，语音助手只透传，不做波束决策
- 方言与中英混说：由 `createSession` 的 `language` 控制；端侧只做 VAD 与唤醒，识别语言在本地或云端模型侧选择，同一句内混说交给识别模型，端侧不切分
- 端到端时延目标见 [docs/02](../../docs/02-vehicle-side.md)
