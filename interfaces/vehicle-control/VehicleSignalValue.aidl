// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

/**
 * 单个信号的当前值。type 决定哪个字段有效，其余字段忽略。
 */
@JavaDerive(toString=true)
parcelable VehicleSignalValue {
    /** 信号 ID，见 vehicle-signals.md 白名单。 */
    String signalId;

    /** 取值见 IVehicleSignal.TYPE_* 常量，决定哪个字段有效，其余字段忽略。 */
    int type;

    long intValue;
    double floatValue;
    boolean boolValue;
    String stringValue;

    /** 信号产生时间（CLOCK_MONOTONIC），用于判断新鲜度。 */
    long timestampMs;
}
