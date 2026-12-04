---
name: configure-jira-forms
description: 在 Windows 上为 REL 发布助手配置或更新 Jira Forms 授权，只读验证正式表单后在本机加密保存。
---

# 配置 Jira Forms

仅在用户从插件设置入口启动此 Skill，或明确要求配置 Jira Forms 时执行。此 Skill 只配置本机凭据并验证能读取正式模板。

1. 在当前 Windows 桌面会话运行本 Skill 自带的脚本。以本文件所在目录为基准解析脚本的绝对路径。

   ```powershell
   powershell.exe -NoProfile -STA -File "<configure-jira-forms.ps1 的绝对路径>"
   ```

   运行前告诉用户在本机凭据窗口填写 Atlassian 邮箱和 API Token。仅通过本机凭据提示输入 Token。脚本需要交互式 Windows 会话和访问 `api.atlassian.com` 的网络权限。若当前环境无法显示窗口，请给出实际绝对路径，让用户在自己的 Windows PowerShell 中运行同一条命令。
2. 以脚本结果为准。成功表示能读取 REL 项目的唯一正式模板，凭据已在该 Windows 用户下加密保存。取消或失败时报告原因，原凭据仍可使用。Token 的写入权限以实际 API 操作结果为准。
3. 配置完成后结束本次操作。对发布单的操作由用户另行发起。

首次获取 Token、权限范围及故障排查参见 [Windows 上的 Forms API 授权](../routine-release-jira/references/forms-auth.md)。
