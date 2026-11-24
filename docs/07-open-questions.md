# 07 未定项

当前没有未定项。所有需要决策的问题都已落定并写回对应文档，本表只保留决策归档，防止同一问题重复讨论。

维护规则：新增未定项按 P0（阻塞实现）/ P1（影响交付）/ P2（参数校准）追加；定项后把结论写回对应文档，并在归档表加一行；归档保留最近 20 条。

## 决策归档

| # | 问题 | 结论 | 落点 |
|---|---|---|---|
| 1 | 端侧进程与权限模型 | 五个独立进程（Agent、VCS、语音、商城、场景），platform 签名，SELinux 独立域，VCS 独占 `car.*` | [02](02-vehicle-side.md) |
| 2 | VCS 是否提供 SDK | 只保留 AIDL，不发布 SDK；AIDL 为唯一版本真源 | [02](02-vehicle-side.md) |
| 3 | R3 身份校验 | 统一 `identityProof`（pin/biometric/phone_otp），失败返回 `2003`，连续 3 次锁 60 秒 | [06](06-safety-policy.md)、[vehicle.door.unlock](../interfaces/tool-contract/vehicle.door.unlock.schema.json) |
| 4 | 审计留存与脱敏 | R0 30 天、R1/R2 6 个月、R3 3 年；VIN/设备号哈希、位置城市级、金额整数 | [06](06-safety-policy.md) |
| 5 | 策略包与商城包签名、灰度 | 平台根证书签发子证书，HSM 托管、年度轮换；车型 → 区域 → 账号三阶段，越线自动回滚 N-1 | [06](06-safety-policy.md)、[app-store](../interfaces/app-store/README.md) |
| 6 | 网关凭证与第三方配额 | 长期凭据只存网关 KMS/HSM；配额按厂商计，超限 `1002` 带 `retryAfterMs` | [03](03-cloud-side.md) |
| 7 | S0–S3 可用性目标 | S0/S1 99.9%、S2 99.5%、S3 不承诺；排除 `2xxx` 客户端错误 | [03](03-cloud-side.md) |
| 8 | 语音时延预算 | 唤醒/打断 <100ms；首字本地 <300ms、云端 <800ms；整句本地 <1s、云端 <2s | [02](02-vehicle-side.md) |
| 9 | 商城支付与安装衔接 | 预授权冻结 → 安装并验证 → 扣款；失败或 24h 未扣款自动解冻 | [app-store](../interfaces/app-store/README.md) |
| 10 | 第三方端侧缓存 | 不做通用缓存；仅 `cacheTtlSeconds>0` 的 R0 能力按参数摘要缓存 | [05](05-tool-contract.md)、[元 Schema](../interfaces/tool-contract/_meta/tool-definition.schema.json) |
| 11 | 场景模板与位置隐私 | 仅官方模板，随策略包签名；围栏端侧判定，不上传轨迹，只记城市级位置 | [scene-engine](../interfaces/scene-engine/README.md) |
| 12 | 离线队列容量与过期 | 默认 50 条 / 24 小时；`UNKNOWN` 条目不自动重发 | [04](04-end-cloud.md) |
| 13 | 工具检索权重与阈值 | 一次最多 8 个候选；车控常驻，长尾检索；阈值默认 0.35 | [05](05-tool-contract.md) |
| 14 | VCS 队列与超时 | 队列 8、回读确认 300ms、工具超时 3s；台架数据只调默认值 | [vehicle-control](../interfaces/vehicle-control/README.md) |
