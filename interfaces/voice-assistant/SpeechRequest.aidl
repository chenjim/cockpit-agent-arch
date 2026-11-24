// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.voice;

/** 一次播报请求。 */
@JavaDerive(toString=true)
parcelable SpeechRequest {
    /** 普通优先级，排队播报。 */
    const int PRIORITY_NORMAL = 0;
    /** 高优先级，安全提示与确认问询使用，可抢占普通播报。 */
    const int PRIORITY_HIGH = 1;

    /** 调用方生成的标识，SPEECH_START/END 事件原样带回。 */
    String utteranceId;
    /** 待播报文本，已渲染为最终用户可见文案。 */
    String text;
    /** PRIORITY_* 常量。 */
    int priority;
    /** 是否允许被唤醒词打断；确认问询必须 true。 */
    boolean interruptible;
    /** BCP-47，如 zh-CN。 */
    String language;
}
