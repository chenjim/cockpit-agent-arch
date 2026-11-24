// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

/**
 * 一次车控请求。
 *
 * 字段只追加，不删除、不改类型；新字段写在末尾并标注 @since。
 * 运行时兼容由 structured parcelable 的长度前缀保证（旧端跳过未知尾部字段，
 * 新端读旧数据时缺失字段为默认值）；字段冻结与兼容变更检查需要 versioned AIDL，
 * 启用版本化之前，已发布字段视为冻结。
 */
@JavaDerive(toString=true)
parcelable VehicleCommand {
    /** 幂等键，由端侧生成；同一请求重试时必须保持不变。 */
    String requestId;

    /** 能力名，与工具契约的 name 一致，例如 vehicle.window.open。 */
    String capability;

    /** 参数 JSON，结构由 capability 对应的 Schema 定义。 */
    String paramsJson;

    /** client 侧等待上限，超时先 cancel 再查单，不得直接重发。 */
    long timeoutMs;

    /** R2/R3 操作必填，由云端签发并绑定参数摘要。 */
    @nullable String confirmToken;
}
