# 语音助手组件图

```mermaid
flowchart LR
  Mic[麦克风阵列] --> Wake[唤醒与 VAD<br/>始终本地]
  Wake --> VA[语音助手<br/>会话与音频焦点]
  VA --> Route{ASR 路由}
  Route -->|在线| CloudASR[云端 ASR]
  Route -->|离线或降级| LocalASR[本地 ASR]
  CloudASR --> VA
  LocalASR --> VA
  VA -->|FINAL 文本| Agent[Agent Runtime]
  Agent -->|播报文本| VA
  VA --> TTS{TTS 路由}
  TTS --> LocalTTS[本地 TTS]
  TTS --> CloudTTS[云端 TTS]
  LocalTTS --> Speaker[扬声器]
  CloudTTS --> Speaker
  VA -.打断与焦点.-> Audio[音频焦点管理]
```

语音助手只负责音频与会话：`FINAL` 文本交给 Agent Runtime，播报文本由 Agent 回传。唤醒、VAD、打断判定始终本地，保证即时反馈；ASR/TTS 的端云选择不改变 Agent 接口。
