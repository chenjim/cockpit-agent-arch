# 05 能力契约

## 契约六要素

| 要素 | 说明 |
|---|---|
| name | 唯一标识，命名空间.动作，与文件名一致 |
| version | 语义化版本，删除字段或改枚举升主版本 |
| inputSchema | 入参 JSON Schema，枚举封闭，含必填与范围 |
| outputSchema | 出参 JSON Schema，只描述成功结构；失败走错误通道 |
| policy | 确认等级、行车锁、超时、幂等、所需权限 |
| errors | 四层错误码子集，可重试性明确 |

一个工具一个文件，元 Schema 在 `interfaces/tool-contract/_meta/tool-definition.schema.json`，错误码登记表在同目录 `error-codes.json`。

## 四类能力

| 类别 | 执行位置 | 样例工具 | 确认等级 |
|---|---|---|---|
| 车控 | 本地 ECU（经 VCS） | `vehicle.window.open`、`hvac.set_temperature` | R1 |
| 车机原生 | 车机 | `hmi.navigation.set_destination` | R2 |
| 第三方 | 云端网关 | `charging.reserve_slot` | R2 |
| 云信息 | 云端 | `info.weather.current` | R0 |

五个样例的完整定义见 `interfaces/tool-contract/*.schema.json`。

## 编排层注入字段

模型只填业务参数，下列字段由编排层填充，模型不可改写：

| 字段 | 位置 | 作用 |
|---|---|---|
| `requestId` | inputSchema（有副作用时必填） | 幂等键，端侧生成，重试复用 |
| `confirmToken` | inputSchema（R2/R3 必填） | 确认凭证，绑定参数摘要 |
| `timeoutMs` | policy | 端到端等待上限，超时先查单 |

## 工具检索

工具不能全量注入：100 个工具的 schema 既费 token，也显著降低选择准确率。

- 车控类数量可控（几十个），端侧常驻，全量注入。
- 第三方与云信息走 `POST /v1/tools/search` 召回，一次最多 8 个，通常取前 5–8 个。
- 打分阈值默认 0.35（设计默认值，待真实日志校准）；低于阈值不返回，宁缺不滥。
- 检索只返回 `name` / `version` / `score` / `deprecated`，完整 schema 由端侧按需拉取。

## 多版本共存

- 请求信封带 `toolVersion`，网关保留 `N` 与 `N-1` 两个版本。
- 未声明版本按最新路由；声明了但已下线返回 `3002`，由端侧降级或提示升级。
- `deprecated=true` 的版本只保留一个发布周期，到期前必须完成端侧升级。
- 主版本不兼容时两个版本并存，不写字段兼容层；同一请求只路由到一个版本。

## 空值语义

`null`、`""`、字段缺失三者不同义，必须在契约里写清：

| 形态 | 含义 | 用法 |
|---|---|---|
| 字段缺失 | 未提供，取默认值或按可选处理 | 可选字段的常态 |
| `null` | 显式声明“无值” | 仅当字段类型允许 null，如“清除目的地” |
| `""` | 空字符串，本身是合法值 | 仅用于确实允许空串的文本字段，不代替 null |

三条规则：

- 可选字段不写 `default` 时，缺失即“无值”，不要再用 `null` 表达同一含义；
- 禁止用 `""` 或 `0` 表示“未设置”，`0` 往往是合法数值；
- 出参不返回 `null` 表示失败，失败只走错误通道。

## 约定

- 字段命名 camelCase，与 AIDL、云端 OpenAPI 一致
- 金额用最小货币单位的整数，附 `currency` 与 `minorUnit`，禁止浮点
- 时间统一 ISO 8601 带时区，时长用秒或分钟的整数字段
- 有副作用的调用必须携带幂等键；无副作用的工具不得声明
- 变更入参只允许新增可选字段；改类型或删字段升主版本
- 成功语义唯一：出参只描述成功结构，失败由错误通道返回 code；不返回混合结构

## 校验

```bash
python3 scripts/check_contracts.py
```

## 缓存与检索

- 端侧不做通用缓存；只有 `policy.cacheTtlSeconds > 0` 的只读能力（R0）允许按 `paramsDigest` 缓存响应，过期即弃
- 涉及用户身份、位置、支付的能力一律 `cacheTtlSeconds=0`
- 检索按意图召回，一次最多 8 个候选；车控类端侧常驻，第三方长尾走检索；阈值默认 0.35，按真实日志校准
