// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.voice;

import com.chenjim.cockpit.voice.IVoiceEventListener;
import com.chenjim.cockpit.voice.SpeechRequest;

/**
 * 语音助手服务。负责唤醒、识别、播报与音频焦点，不负责意图决策。
 *
 * 识别结果通过事件回调交给 Agent Runtime；语音助手不直接调用任何车控能力。
 * 会话模型：先 createSession 拿到 sessionId，再 startListening / speak，结束 releaseSession。
 */
interface IVoiceService {
    /** 2: VoiceEvent 增加 sourceZone（多音区声源）。 */
    const int API_VERSION = 2;

    /** 监听模式：按键或语音唤醒后单次对话。 */
    const int MODE_PUSH_TO_TALK = 0;
    /** 监听模式：唤醒后多轮对话，空闲自动结束。 */
    const int MODE_MULTI_TURN = 1;

    /** 音频来源：本地识别优先。 */
    const int ROUTE_LOCAL_FIRST = 0;
    /** 音频来源：云端识别优先，断网自动回退本地。 */
    const int ROUTE_CLOUD_FIRST = 1;

    /**
     * 创建语音会话并注册事件监听。
     * @param requester 调用方包名，用于音频焦点与审计
     * @param mode MODE_* 常量
     * @param route ROUTE_* 常量
     * @param language BCP-47，如 zh-CN
     * @return sessionId，失败返回空串并通过 onEvent 报错
     */
    String createSession(in String requester, int mode, int route,
                         in String language, in IVoiceEventListener listener);

    /** 开始一次拾音；识别中重复调用返回 1002。 */
    oneway void startListening(in String sessionId);

    /** 主动结束拾音，已识别内容照常回调。 */
    oneway void stopListening(in String sessionId);

    /** 播报文本。播报期间收到唤醒词且 request.interruptible=true 时触发打断。 */
    oneway void speak(in String sessionId, in SpeechRequest request);

    /** 停止当前播报，不结束会话。 */
    oneway void cancelSpeech(in String sessionId);

    /** 释放会话与音频资源；listener 随之注销。 */
    void releaseSession(in String sessionId);

    int getApiVersion();
}
