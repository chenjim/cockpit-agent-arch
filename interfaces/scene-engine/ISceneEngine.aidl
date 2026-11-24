// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.scene;

import com.chenjim.cockpit.scene.SceneDefinition;
import com.chenjim.cockpit.scene.SceneExecution;
import com.chenjim.cockpit.scene.ISceneListener;

/**
 * 场景引擎。按触发条件产生“意图”，交给 Agent Runtime 走同一套策略与确认流程。
 *
 * 场景不是特权调用方：它不能绕过行车锁、权限与确认等级。
 * 注册与启停为同步快调用，触发与执行状态通过 ISceneListener 上报。
 */
interface ISceneEngine {
    const int API_VERSION = 1;

    /**
     * 注册场景。sceneId 由调用方生成并做幂等键，重复注册同 ID 视为更新。
     * @return 0 成功；2001 DSL 非法；2002 场景不属于调用方
     */
    int registerScene(in SceneDefinition definition);

    /** 启停场景，不删除定义。 */
    int setEnabled(in String sceneId, boolean enabled);

    /** 注销场景并清理未完成任务。 */
    int unregisterScene(in String sceneId);

    /** 当前调用方可见的场景列表。 */
    SceneDefinition[] listScenes();

    /** 最近执行记录，limit 上限 50，超出按 50 处理。 */
    SceneExecution[] queryHistory(in String sceneId, int limit);

    /** 手动触发，用于测试与用户点击；requestId 同时作为执行幂等键。 */
    oneway void triggerScene(in String sceneId, in String requestId);

    /** 注册执行事件监听，按 binder 身份匹配，死亡自动注销。 */
    void addListener(in ISceneListener listener);
    void removeListener(in ISceneListener listener);

    int getApiVersion();
}
