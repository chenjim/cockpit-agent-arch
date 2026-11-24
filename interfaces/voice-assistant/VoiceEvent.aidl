// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.voice;

/** 语音事件。type 决定 text / errorCode 哪个有效。 */
@JavaDerive(toString=true)
parcelable VoiceEvent {
    /** 唤醒成功。 */
    const int WAKE = 0;
    /** 识别中间结果，text 为已识别片段。 */
    const int PARTIAL = 1;
    /** 识别最终结果，text 为完整文本。 */
    const int FINAL = 2;
    /** 拾音结束（超时、手动停止或端点检测）。 */
    const int LISTEN_END = 3;
    /** 播报开始。 */
    const int SPEECH_START = 4;
    /** 播报完成或被打断。 */
    const int SPEECH_END = 5;
    /** 播报被用户打断（barge-in）。 */
    const int BARGE_IN = 6;
    /** 错误，errorCode 见 README。 */
    const int ERROR = 7;

    String sessionId;
    int type;
    /** PARTIAL / FINAL 有效，其余事件为 null。 */
    @nullable String text;
    /** 声源音区：driver / front_passenger / rear_left / rear_right；单音区车型为 null。 */
    @nullable String sourceZone;
    /** 识别置信度 0~1，无识别结果时为 0。 */
    float confidence;
    /** ERROR 时有效，其余为 0。 */
    int errorCode;
    /** 开机单调时钟，毫秒，用于对齐音频与车控时序。 */
    long monotonicMs;
}
