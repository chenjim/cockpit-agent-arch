# 场景引擎接口

场景引擎把“当……就……”变成**受控的意图来源**。它自己不执行车控，只向 Agent Runtime 提交工具意图，因此权限、行车锁、确认等级与普通语音请求完全一致。

## 文件

| 文件 | 作用 |
|---|---|
| `ISceneEngine.aidl` | 场景注册、启停、注销、查询、手动触发与监听 |
| `ISceneListener.aidl` | 执行状态事件 |
| `SceneDefinition.aidl` | 场景定义，触发与动作用 JSON DSL |
| `SceneExecution.aidl` | 执行记录，含抑制原因 |

组件图见 [scene-engine-components](../../diagrams/mermaid/scene-engine-components.md)。

## DSL 约定

`triggerJson` 示例（虚构值）：

```json
{
  "type": "signal",
  "signalId": "battery.soc",
  "op": "lt",
  "value": 20,
  "debounceSeconds": 30
}
```

`actionJson` 示例：

```json
{
  "capability": "hmi.navigation.set_destination",
  "params": {"destination": {"name": "示例充电站"}},
  "note": "只表达意图，实际参数由 Agent 补全并走确认"
}
```

约束：

- `capability` 必须存在同名工具契约，禁止任意代码、shell、反射调用
- 触发条件只读信号，不得借场景引擎写信号
- `debounceSeconds` 防抖动，`cooldownSeconds` 防连发，两者都由引擎强制执行
- 离线场景只能引用本地可执行的能力；需要 R2/R3 的动作离线抑制

## 并发与仲裁

- 同场景冷却期内的触发记 `SUPPRESSED`，原因 `COOLDOWN`
- 多场景同时命中时按 `priority` 仲裁，高优先级先执行；低优先级可排队或被抑制
- 车辆状态不允许时记 `SUPPRESSED`，原因 `VEHICLE_STATE_DENIED`，不重试轰炸
- 同 `requestId` 重复触发不产生第二次执行

## 错误码

| code | 场景 | 处理 |
|---|---|---|
| 2001 | DSL 非法或能力不存在 | 注册失败，修正定义 |
| 2002 | 修改他人场景或越权引用能力 | 拒绝 |
| 3001 | 车辆状态抑制 | 记录原因，不执行 |
| 3002 | 引擎未就绪 | 降级提示 |
| 4001 | 场景配置损坏 | 停用该场景并上报 |

## 模板与位置隐私

模板只由官方发布，随策略包一起签名；用户只能组合参数并保存为本地场景，不能上传或分享，从源头省掉内容审核。

地理围栏在端侧判定：位置只在本地参与条件计算，不上传轨迹；触发事件写入执行记录时只保留城市级位置与围栏 ID，不保留原始坐标。
