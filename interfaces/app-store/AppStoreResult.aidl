// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.appstore;

/** 商城写操作结果。code 语义见 README 错误码表。 */
@JavaDerive(toString=true)
parcelable AppStoreResult {
    String requestId;
    String packageName;
    /** 0 表示安装/卸载完成且已校验。 */
    int code;
    @nullable String message;
    /** 成功后的实际版本，失败为 0。 */
    long installedVersionCode;
}
