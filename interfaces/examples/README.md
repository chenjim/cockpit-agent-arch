# 场景样例

每个文件是一段端到端场景，字段与对应 Schema / AIDL 对齐，所有值均为虚构。

| 文件 | 场景 |
|---|---|
| `vehicle-window-open.json` | 车控写、回调、审计 |
| `charging-reserve-unknown.json` | 云端超时未知、查单、成功 |
| `scene-geofence-trigger.json` | 地理围栏触发、执行、审计 |

约束：

- 出现的 `capability` 必须在 `interfaces/tool-contract/` 有同名契约，`check_contracts.py` 会校验
- 审计事件的 `result.code=0` 表示成功，失败场景不得伪造成功结构
- 位置、账号、设备、订单号一律用 `example` 占位，不写入真实值
