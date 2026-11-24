// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.appstore;

import com.chenjim.cockpit.appstore.AppPackageInfo;
import com.chenjim.cockpit.appstore.IAppStoreCallback;
import com.chenjim.cockpit.appstore.InstallRequest;

/**
 * 车端应用商城服务。负责包的下载、校验、安装与卸载，不负责应用运行与能力编排。
 *
 * 所有写操作异步，结果经 IAppStoreCallback 返回；同一 requestId 重复提交不产生重复安装。
 */
interface IAppStoreService {
    const int API_VERSION = 1;

    /** 安装阶段：下载。 */
    const int STAGE_DOWNLOAD = 0;
    /** 安装阶段：签名与兼容性校验。 */
    const int STAGE_VERIFY = 1;
    /** 安装阶段：写入系统包管理器。 */
    const int STAGE_INSTALL = 2;

    /** 已安装应用列表；不包含未通过校验的下载缓存。 */
    AppPackageInfo[] getInstalledApps();

    /** 单个应用信息；未安装返回 null。 */
    @nullable AppPackageInfo getAppInfo(in String packageName);

    /** 有可用更新的已安装应用。 */
    AppPackageInfo[] queryUpdates();

    /** 安装或升级。付费与敏感权限应用需带 confirmToken。 */
    oneway void install(in InstallRequest request, IAppStoreCallback callback);

    /** 卸载。系统预置应用返回 2002。 */
    oneway void uninstall(in String packageName, in String requestId,
                          IAppStoreCallback callback);

    /** 取消尚未进入 STAGE_INSTALL 的任务；已进入安装返回 3003。 */
    oneway void cancel(in String requestId);

    int getApiVersion();
}
