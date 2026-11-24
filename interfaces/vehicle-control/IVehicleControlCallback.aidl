// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

import com.chenjim.cockpit.vehicle.VehicleResult;

/**
 * 车控执行结果回调。单向调用，VCS 不被 client 的处理速度拖住。
 */
oneway interface IVehicleControlCallback {
    /** 每个 requestId 只回调一次；超时后到达的结果仍要用于对账。 */
    void onResult(in VehicleResult result);
}
