// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.scene;

/**
 * 场景定义。触发与动作用 JSON DSL 承载，避免 AIDL 表达复杂条件树。
 * DSL 字段约定见 README；动作只能是工具意图，不能是裸 shell 或任意代码。
 */
@JavaDerive(toString=true)
parcelable SceneDefinition {
    /** 调用方生成，同包名下唯一；重复注册视为更新。 */
    String sceneId;
    String name;
    /** 注册方包名，后续只能由同一包修改。 */
    String ownerPackage;
    /** 触发条件 JSON：信号、时间、位置或应用事件。 */
    String triggerJson;
    /** 附加条件 JSON，可为 null；与触发条件是 AND。 */
    @nullable String conditionJson;
    /** 动作 JSON：capability + params，交给 Agent Runtime 执行。 */
    String actionJson;
    /** 冷却时间，冷却内再次触发记 SUPPRESSED。 */
    int cooldownSeconds;
    /** 并发仲裁优先级，数值大者优先；同优先级按 sceneId 字典序。 */
    int priority;
    boolean enabled;
}
