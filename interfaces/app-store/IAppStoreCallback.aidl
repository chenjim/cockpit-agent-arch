// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.appstore;

import com.chenjim.cockpit.appstore.AppStoreResult;

/** 商城任务回调。进度与结果分开，结果每个 requestId 只回调一次。 */
oneway interface IAppStoreCallback {
    /**
     * 安装进度。stage 取 IAppStoreService.STAGE_*，percent 0~100。
     * 校验与安装阶段没有百分比时 percent 为 -1。
     */
    void onProgress(in String requestId, int stage, int percent);

    /** 最终成功或失败结果。 */
    void onResult(in AppStoreResult result);
}
