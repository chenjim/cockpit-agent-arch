// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.voice;

import com.chenjim.cockpit.voice.VoiceEvent;

/** 语音事件回调。单向，服务端不被客户端处理速度拖住。 */
oneway interface IVoiceEventListener {
    /** 事件按产生顺序到达；同一 sessionId 串行。 */
    void onEvent(in VoiceEvent event);
}
