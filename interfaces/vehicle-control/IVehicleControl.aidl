// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.vehicle;

import com.chenjim.cockpit.vehicle.IVehicleControlCallback;
import com.chenjim.cockpit.vehicle.VehicleCommand;

/**
 * 车控服务（VCS）对上层暴露的接口。
 *
 * v2 起 execute 改为异步：同步阻塞会把 client 的 binder 线程押在 VCS 的排队与回读上，
 * timeoutMs 只是业务字段，保护不了 binder 调用本身。
 *
 * 版本策略：新增方法只追加，不修改既有签名；client 绑定后先取 API_VERSION 校验。
 * 权限：绑定需要 signature 级权限，普通三方应用不可见。
 */
interface IVehicleControl {
    /** 接口契约版本。v1 为同步 execute，未对外发布，直接废弃。 */
    const int API_VERSION = 2;

    /**
     * 异步执行一次车控请求，提交后立即返回，结果经 callback.onResult 回调。
     *
     * 同一 requestId 重复提交不会产生重复副作用。
     * client 侧按 command.timeoutMs 自行计时，超时先 cancel 再回读查单，不得直接重发；
     * 禁止在 UI 线程等待结果。
     */
    oneway void execute(in VehicleCommand command, in IVehicleControlCallback callback);

    /**
     * 取消尚未下发到 ECU 的请求。
     *
     * 返回 0 已取消；2004 请求不存在或已完成；3003 已下发、不可撤销。
     * 该返回值只说明取消结果，不代表车控动作已回滚。
     */
    int cancel(in String requestId);

    /** 查询当前服务实现的接口版本。 */
    int getApiVersion();
}
