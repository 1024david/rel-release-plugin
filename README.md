# REL 发布助手

在 Codex 中为 RateParity 准备例行发布、核对 ADE 构建与部署，并把已验证的证据回填到对应的 Jira REL。

| Skill | 用途 |
| --- | --- |
| `configure-jira-forms` | 在 Windows 上验证正式表单的读取权限并加密保存凭据。 |
| `routine-release-jira` | 从 Jira Sprint 或 Cadence 整理需求，确认范围后创建 REL、挂载正式表单，并按明确指令推进状态或回填。 |
| `ade-pipeline-deploy` | 查询 Bitbucket 和 ADE 的构建、版本与部署结果，核对原流水线和发布证据。 |

## 安装

先接受私有 GitHub 仓库的访问邀请，并确认本机 Git 能使用你的账号读取仓库。

```powershell
codex plugin marketplace add https://github.com/1024david/rel-release-plugin
codex plugin add rel-release@rel-release-marketplace
```

安装后在新的 Codex 对话中选择「REL 发布助手」。

## 配置 Jira Forms

在 Codex 的「REL 发布助手」插件详情中进入设置，或在对话里调用 `$configure-jira-forms`。在 Windows 凭据提示中填写自己的 Atlassian 邮箱和 Jira API Token。读取到 REL 项目的正式模板后，插件才会加密保存凭据。整个步骤在本机完成，无需打开浏览器。

## 连接与权限

- **Atlassian MCP**。复用自己已授权的 Atlassian 连接。未配置时，可按需连接官方 Atlassian MCP，并用自己的账号授权。Jira 看板、Bitbucket 仓库及流水线仍受账号权限限制。 [Atlassian MCP 官方说明](https://support.atlassian.com/atlassian-ai-gateway/docs/get-started-with-the-atlassian-remote-mcp-server/)
- **Jira Forms**。建单后挂载、保存和回读 `Create Routine Release Form` 需要独立的 Forms API 访问。纯 API 用法请看 [Windows 上的 Forms API 授权](plugins/rel-release/skills/routine-release-jira/references/forms-auth.md)。
- **Cadence 和 ADE**。按工时取数时使用已有 Cadence 权限，核对构建和部署时使用已有 Bitbucket / ADE 权限。

如果需要单独添加官方 Atlassian MCP，下面的命令用于一次性连接，可能启动 Atlassian 的登录授权流程。已经有可用连接时可以直接使用。

```powershell
codex mcp add atlassian-mcp-v2 --url https://mcp.atlassian.com/v2/mcp
```

## 开始使用

- **准备新单**。从 Team Nix 指定 Sprint 整理下次发布的需求。列出候选和同日已有 REL，等我确认范围后通过 API 另建，并挂好正式表单，状态保留 Open。
- **核对构建证据**。核对指定 REL 和原生产流水线对应的 tag、合并 PR、签名及 ADE 发布页。先列出差异，我确认后再回填。
- **补登部署结果**。确认本期同一版本实际部署到生产并就绪后，把结果记到原 REL。

首次建单会检查提前三个工作日的规则、重复发布单和需求范围。Initialize、回填和发布操作按对话中的明确授权执行。

## 更新或卸载

```powershell
codex plugin marketplace upgrade rel-release-marketplace
codex plugin add rel-release@rel-release-marketplace
```

卸载运行 `codex plugin remove rel-release@rel-release-marketplace`。需要移除整个来源时，运行 `codex plugin marketplace remove rel-release-marketplace`。
