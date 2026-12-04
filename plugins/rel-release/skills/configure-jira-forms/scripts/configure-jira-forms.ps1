param([switch]$FromStdin)

$ErrorActionPreference = 'Stop'

if ($FromStdin) {
    [Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    try {
        $inputData = [Console]::In.ReadToEnd() | ConvertFrom-Json
        $password = ConvertTo-SecureString -String $inputData.token -AsPlainText -Force
        $credential = [PSCredential]::new($inputData.email, $password)
        Remove-Variable inputData
    } catch {
        Write-Output '本机未收到有效的 Jira Forms 配置。'
        exit 1
    }
} else {
    try {
        $credential = Get-Credential -Message '配置 Jira Forms。用户名填 Atlassian 邮箱，密码填 Jira API Token。'
    } catch {
        Write-Output '无法打开凭据提示。请在本机 Windows PowerShell 中运行此脚本。'
        exit 1
    }
}

if (-not $credential) {
    Write-Output '已取消 Jira Forms 配置。'
    exit 2
}
if ($credential.UserName -notmatch '^[^@\s:]+@[^@\s:]+\.[^@\s:]+$' -or $credential.Password.Length -eq 0) {
    Write-Output '请填写 Atlassian 邮箱和 Jira API Token。'
    exit 1
}

$cloudId = '1c063e02-b8f0-4701-b93b-c01e7d57bb9e'
$urls = @(
    "https://api.atlassian.com/ex/jira/$cloudId/forms/project/REL/form"
    "https://api.atlassian.com/jira/forms/cloud/$cloudId/project/REL/form"
)
$basic = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(
    "$($credential.UserName):$($credential.GetNetworkCredential().Password)"
))
$statuses = @()
try {
    foreach ($url in $urls) {
        try {
            $templates = Invoke-RestMethod -Method Get -Uri $url -Headers @{ Authorization = "Basic $basic" } -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 15
            break
        } catch {
            $response = $_.Exception.Response
            if (-not $response) {
                Write-Output '无法连接 Atlassian Forms API。请检查网络或代理设置。'
                exit 1
            }
            $status = [int]$response.StatusCode
            $statuses += $status
            if ($status -notin 401, 403, 404 -or $url -eq $urls[-1]) {
                Write-Output "无法读取 REL 项目表单（HTTP $($statuses -join ' / ')）。请检查 Token 及 REL 项目访问权限。"
                exit 1
            }
        }
    }
} finally {
    Remove-Variable basic
}

$matches = @($templates | Where-Object { $_.name -ceq 'Create Routine Release Form' })
if ($matches.Count -ne 1 -or -not $matches[0].id) {
    Write-Output 'REL 项目未返回唯一且有效的 Create Routine Release Form。'
    exit 1
}

$target = Join-Path ([IO.Path]::GetTempPath()) 'codex-rel-forms-credential.clixml'
$staged = "$target.$([Guid]::NewGuid().ToString('N')).tmp"
try {
    $credential | Export-Clixml -LiteralPath $staged
    if ([IO.File]::Exists($target)) {
        [IO.File]::Replace($staged, $target, [NullString]::Value)
    } else {
        [IO.File]::Move($staged, $target)
    }
} catch {
    Write-Output '正式模板已验证，但本机凭据保存失败。'
    exit 1
} finally {
    if ([IO.File]::Exists($staged)) {
        Remove-Item -LiteralPath $staged -ErrorAction SilentlyContinue
    }
}

Write-Output 'Jira Forms 已配置。已验证可读取 Create Routine Release Form，本机凭据已加密保存。'
exit 0
