# Bitbucket / ADE 操作参考

## 发现工具

在选定连接中使用 `discover`，按实际返回的操作名、执行器和参数调用。官方直连 `atlassian-mcp-v2` 可通过 `getAccessibleAtlassianResources` 定位站点，再用目标仓库的实际读取结果确认权限。

- 已知编号时，用 `executeRead` 调用发现的 `getBitbucketRepoPipeline`，传入目标 `workspaceId`、`repoId` 和字符串形式的 `pipelineId`。用 `listBitbucketRepoPipelineSteps` 获取步骤 UUID，再用 `getBitbucketRepoPipelineStepLog` 读取对应日志。按分支、提交或状态找实例时使用 `listBitbucketRepoPipelines`。
- 发布 UAT 时，在同一连接发现触发流水线的写操作。依据返回的 schema 传入仓库配置中的分支、custom selector 和必要变量，仅在确有发布授权且核对已有实例后调用。只读查询、权限检查和技能验证均使用读操作。
- 部分连接提供聚合工具 `bitbucketPipeline`，读操作包括 `list`、`get`、`steps`、`step.get`、`step.log`，触发动作为 `run`。

下面是聚合工具的参数示例，尖括号值必须从本项目配置和 API 返回值获得：

```json
{
  "action": "run",
  "workspaceId": "<workspace>",
  "repoId": "<repository>",
  "selector": {"type": "custom", "pattern": "<configured-pipeline>"},
  "target": {"ref_name": "<release-branch>", "ref_type": "branch"}
}
```

本会话工具曾将同时传入 `target.commit` 的请求转成 `pipeline_commit_target`，丢失 branch ref。对依赖分支的 ADE 构建应省略 commit 参数，检查返回的 `target.ref_name` 和 `target.commit.hash` 是否符合预期。

用户指定 SHA 时，触发前必须确认远端 ref HEAD 等于该 SHA。不一致不得触发，也不得移动共享分支或改成 commit-only 绕过分支依赖；检查仓库已有的固定版本发布机制，无法满足时报告阻塞。用户允许发布分支最新版本时，也先固定本次经验证的预期 SHA，再执行核对。

调用前读远端 SHA，调用后核对返回 ref 和 SHA。两者不符时不要把它当作预期发布继续推进；检查启动时间、并发提交、ADE 是否已产生副作用，使用当前工具实际提供的安全处置能力。不要假设工具支持 cancel。对会重新读取分支 HEAD 的 ADE build plan，还需要从 ADE 构建信息或 artifact 核对实际 source revision；无法证明时披露这一限制，不能声称已做到不可变版本发布。

Tag 和生产发布可能需要独立 selector、tag ref、TAG 变量或人工 gate；按仓库配置执行，不套用 branch 例子，也不因示例是 UAT 而选择 UAT。

## 会话与 REST 认证

- **官方 HTTP API。** 对目标仓库先以已配置的授权身份请求 `GET https://api.bitbucket.org/2.0/repositories/{workspace}/{repo_slug}/pipelines/?pagelen=1&sort=-created_on`。核对响应是包含 `values` 的流水线列表。OAuth 2.0 查询和触发分别使用 `pipeline`、`pipeline:write`，scoped API token 查询需要 `read:pipeline:bitbucket`，触发同时需要 `read:pipeline:bitbucket` 和 `write:pipeline:bitbucket`。由已有凭据管理器或连接器注入认证。授权和目标核对后，在同一集合 URL 使用 POST，通过 JSON 的 `target` 指定 `type: pipeline_ref_target`、分支及 custom selector，再用返回的 UUID 查询状态和步骤。[Bitbucket Pipelines REST 文档](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-pipelines/)
- **复用网页登录。** 工具支持页面会话 HTTP 并有已知、已授权的同源接口时，在该标签页内先只读核对仓库和流水线标识，让浏览器管理 Cookie 与站点要求的防伪保护。保留凭据在原会话中，避免读取、导出或复制 Cookie、令牌及认证头到脚本或日志。只读验证成功仅证明查询权限。内置浏览器的只读 DOM 求值不支持任意请求。若 API 域返回登录页、权限错误或 Resource not found，而网页能看到仓库，应报告该调用方式尚未验证成功；用户允许网页操作时，可用登录页中的 Run pipeline 并按返回编号跟踪。
- **恢复和验收。** 切换调用方式前，用仓库、分支、SHA、selector 和触发时间定位已有实例。POST 超时或网页跳转不确定时先查列表。验收时可将目标部署的应用版本标签与同一 Pod 的 Ready 状态关联，再独立请求服务健康和就绪接口。基础容器镜像标签不能单独证明应用版本。

## 匹配和续接

查询近期实例，比较 repository、selector、ref、commit、环境和部署服务。接口过滤字段以 schema 为准，必要时读取目标 pipeline YAML 解析环境。不要只按“最新一条”或相同 commit 匹配。记录 UUID 后用 UUID 读取，避免序号或列表变化带来的混淆。

发现同环境、同服务的其他版本正在 apply 时，串行等待它完成，再确认本次应发布的版本；不要启动两个相互覆盖的 rollout。已完成的失败实例只有在确认原因和副作用后才可按 skill 的重试边界重新触发。

## 常见现象与证据边界

| 现象 | 含义与处理 |
| --- | --- |
| `source_version is none` | ADE 缺少来源版本，曾由 commit-only target 导致；确认日志、ref 和 pipeline 变量。只有原实例已结束且未进入部署时，才改为正确 branch/tag target 重发。不是应用编译失败。 |
| `BUILD SUCCEEDED` | 只证明构建阶段成功；继续检查 artifact、update 和 apply。 |
| `apply deployment status: success` 后仍有 readiness 日志 | 更新已被接受，rollout 尚未确认完成。 |
| `some pods is not ready` | 等待 Pod 就绪；不立即重跑，按配置超时判断。 |
| `version is not equal` | 当前版本检查未收敛；核对 expected revision/artifact，等待最终结果，持续失败时诊断版本来源。 |
| `apply deployment succeed in k8s` 且检查成功 | ADE 已确认部署；仍核对整个 pipeline 的最终状态和目标 SHA。 |
| 工具超时、断线或用户中断 | 先按 UUID 查询，若尚无 UUID 则 list 匹配本次实例；不能默认触发失败。 |
| pipeline 成功但没有健康检查 | 只能证明定义的步骤成功；查询 ADE/集群健康证据，或报告未验证。 |

## 发布结果模板

简短输出即可，不要求额外生成报告文件：

- 服务 / 环境：来自本次已确认目标。
- 版本：仓库、分支或 tag、完整或可识别的 SHA。
- 流水线：可点击链接与最终状态；必要时区分失败尝试和成功尝试。
- 验证：本地相关测试、ADE 构建、update、apply、健康／版本检查各自实际结果。
- 限制：未验证的真实环境行为、未通过的检查、需要用户处理的权限或连接问题。
