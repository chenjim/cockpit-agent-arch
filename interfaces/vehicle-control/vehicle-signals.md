# 车控信号白名单

VCS 只接受下表内的信号，未列出的默认拒绝（返回 `2002`）。表按车型配置下发，这里给的是基线车型的示例集。

## 可写信号

| signalId | 含义 | 类型 / 范围 | 行车锁 | 确认等级 | 回读容差 |
|---|---|---|---|---|---|
| `hvac.temperature.driver` | 主驾温度 | float 16.0–30.0 ℃ | 否 | R1 | ±0.5 ℃ |
| `hvac.temperature.passenger` | 副驾温度 | float 16.0–30.0 ℃ | 否 | R1 | ±0.5 ℃ |
| `hvac.fan.level` | 风量 | int 0–7 | 否 | R0 | 精确 |
| `hvac.mode` | 出风模式 | enum 0–5 | 否 | R0 | 精确 |
| `window.position.fl` | 左前车窗 | int 0–100 % | 是 | R1 | ±3 % |
| `window.position.fr` | 右前车窗 | int 0–100 % | 是 | R1 | ±3 % |
| `seat.heating.driver` | 主驾座椅加热 | int 0–3 | 否 | R1 | 精确 |
| `sunroof.position` | 天窗 | int 0–100 % | 是 | R1 | ±3 % |
| `door.lock.all` | 全车门锁 | bool | 是 | R2 | 精确 |
| `trunk.open` | 后备箱 | bool | 是 | R2 | 精确 |
| `drive.mode` | 驾驶模式 | enum 0–4 | 是 | R2 | 精确 |
| `mirror.fold` | 后视镜折叠 | bool | 是 | R1 | 精确 |

## 只读信号

| signalId | 含义 | 类型 / 范围 |
|---|---|---|
| `vehicle.speed` | 车速 | float km/h |
| `gear.position` | 挡位 | enum 0–5 |
| `battery.soc` | 动力电池电量 | float 0–100 % |

## 回读与写入共用 signalId

不另设 `window.status.*`、`door.status.*` 这类状态 ID：写完 `window.position.fl`，就订阅**同一个** `window.position.fl` 确认实际位置；门锁、空调、天窗同理。这样回读确认没有命名映射要维护，`verified` 的判定依据是唯一且可实现的。

只有本身不可写的信号（车速、挡位、电量）才单独列在只读表。

## 行车锁规则（示例基线）

| 条件 | 限制 |
|---|---|
| 车速 > 5 km/h | 禁止开窗、开天窗、开后备箱、切换驾驶模式 |
| 非 P 挡 | 禁止开后备箱、禁止解锁车门 |
| 电量 < 10 % | 禁止长时间开启空调以外的用电功能（由策略引擎判定） |
| 儿童锁开启 | 后排车窗写操作返回 `3001` |

规则由策略引擎判定、VCS 复核；两侧不一致时以更严格的一方为准。

## 扩展约定

- 新增信号先加白名单，再补工具契约，最后改文档与图
- 只读信号不进 `IVehicleControl`，只走 `IVehicleSignal` 与 `getSnapshot`
- 涉及安全的信号（门锁、后备箱、驾驶模式）确认等级不低于 R2
