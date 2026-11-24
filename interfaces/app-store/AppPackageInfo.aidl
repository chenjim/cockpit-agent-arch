// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.appstore;

/** 已安装应用信息。 */
@JavaDerive(toString=true)
parcelable AppPackageInfo {
    String packageName;
    String versionName;
    long versionCode;
    /** 应用声明的最低系统 API。 */
    int minApiLevel;
    /** arm64-v8a 等。 */
    String abi;
    /** 用户已授予的运行时权限，不代表全部声明权限。 */
    String[] grantedPermissions;
    /** 安装来源，如 store、factory。 */
    String source;
    boolean updateAvailable;
    /** 应用声明的 Agent 能力名列表，来自包内清单，不代表已授权。 */
    String[] declaredCapabilities;
}
