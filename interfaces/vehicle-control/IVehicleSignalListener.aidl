// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

import com.chenjim.cockpit.vehicle.VehicleSignalValue;

/**
 * 信号回调。单向调用，避免 client 处理慢时阻塞 VCS。
 */
oneway interface IVehicleSignalListener {
    /** 批量回调，按信号产生顺序排列。 */
    void onSignalChanged(in VehicleSignalValue[] values);

    /** 订阅异常，例如信号下线或权限变更。 */
    void onError(int code, in String message);
}
