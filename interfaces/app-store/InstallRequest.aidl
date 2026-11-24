// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.appstore;

/** 安装或升级请求。 */
@JavaDerive(toString=true)
parcelable InstallRequest {
    /** 幂等键，端侧生成，重试复用。 */
    String requestId;
    String packageName;
    /** 目标版本；低于已安装版本按降级处理，默认拒绝。 */
    long versionCode;
    /** 包下载地址，只允许商城域名白名单内的 https 地址。 */
    String artifactUri;
    /** 包体 SHA-256，下载后逐字节校验。 */
    String sha256;
    long sizeBytes;
    /** 付费或敏感权限安装必填；与确认令牌契约一致。 */
    @nullable String confirmToken;
    /** 是否允许覆盖安装同版本，默认 false。 */
    boolean allowReinstall;
}
