// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.scene;

/** 一次场景触发与执行的记录。 */
@JavaDerive(toString=true)
parcelable SceneExecution {
    /** 已触发，等待仲裁。 */
    const int TRIGGERED = 0;
    /** 已交给 Agent Runtime 执行。 */
    const int EXECUTING = 1;
    /** 执行成功。 */
    const int SUCCEEDED = 2;
    /** 执行失败。 */
    const int FAILED = 3;
    /** 被冷却、优先级或车辆状态抑制，未执行。 */
    const int SUPPRESSED = 4;

    String executionId;
    String sceneId;
    /** 触发请求幂等键，冷却去重也按它追踪。 */
    String requestId;
    /** 触发时间，ISO 8601 带时区。 */
    String triggeredAt;
    int status;
    /** SUPPRESSED / FAILED 时的原因码，其余为 null。 */
    @nullable String reasonCode;
    /** 实际调用的工具能力名，未执行为 null。 */
    @nullable String capability;
}
