# 车控接口

车控服务（VCS）常驻系统应用，对上层暴露两组 AIDL：写操作走 `IVehicleControl`，读与订阅走 `IVehicleSignal`。两者分开，避免高频信号回调阻塞写操作。

`execute` 自 v2 起为**异步**：同步阻塞会把 client 的 binder 线程押在 VCS 的排队与回读上，`timeoutMs` 只是业务字段，保护不了 binder 调用本身。

## 文件

| 文件 | 作用 |
|---|---|
| `IVehicleControl.aidl` | 异步执行、取消、查版本（API_VERSION = 2） |
| `IVehicleControlCallback.aidl` | 执行结果回调，`oneway`，每个 `requestId` 只回调一次 |
| `VehicleCommand.aidl` | 请求结构：幂等键、能力名、参数 JSON、超时、确认令牌 |
| `VehicleResult.aidl` | 结果结构：错误码、是否回读确认、耗时 |
| `IVehicleSignal.aidl` | 订阅、退订、取快照，含 `TYPE_*` 常量 |
| `IVehicleSignalListener.aidl` | 单向回调，批量推送信号变化 |
| `VehicleSignalValue.aidl` | 单信号值，带类型与时间戳 |
| `vehicle-signals.md` | 信号白名单：类型、范围、可写性、行车锁、确认等级 |

## 调用约束

1. `requestId` 由端侧生成，同一请求重试必须复用；VCS 按它做幂等去重
2. `capability` 必须能在工具契约里找到同名定义，参数结构以契约为准
3. `execute` 提交后立即返回，结果走 `IVehicleControlCallback.onResult`；**禁止在 UI 线程等待结果**
4. `timeoutMs` 由 client 侧计时，超时先 `cancel` 再回读查单，**不得直接重发**；超时后才到达的结果仍要用于对账
5. `confirmToken` 只在 R2/R3 操作必填，由云端签发并绑定参数摘要，VCS 校验不通过返回 `2003`
6. 成功状态唯一：`code=0` 时 `verified` 必为 true，只有这个组合才能播报成功

## 错误码

| code | 层 | 含义 | 端侧动作 |
|---|---|---|---|
| 0 | — | 受理且已确认生效 | 播报成功 |
| 1001 | RETRYABLE | 等待超时，可能已生效 | 回读或查单，不重发 |
| 1002 | RETRYABLE | VCS 忙，队列已满 | 退避重试，最多 2 次 |
| 2001 | INVALID_INPUT | 参数不合法或越界（含快照超 32 个） | 修正参数或追问 |
| 2002 | INVALID_INPUT | 信号只读或不在白名单 | 告知不支持 |
| 2003 | INVALID_INPUT | 确认令牌缺失、过期或不匹配 | 重新确认 |
| 2004 | INVALID_INPUT | 请求不存在或已完成（`cancel` 返回） | 按已有结果对账 |
| 3001 | UNAVAILABLE | 车辆状态不允许（行车锁、挡位、电量） | 说明原因，不重试 |
| 3002 | UNAVAILABLE | 能力未就绪（VCS 未启动、车型不支持） | 降级提示 |
| 3003 | UNAVAILABLE | 已下发 ECU，不可撤销（`cancel` 返回） | 查单确认最终状态 |
| 4001 | FATAL | 车型配置缺失 | 终止并上报 |
| 4002 | FATAL | 写入被拒或回读不一致 | 终止并上报 |

## 回读确认

`setProperty` 返回成功只代表请求被受理。VCS 在写入后订阅或轮询目标属性，确认值落在容差内才置 `verified=true`：

- **回读与写入使用同一 signalId**，不另设 `*.status.*` 状态 ID，没有命名映射要维护
- 确认超时 300ms（不含在 `timeoutMs` 内另行累加，取两者较大值）
- 数值型按区间容差比较（温度 ±0.5℃，车窗位置 ±3%），布尔与枚举要求完全相等
- 两次确认失败返回 `4002`，同时记一条审计，不做静默重试

## 并发与串行化

- 同一信号的写操作按 `requestId` 到达顺序串行，后到的排队而不是覆盖
- 不同信号可并行，VCS 内并行上限 4
- 队列满（默认 8）返回 `1002`，由调用方决定是否让用户重试

## 订阅生命周期

- listener 按 **binder 身份**匹配，不要求同一 Java 对象
- VCS 必须注册死亡通知（`linkToDeath` 或 `RemoteCallbackList`），client 进程死亡即自动退订
- `getSnapshot` 单次最多 32 个信号，超出按 `2001` 拒绝；大批量分批调用，避免触及 binder 事务上限
- `VehicleSignalValue.type` 只取 `IVehicleSignal.TYPE_*` 常量，不写裸数字

## 版本兼容

- `IVehicleControl.API_VERSION` 当前为 2：v1 的同步 `execute` 未对外发布，直接废弃，不保留兼容层
- 新增方法只追加，既有方法签名不改；client 绑定后调 `getApiVersion()`，低于自身要求就降级或拒绝服务
- structured parcelable 的**运行时**兼容由长度前缀保证：旧端跳过未知尾部字段，新端读旧数据时缺失字段为默认值
- **治理**层面的字段冻结与兼容变更检查需要 versioned AIDL；启用之前，已发布字段视为冻结，扩展数据一律走 `paramsJson`
- 删除方法或改字段类型必须升主版本，并保留旧接口一个版本周期

## 权限与边界

- 绑定需要 signature 级权限，三方应用不可见
- VCS 是唯一持有 framework `car.*` 权限的进程，Agent 不直接调 `CarPropertyManager`
- 属性白名单在 VCS 内校验，越权写入返回 `2002` 并记审计
- 审计字段：谁（调用方包名 + 用户）、何时、哪辆车、哪个信号、旧值 → 新值、结果码

## 实现状态

- 属性白名单见 `vehicle-signals.md`，按车型扩展，不改 AIDL
- 队列默认 8、回读确认默认 300ms、工具超时默认 3s；台架数据回来后只调默认值，不改接口
- AIDL 已通过编译校验（build-tools 36.1.0 + javac 21，7 个接口全部生成 Java 并编译通过）；生成代码不入库，校验入口 `scripts/check_aidl.sh`
