// SPDX-License-Identifier: Apache-2.0
package com.chenjim.cockpit.scene;

import com.chenjim.cockpit.scene.SceneExecution;

/** 场景执行事件回调。 */
oneway interface ISceneListener {
    /** 每次状态变化回调一次，execution.status 标识当前状态。 */
    void onSceneEvent(in SceneExecution execution);
}
