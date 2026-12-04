# Windows 上的 Jira Forms API 授权

插件使用调用者自己的 Jira 权限。纯 API 建单时，先验证 `REL` 项目能读取 `Create Routine Release Form`，再创建并在新单上附加该模板。当前 Atlassian MCP 可用于查询 Jira，但正式表单使用专用 Forms API。

## 本机配置

使用有权浏览、创建和编辑 `REL` 工单的 Atlassian 账号。已有获准的 API Token 可以复用。带范围的 Token 选择 Jira 的 `read:jira-work`、`write:jira-work`，并先实测 Forms 路径。 [Atlassian API Token 说明](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) · [Forms API 权限](https://developer.atlassian.com/cloud/forms/rest/api-group-forms-on-issue/)

使用当前 Windows 账号在自己的 PowerShell 中配置。Token 通过掩码输入，并由 Windows 加密保存在本机临时目录。请把 Token 留在本机，避免粘贴到对话、仓库或日志。

```powershell
$relJiraEmail = Read-Host 'Atlassian 账号邮箱'
$relJiraToken = Read-Host 'Jira API Token' -AsSecureString
[pscredential]::new($relJiraEmail, $relJiraToken) | Export-Clixml -LiteralPath (Join-Path ([IO.Path]::GetTempPath()) 'codex-rel-forms-credential.clixml')
```

如果已指定其他获准的注入方式，使用该方式即可。配置完成后，告诉 Codex「Forms API 已配置，先只读验证，然后继续」。

## 接口预检

- 从用户明确配置的客户端取得凭据。本机 Windows 方式只读取上文约定的文件，使用 `Import-Clixml`，不打印内容或认证头。令牌仅用于目标租户的 Atlassian 官方 API。调用时禁用重定向，并在进程内构造 HTTP Basic 认证头。
- 以当前 Jira 站点的 cloud ID 和凭据类型选择 URL。带范围的 Token 先验证 `https://api.atlassian.com/ex/jira/{cloudId}/forms/project/REL/form`；既有 Basic 客户端使用 `https://api.atlassian.com/jira/forms/cloud/{cloudId}/project/REL/form`。标准 Jira REST v3 用该凭据类型对应的同站 REST 路径。 [Atlassian Forms 认证方式](https://developer.atlassian.com/cloud/forms/rest/intro/#authentication-and-authorization)
- 用只读请求确认项目模板可见并校验账号和 Jira 权限。出现 `401`、`403` 或返回中缺少唯一正式模板时，在创建主单前报告具体阻塞。用户要求纯 API 或不打开浏览器时，保留这些限制。
- 预检通过后，按 [纯 API 创建和挂载正式表单](interfaces.md#纯-api-创建并挂载正式表单) 执行。回读主单和表单，核对发布范围、关键字段和 Open 状态。
