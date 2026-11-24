# AGENTS.md

## 定位

座舱架构设计稿仓：车上应用与云端接口的组件图、关系图与契约定义。

非目标：可运行的代码、博客文章、车型参数与商务信息。图与接口是产物，不追求构建与部署。

## 命令

```bash
# 仓库状态与提交（当前仅本地跟踪，未配置远端）
git status
git add -A && git commit -m "<模块>: <改动>"

# SVG 转 2x PNG（与博客出图同一套 Chrome headless 参数）
google-chrome --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=2 --window-size=<W>,<H> \
  --screenshot=diagrams/png/<name>.png diagrams/src/<name>.svg
# AIDL 编译校验（已实测：build-tools 36.1.0 + javac 21）
# SDK 路径按机器配置，脚本不写死机器路径
ANDROID_SDK_ROOT=/path/to/android-sdk scripts/check_aidl.sh
# 可选覆盖：BUILD_TOOLS_VERSION=36.1.0 ANDROID_PLATFORM=android-36

# 工具契约校验（已实测：python3 3.11 + jsonschema 4.26）
python3 scripts/check_contracts.py

# 权限与安全定义校验（同一依赖）
python3 scripts/check_safety.py

# 端云协议校验（依赖 jsonschema + PyYAML，已实测：python3 3.11 + PyYAML 6.0.1）
python3 scripts/check_end_cloud.py
```

仓库无构建、无单元测试、无 lint；接口的验收手段就是上面的四个校验脚本，新增契约必须能被它们覆盖。

## 结构职责

| 路径 | 职责 |
|---|---|
| `docs/` | 编号固定的设计文档，01 上下文 → 07 未定项 |
| `docs/07-open-questions.md` | 所有未定项的唯一落点，不在其他文档里散记 |
| `diagrams/mermaid/` | 关系图、时序图、状态机，一篇 `.md` 一个图 |
| `diagrams/src/` | SVG 源文件，唯一可编辑的图源 |
| `diagrams/png/` | 2x 导出物，只生成不手改 |
| `interfaces/vehicle-control/` | 车控 AIDL 与版本兼容说明 |
| `interfaces/voice-assistant/` | 语音会话、识别事件与播报 AIDL |
| `interfaces/app-store/` | 应用包安装、卸载与校验 AIDL |
| `interfaces/scene-engine/` | 场景注册、触发与执行记录 AIDL |
| `interfaces/tool-contract/` | 工具契约 JSON Schema；`_meta/` 是元 Schema 与错误码登记表，工具文件平铺 |
| `interfaces/safety/` | 权限登记表、确认令牌、策略规则、审计事件 Schema |
| `interfaces/cloud-gateway/` | 端云信封、OpenAPI 3.1、离线队列、交易会话与状态机 |
| `interfaces/examples/` | 场景化请求响应样例 |
| `scripts/` | 校验脚本入口（`check_aidl.sh`、`check_contracts.py`、`check_safety.py`、`check_end_cloud.py`） |

新增图：先判断是关系类（Mermaid）还是排版类（SVG），不要两种各画一份同一张图。

## 约定

- **必须**：图中出现的能力，都要在 `docs/05-tool-contract.md` 或对应接口文件里有条目。
- **必须**：接口变更同步改文档描述与对应图，三者不一致视为未完成。
- **必须**：示例值全部虚构（`example.com`、假车牌、假金额）。
- **需确认**：新增顶层目录、修改 `docs/` 编号、引入 LICENSE 或第三方素材授权。
- **禁止**：提交真实域名、IP、密钥、token、公司名与车型代号。
- **禁止**：手改 `diagrams/png/`，导出物必须能由 `src` 复现。
- **禁止**：把 Mermaid 写成 `.mmd` 文件（GitHub 不渲染）。

## 坑

- **Mermaid 不渲染** → 用了 `.mmd` 独立文件 → 改写进 `.md` 的 ` ```mermaid ` 代码块。
- **aidl 报 Couldn't find import** → `.aidl` 平铺存放，`-I` 目录下没有包结构 → 用 `scripts/check_aidl.sh` 按各模块 package 暂存后再编译，不要为编译器改仓库目录；同一模块目录只允许一个 package。
- **图在别的工具里不显示** → 相对路径 SVG 在 GitHub 上能正常渲染，但粘贴到 Word、邮件、部分博客平台会丢 → 对外引用一律给 `diagrams/png/`。
- **PNG 与源不一致** → 改完 SVG 忘记重新导出 → 提交前用 `git status` 核对 `src` 与 `png` 是否同批变更。
- **图里文字溢出** → 中文字宽按 1em 估算不足 → 出图后量一遍边距，与博客出图规范一致。
