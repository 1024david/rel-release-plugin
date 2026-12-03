# REL 发布助手

在 Codex 中为 RateParity 准备、创建和核对例行 REL 发布单。插件提供 `routine-release-jira` Skill。

## 安装

先用自己的 GitHub 账号接受仓库访问邀请，并确认能打开此仓库。确保本机的 Git 能用该账号访问 GitHub，然后运行下面两条命令。

```powershell
codex plugin marketplace add https://github.com/1024david/rel-release-plugin
codex plugin add rel-release@rel-release-marketplace
```

安装后在新的 Codex 对话中选择「REL 发布助手」。

## 开始使用

- 只读核对。帮我查看 REL-10225 的状态、发布窗口和关联的 ISSC。
- 准备新单。请从我指定的团队和 Sprint 整理下次发布的需求，列出候选和同日已有 REL，等我确认后再建单。
- 发布前核对。按本次发布证据核对指定 REL 的版本、合并 PR 和生产包签名。

插件使用当前用户已授权的连接。查询需求需要相应的 Jira 看板或 Cadence 访问权限。创建和回读正式表单需要 Jira 与 Forms 权限。核对生产包需要相应的 Bitbucket 和 ADE 权限。

首次建单前，插件检查提前三个工作日的规则、同日重复单和发布范围。收到确认后创建并回读。Initialize 和发布证据回填在用户明确要求时办理。

## 更新或卸载

刷新 GitHub 上的插件来源。

```powershell
codex plugin marketplace upgrade rel-release-marketplace
```

卸载插件。

```powershell
codex plugin remove rel-release@rel-release-marketplace
```

如需移除整个来源，运行 `codex plugin marketplace remove rel-release-marketplace`。
