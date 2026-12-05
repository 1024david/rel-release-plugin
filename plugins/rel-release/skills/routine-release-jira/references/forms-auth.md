# Jira 授权与 Windows 上的 Forms API 配置

## 授权顺序与只读预检

1. 只使用已授权的 API，核对目标站点、账号和操作权限，不使用浏览器登录态。标准 Jira 操作可用已连接的 Atlassian MCP；正式表单使用已配置的 Forms API 凭据。
2. 创建前以只读 API 请求确认唯一的 `Create Routine Release Form` 模板；编辑前读取原单的表单实例。
3. 缺少可用 API 凭据时，提示在插件详情配置 Atlassian 邮箱和 API Token。若账号没有项目权限、表单模板缺失或表单锁定，说明具体原因并停止写入。

## 本机配置（已有 API 授权不可用时）

使用有权浏览、创建和编辑 `REL` 工单的 Atlassian 账号。已有获准的 API Token 可以复用。带范围的 Token 选择 Jira 的 `read:jira-work`、`write:jira-work`，并先实测 Forms 路径。 [Atlassian API Token 说明](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) · [Forms API 权限](https://developer.atlassian.com/cloud/forms/rest/api-group-forms-on-issue/)

打开「REL 发布助手」插件详情，在「设置 → Jira Forms」保存 Atlassian 邮箱，再点「配置 Jira Forms」输入 Token。也可直接调用 [`$configure-jira-forms`](../../configure-jira-forms/SKILL.md)，在 Windows 凭据提示中配置。脚本通过只读请求验证正式模板，成功后才将凭据加密保存到 Windows 临时目录下的 `codex-rel-forms-credential.clixml`。后续调用仍可使用已存在的同格式凭据，或用户指定的其他获准注入方式。Token 只在专用配置弹窗中输入。

## 独立 API 接口预检

- 从用户明确配置的客户端取得凭据。本机 Windows 方式只读取上文约定的文件，使用 `Import-Clixml`，不打印内容或认证头。原生设置若已选择账号（`%LOCALAPPDATA%/RelRelease/forms-email.txt`），确认其与凭据的用户名一致；不同则请用户先为所选账号配置 Token。令牌仅用于目标租户的 Atlassian 官方 API。调用时禁用重定向，并在进程内构造 HTTP Basic 认证头。
- 以当前 Jira 站点的 cloud ID 和凭据类型选择 URL。带范围的 Token 先验证 `https://api.atlassian.com/ex/jira/{cloudId}/forms/project/REL/form`；既有 Basic 客户端使用 `https://api.atlassian.com/jira/forms/cloud/{cloudId}/project/REL/form`。标准 Jira REST v3 用该凭据类型对应的同站 REST 路径。 [Atlassian Forms 认证方式](https://developer.atlassian.com/cloud/forms/rest/intro/#authentication-and-authorization)
- 用只读请求确认项目模板可见并校验账号和 Jira 权限。出现 `401`、`403` 或返回中缺少唯一正式模板时，在创建主单前报告具体阻塞。始终保留这些限制。
- 预检通过后，按 [纯 API 创建和挂载正式表单](interfaces.md#纯-api-创建并挂载正式表单) 执行。回读主单和表单，核对发布范围、关键字段和初始状态，然后按默认流程流转并核验 Initialed；用户明确要求保留 Open 时不流转。
