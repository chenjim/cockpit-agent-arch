# 权限与安全接口

三类机器可读定义，配合 [docs/06](../../docs/06-safety-policy.md) 的规则说明使用。示例值全部虚构。

| 文件 | 作用 |
|---|---|
| [permissions.json](permissions.json) | 权限登记表，工具 `policy.requiredPermissions` 只能引用这里的键 |
| [confirm-token.schema.json](confirm-token.schema.json) | R2/R3 确认令牌声明，含参数摘要、有效期与签名 |
| [policy-rule.schema.json](policy-rule.schema.json) | 策略引擎的单条规则，按优先级匹配，未命中默认拒绝 |
| [audit-event.schema.json](audit-event.schema.json) | 审计事件，只记摘要与白名单字段，哈希链防删改 |

## 令牌校验顺序

执行端拿到令牌后依次校验，任一步失败返回 `2003`，并记审计：

1. 签名有效，`kid` 在本地公钥集内
2. `issuer=cloud`，`subject` 与当前用户、设备一致
3. `capability` 与本次调用一致，不允许跨能力复用
4. `paramsDigest` 与本次业务参数按 JCS（RFC 8785）规范化后重算的摘要一致
5. 当前时间在 `issuedAt` 与 `expiresAt` 之间，且总时长不超过 120 秒
6. `nonce` 与 `tokenId` 未被使用过；用过即拒绝（单次使用）
7. R3 还需 `identityProof` 有效且未过期

离线时拿不到云端签发，R2/R3 直接拒绝；R0/R1 不依赖令牌，本地照常执行。

## 策略匹配

- 规则按 `priority` 降序，同优先级按 `ruleId` 字典序，保证结果确定
- `match` 内各条件之间是 AND；只写 `network` 这类单条件也合法
- 参数级条件走 `match.params`：等值（`equals`）与数值阈值（`numeric.gt/gte/lt/lte`），不写复杂表达式
- 全部未命中时默认拒绝，`reasonCode=NO_RULE_MATCHED`
- 规则版本随审计落库，便于回溯“当时为什么放行”
- 策略包必须签名，加载失败按拒绝处理（fail-closed）

## 审计

- 只记 `paramsDigest` 与白名单 `paramSummary`，不落原始敏感参数
- 追踪与降级字段：`traceId` 贯穿端云意图，`degraded` 标记是否降级，`idempotentHit` 标记是否命中幂等去重
- `prevHash` 串联成链，首条为 `genesis`；断链即视为被删改
- 本地滚动窗口 + 定期上传云端副本，留存周期见 [07-open-questions](../../docs/07-open-questions.md)
- 默认拒绝（`NO_RULE_MATCHED`）的 `ruleId`/`ruleVersion` 记 null，不虚构规则
- 审计写入失败不得阻断执行，但必须上报计数并在下次启动补传

## 校验

```bash
python3 scripts/check_safety.py
```

校验项：三份 Schema 本身合法、内嵌示例能过各自 Schema、工具契约引用的权限都已在登记表登记。
