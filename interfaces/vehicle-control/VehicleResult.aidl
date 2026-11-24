// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

/**
 * 车控执行结果。
 *
 * 成功状态唯一：code=0 时 verified 必为 true，不存在 code=0 且 verified=false 的组合。
 * 未确认生效的请求返回 1001（可能已生效）或 4002（回读不一致）。
 */
@JavaDerive(toString=true)
parcelable VehicleResult {
    /** 0 表示受理并生效；非 0 见 README 错误码表。 */
    int code;

    /** 简短描述，用于日志与兜底提示，不直接作为播报文案。 */
    String message;

    /** 成功时的结果 JSON，无结果时为空串。 */
    String dataJson;

    /** 是否已回读确认生效；code=0 时恒为 true。 */
    boolean verified;

    /** 服务内处理耗时，用于端到端延迟归因。 */
    long elapsedMs;
}
