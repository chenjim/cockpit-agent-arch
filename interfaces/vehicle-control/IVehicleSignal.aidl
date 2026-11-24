// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

import com.chenjim.cockpit.vehicle.IVehicleSignalListener;
import com.chenjim.cockpit.vehicle.VehicleSignalValue;

/**
 * 车辆信号订阅接口，与车控接口分开，避免高频回调阻塞写操作。
 */
interface IVehicleSignal {
    /** 接口契约版本。 */
    const int API_VERSION = 1;

    /** VehicleSignalValue.type 的取值，各端只引用常量，不写裸数字。 */
    const int TYPE_INT = 0;
    const int TYPE_FLOAT = 1;
    const int TYPE_BOOL = 2;
    const int TYPE_STRING = 3;

    /**
     * 订阅信号，首次订阅立即回调一次当前值。
     *
     * listener 按 binder 身份匹配，不要求同一 Java 对象。
     * VCS 必须注册死亡通知（linkToDeath 或 RemoteCallbackList），
     * client 进程死亡即自动退订，不允许残留失效订阅。
     */
    void subscribe(in String[] signalIds, in IVehicleSignalListener listener);

    /** 取消订阅，按 listener 的 binder 身份匹配。 */
    void unsubscribe(in IVehicleSignalListener listener);

    /**
     * 同步取快照，用于冷启动或重连后补齐。
     *
     * 单次最多 32 个信号，超出返回空数组并由 onError(2001) 说明；
     * 需要更多信号时分批调用，避免触及 binder 事务上限。
     */
    VehicleSignalValue[] getSnapshot(in String[] signalIds);

    int getApiVersion();
}
