# RateParity Manager 生产构建与 REL 回填

适用于 `derbysoft/rate-parity` 的 `rate-parity-manager` 生产发布。先确认本次 Git tag、目标 REL 和授权范围。

## Bitbucket Build + Update

1. 读取 `master` 的实际 `bitbucket-pipelines.yml`，确认 `deploy-prod-manager` 依次执行 Manager PRODUCT 的 Build 和 Update。Build 步骤检出 `TAG` 指向的提交并生成构建产物。Update 步骤将产物的镜像版本写入 ADE 生产部署配置。实际上线由单独的 ADE Apply 完成。
2. 查指定 tag 的提交、合入 `master` 的 PR 和近期 Manager 生产流水线。接续同一版本与目标的在途实例，已完成的实例按本次要求核对各阶段，避免重复触发。tag push 自动触发的其他服务流水线应按实际步骤识别，不能用它们的构建记录或签名代表 Manager。
3. 用户授权 Build + Update 时，优先通过官方 Bitbucket API 或已授权的 Atlassian MCP 运行。与 Bitbucket 网页 **Run Pipeline** 的参数一致：

   | 网页字段 | 值 | API 对应 |
   |---|---|---|
   | Branch | `master` | `target.ref_type = "branch"`，`target.ref_name = "master"` |
   | Pipeline | `custom: deploy-prod-manager` | `selector.type = "custom"`，`selector.pattern = "deploy-prod-manager"` |
   | TAG | 用户指定的生产 tag | `variables: [{"key":"TAG","value":"<本次 tag>"}]` |

   网页备用入口也选择 `master` 分支并把 tag 放到 `TAG` 变量。触发一次后保存流水线编号和 UUID，核对 selector、checkout 的 tag 和实际源码 SHA。通过步骤状态及日志分别确认 Build 和 Update。如果用户要求仅构建且禁止修改配置，使用 ADE 独立 Build。录入发布单或更新镜像配置均无需执行 Apply。Apply 须确认关联 ISSC 已审批，并进入约定的生产发布窗口。

## 由 routine-release-jira 回填原单

1. 流水线结束后核对同一次 Manager PRODUCT Build 的成功日志、实际 tag、源码 SHA、合入 `master` 的 PR 和该次产物的 SHA-256。使用构建阶段明确输出的包签名，避免误用 runner 镜像摘要或其他服务的签名。将流水线链接或 UUID、证据及 Update 状态交给 `routine-release-jira`。若 Update 失败且 Build 成功，分别说明结果。
2. 确认目标 REL 和本期范围后，按 [routine-release-jira 的授权顺序](../../routine-release-jira/references/forms-auth.md#授权顺序与只读预检)保存原单的 **Create Routine Release Form**。更新 App Version、Code Review Record、Package Signature 和 ADE Links。ADE Links 填本应用的 PRODUCT 发布页（`/PRODUCT/kube/deployment`）。回读正式表单与 Jira 主单的四项字段，保留其余答案和工作流状态。只读或演练时仅列拟更新项。
3. Apply 成功后核对生产运行版本、就绪状态和完成时间。有明确授权时再用 `routine-release-jira` 记录实际部署结果。Build 或 Update 成功只说明包已准备或镜像配置已更新。
