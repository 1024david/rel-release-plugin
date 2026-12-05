# 接口说明

## PAAS-GO Scrum 看板与迭代

PAAS-GO 的 Jira 项目 key 为 `PG`。用户按迭代查询时可指定看板全名或正整数 ID。未指定看板时，默认使用 [Team Nix 看板](https://derbysoft.atlassian.net/jira/software/projects/PG/boards/8371)（8371）。

1. **解析看板。** Jira REST 使用 `GET /rest/agile/1.0/board?projectLocation=PG&type=scrum`。Atlassian MCP 使用 `listJiraBoards`，传 `type="CMPScrum"`，按名称查找时可传 `name` 缩小范围。两个入口均按 `startAt` 读到 `isLast=true`，只保留 `location.projectKey=PG` 和 `type=scrum` 的看板。`projectKeyOrId` 按看板筛选器关联的项目查找，会遗漏位于 PAAS-GO 的 PBM Board（10069）。按名称时作去掉前后空格、不区分大小写的全名匹配，按 ID 时核对精确数值。无匹配、同名不唯一或看板不可用时，说明原因并列出可选名称和 ID，等待用户指定。显式指定的看板解析失败时暂停该次查询。
2. **解析迭代。** 用 `listJiraBoardSprints` 或 `GET /rest/agile/1.0/board/{boardId}/sprint` 读取选中看板的迭代名称、ID 和状态。未指定迭代名时，读齐分页，仅选择唯一处于 `active` 状态的 Sprint。若没有 `active` Sprint 或有多个，报告实际候选并请用户指定迭代。指定迭代名时，有 Atlassian MCP 可用 `getJiraBoardSprintData`，传选中的 `boardId`（字符串）、`sprintName` 和 `includeIssues=true`。核对返回的看板 ID、迭代列表中精确同名项唯一、解析出的迭代 ID，以及看板返回的工单 key 集合。使用 REST 时，通过同一个看板 Sprint 列表接口按 `startAt` 读完各页，精确匹配迭代名。
3. **读取候选。** REST 使用 `GET /rest/software/1.0/board/{boardId}/sprint/{sprintId}/issue`，请求 `summary,issuetype,status`，跟随 `nextPageToken` 读完。MCP 结果缺少类型等字段时，按已取得的工单 key 分页补查。MCP 只给出类型名时，用 `key in (…) AND issuetype NOT IN subTaskIssueTypes()` 取顶层项，请求 `summary,issuetype,status`。仅按 `project = PG AND sprint = …` 搜索会带入同项目其他看板的工单。查无迭代、同名不唯一、缺字段或分页失败时说明原因，保留只读状态。[Atlassian 看板 API](https://developer.atlassian.com/cloud/jira/software/rest/api-group-board/)
4. 跳过 Jira 标记为子任务的项（REST 的 `fields.issuetype.subtask`）。其余 PG 工单保留自身 key 和类型，包括 Story、Task 和 Tech Enhancement；即使有 Epic 父级也保留原 key。每个 key 只列一次。候选清单附上标题、状态，以及看板和迭代各自的名称与 ID。按 [Skill 的默认范围规则](../SKILL.md#准备字段)确定本次清单。

只读实测中，指定 Team River（8440）和 `River_20261123`（22301）得到 24 项候选。只指定 `Nix_20261109` 时，默认 Team Nix（8371）找到迭代 22414，返回 23 张工单，剔除 14 张子任务后有 9 项候选。只按 PG 项目与同一迭代查询还会多出 PG-4974。每次建单重新读取当期数据。

## Cadence 与 Jira 归父

Cadence 工时来自成员在 [Cadence 日历](https://cadence.qa.derbysoft-test.com/calendar) 人工登记的工单。选择工时来源或核对已有 REL 的覆盖时，使用当前用户已授权的 Cadence 客户端按下表读取。

| 请求 | 取值 |
| --- | --- |
| `GET /api/auth/me` | 检查 Cadence 当前会话。 |
| `GET /api/team/members` | 按完整姓名或 accountId 精确选择人员，取 accountId、self、region；多人同名时按 accountId 消歧。 |
| `GET /api/worklogs/week?start=YYYY-MM-DD` | 当前用户，start 是当周周一；响应是工时数组。 |
| `GET /api/team/member-week?accountId={id}&start=YYYY-MM-DD` | 其他成员，响应取 `entries`。 |
| `GET /api/meta/week?start=YYYY-MM-DD` | 工作台同步校验周日历。查询其他成员时加其编码后的 region。 |

按周读齐本期全部人员，按工时的 `date` 截取闭区间，以 `issueKey` 去重。每次生成候选或执行覆盖对照时重新读取。记录查询日期、人员和周期，包含未来日期时注明是当前快照。若客户端无当前会话、人员不匹配或未读齐各周，说明缺项并停在只读结果。也可使用同一日期和人员条件下已授权工具提供的完整工时快照，并注明其时间和来源。

Jira 可直接使用 Atlassian MCP 的 `searchJiraIssuesUsingJql`，传 `cloudId="derbysoft.atlassian.net"`、`jql`、`fields` 与 `maxResults`；也可向 `https://derbysoft.atlassian.net/rest/api/3/search/jql` 发送 POST：

```json
{"jql":"key in (PG-5046, PG-4890)","fields":["summary","parent"],"maxResults":100}
```

分批处理所有原始 key，跟随 `nextPageToken`，核对返回的 key 覆盖全部输入。每个 issue 取 `fields.parent.key`，字段为空时取该 issue 的 `key`。对映射结果去重，再筛 `^PG-[0-9]+$`。例如，PG-5046 直接归入 PG-4410；如果一个 Story 和它的子任务都记录了工时，Epic 和 Story 可以同时出现。发布清单不需要子单的全生命周期工时。按 Cadence 取发布候选时，对归父并去重后的 PG key 补查 `summary,issuetype,status`，核对全部 key 的类型和状态后按 [Skill 的默认范围规则](../SKILL.md#准备字段)过滤。对照已有 REL 的工时覆盖时，使用完整的归父结果。没有 Jira 批量查询能力时，可用 `GET /rest/api/3/issue/{key}` 按当前步骤请求所需字段。

## Bitbucket 标签、PR 和构建

Bitbucket Cloud REST 基址是 `https://api.bitbucket.org/2.0/repositories/derbysoft/rate-parity`。也可使用 Atlassian MCP `executeRead`，传 `workspaceId=derbysoft`、`repoId=rate-parity`。远端读操作如下。

1. `GET /refs/branches/master`（`getBitbucketRepoBranch`）取 `target.hash`。`GET /refs/tags` 遍历所有 `next`，将 tag 解引用的提交与 master 祖先核对。也可用 `git ls-remote --tags --refs bitbucket` 核实远端标签对象；本地 refs 未同步时先刷新或使用临时检出。对 master 可达的发布标签按创建时间查看，轻量标签只有提交时间，结合该仓库 `YYYYMMDD-vN` 约定按日期和数字修订号消歧。可用 `git for-each-ref --merged=<已核实的master提交> --sort=-creatordate refs/tags`。不要用当前工作分支、整个仓库不分分支的最近标签或实施日推算版本。
2. `listBitbucketRepoCommits(include=tag,pagelen=1)` 或 `GET /refs/tags/{tag}` 核实目标 commit；从合并记录取得 PR 号，以 `getBitbucketRepoPullRequest(prId=…)` 核对 `state`、目标分支和 `merge_commit.hash`。若 tag 后还有配置提交，单独说明差异。
3. `listBitbucketRepoPipelines(targetCommitHash=完整提交,sort="-created_on",pagelen=20)` → `listBitbucketRepoPipelineSteps(pipelineId=…)` → `getBitbucketRepoPipelineStepLog(pipelineId=…,stepUuid=…)`。多页继续取下一页；选成功且对应 Manager PROD 的构建，核对 Build Phase 的 tag/commit、build plan、镜像和 SHA-256。只提取核对结果，勿输出整段日志。Package Signature 是 ADE 生产包签名；同一源码 tag 重新构建时也要核对新产物。

参考 [Bitbucket Refs REST 文档](https://developer.atlassian.com/cloud/bitbucket/rest/api-group-refs/) 和 [REL Helper 字段来源](https://derbysoft.atlassian.net/wiki/x/ZwBtWAE)。

## SDLC 报告核验与回填

1. 回填发布证据时，从已核实的本次应用、环境、版本、提交和具体 ADE Build 记录出发，读取该构建历史的 `SDLC Report Jira` 工单号。指定流水线时仅使用该流水线对应构建的报告；同一 tag 重新构建时按实际构建记录辨认，不用上一期的值或推算编号。
2. 通过已授权 Jira API 读取该 SDLC 工单，交叉核对报告中的应用、版本、提交和 ADE Build 任务与本次构建一致。报告无法读取、关键信息缺失、存在多个无法消歧的候选或不匹配时，不猜测、不覆盖原值，在交付中说明待核实项。报告状态或构建成功不代表安全发现已解决；如提及扫描结果须按报告事实说明。
3. 读取 REL 当前 `SDLC Jira Tickets`（本站为 `customfield_15001`）及编辑元数据。该字段当前为单行文本，按历史单样式写入已核实的工单 key；已有相同值则无需修改。已有不同值时先核实是否属于本次范围，无法确定则保留并报告。字段不可编辑或保存失败时保留现状并说明原因。对新值执行一次 Jira 编辑，回读该字段与版本，确认与构建及 SDLC 报告一致；不因本字段重复流转或修改关联 ISSC。此字段不在当前正式表单答案中，以 Jira 主单为准，并在结果中列出报告链接及回填状态。

例如 [SDLC-23144](https://derbysoft.atlassian.net/browse/SDLC-23144) 的 Manager `20261207-v1`、提交 `4f2bd656` 和 ADE Build 均与 [REL-10336](https://derbysoft.atlassian.net/browse/REL-10336) 当次构建对应，已回填 `SDLC-23144`；编号仅作历史示例，每次须重新核验。

## 纯 API 创建并挂载正式表单

[REL-10207](https://derbysoft.atlassian.net/browse/REL-10207) 从零实测。使用同站点已授权的 Jira API 客户端，认证见[保存原表单的答案](#保存原表单的答案)。Jira 使用本站 REST v3；以下 Forms 路径相对于 https://api.atlassian.com/jira/forms/cloud/{cloudId}。

1. 查重并准备本期数据。Forms GET /project/REL/form 按名称精确选取 Create Routine Release Form，核对模板 UUID 和 issueCreateIssueTypeIds。本站模板起始类型为 Task（3）；Jira 建单后自动补标题前缀并改为 Delivery Collaboration。此次替代建单沿用同次发布当天核实的 8 个 PG；Cadence 独立请求未认证，该范围记为沿用快照。新一期须核对自己的日期、需求与发布资料。
2. GET /rest/api/3/issue/createmeta/REL/issuetypes/{起始类型ID} 读取可建字段，必要时翻页。POST /rest/api/3/issue 传入本期可创建的字段、项目及起始类型；创建元数据允许时同时填写 App Name，减少自动标题生成时应用为空的机会。本例初始 Summary 为「【rate-parity】Routine Release」。枚举用选项 ID，富文本保留 ADF。201 返回 issue key；后续步骤固定使用该 key。结果不明时结合创建时间、创建人、应用和标题查重，实施日期可能尚未同步。
3. Forms GET /issue/{key}/form 查实例。已有唯一同名实例时复用；缺少时 POST 同一路径，请求体为 {"formTemplate":{"id":"<已核实的模板 UUID>"}}。实测返回 200。再 GET 核实恰有一个同名实例并取其实例 UUID。添加超时先读回；遇到多份同名实例需先辨认。保留其他表单。
4. GET /issue/{key}/form/{实例UUID} 读取设计和已有答案，按 design.questions 的 jiraField 合并本期数据，再按[保存原表单的答案](#保存原表单的答案)执行公开 PUT。对于新单缺少、创建屏未提供的字段，用本期已确认值填入表单。REL-10207 保存 22 项答案后，团队、实施日期和产品自动回写 Jira。回读逐项核对表单、主单关联字段以及从参考单复用的报告与检查计划。若写入结果不明，先读回，复用已有单号和实例。
5. 初建完毕核实 Open，并完成[标题核验与修正](#标题核验与修正)。默认按[流转及 ISSC 核验](#initialize-与-issc-核验)执行一次；用户明确要求保留 Open 时不流转。REL-10207 的 REST 流转返回 204；约 5 秒后自动创建草稿 [ISSC-49409](https://derbysoft.atlassian.net/browse/ISSC-49409)，随后核实双侧 ISSC blocks REL、Target Created 为 true 和 Create Target Issue 评论。

## 标题核验与修正

- 建单时向 Jira REST、正式表单或 REL Helper 提交无版本的基础 Summary `【rate-parity】Routine Release`。RateParity Manager 初建主单的目标 Summary 为 `[rate-parity-manager] 【rate-parity】Routine Release`。按当前 schema，待补证据可留空时留空，必填且明确允许 `todo` 时仅在对应证据字段使用。标题始终使用干净的样式，包含占位的历史示例仅供辨认。
- 创建、附加或保存正式表单后，以及 Initialize 前，读回同一 REL 的 Jira `summary`、App Name 和 `Create Routine Release Form` 中关联 `summary` 的问题 71。若自动规则在 App Name 写入前生成 `[]`，或将 App Version 的 `todo` 等占位拼入标题，先核对实际 App Name，再在原 REL 上同步修正主单和表单答案。以本期正确标题合并保存，避免重放旧标题或改动其他字段。等待自动规则处理后再次读取主单和表单，确认应用前缀非空、标题格式正确且两处一致；若仍被覆盖，报告实际状态，不重复建单。REL-10328 曾在创建后短暂出现 `[]`，App Name 后写入；此现象不证明自动规则的内部实现。
- Initialize 后读回原 REL 和新关联的目标单标题，确认证据占位未进入目标标题。两单可保留各自的应用或环境前缀。出现偏差时按已授权范围处理并回读，不重复流转。
- 补齐发布数据时默认包含标题；本期实际生产包的 tag 已核验后，同步正式表单和 REL 主单，使用 `[rate-parity-manager] <已核实 tag> 【rate-parity】Routine Release`。历史 tag、待补证据和演练值不进入本期标题。

## 正式表单创建（历史网页证据）

以下仅为历史证据；本技能执行时使用[纯 API 创建并挂载正式表单](#纯-api-创建并挂载正式表单)，不使用浏览器登录态。

Jira REL 看板的 [Create Routine Release](https://derbysoft.atlassian.net/jira/core/projects/REL/forms/form/direct/3/3) 使用 ProForma 内部请求。浏览器正式提交在 [REL-10203](https://derbysoft.atlassian.net/browse/REL-10203) 上返回 `201 Created`，响应为 `{"id":"607049","key":"REL-10203"}`。直接调用只使用可以访问此站点内部请求的已授权连接。Jira 公共 REST 或 REL Helper 的认证可用时，仍需分别验证其对这个内部请求的访问能力。

```http
POST https://derbysoft.atlassian.net/rest/proforma/internal/1/issue
Content-Type: application/json

{
  "form": {
    "answers": "<本期按问题 ID 编码的答案对象>",
    "fieldAnswers": "<本期按当前模板生成的关联字段答案对象>",
    "templateFormId": "df8bffb0-1966-48ff-834d-63700c38d82d"
  },
  "fields": {"project":{"id":23991},"issuetype":{"id":"3"}}
}
```

两处尖括号是 JSON 对象占位示意。模板 ID、问题 ID 和选项 ID 取自实测的站点/模板，发送前按当前模板核对。按问题类型填写 `{ "text": "…" }`、`{ "date": "YYYY-MM-DD" }`、`{ "choices": ["…"] }` 或 `{ "adf": { "type": "doc", "version": 1, "content": […] } }`。选择题保留选项 ID 的字符串类型。下表为历史实测字段和答案。占位示例按当前必填性核对后使用，标题遵循[标题核验与修正](#标题核验与修正)。

| 问题 ID | 字段与示例 |
| --- | --- |
| 71、143、76、93、137 | Summary `【rate-parity】Routine Release`、App Name `rate-parity-manager`、App Version `todo`、Package Signature `todo`、Maximum Downtime `0`。 |
| 83 | Implementation Date，默认取目标发布日期；提前量不足时按[临时实施日规则](#临时实施日与恢复目标日期)填写。 |
| 72、125、126、138 | Target Issue Type `14949`（ISSC）、Team `12747`（go）、Implementation Time `15261`（06:00–06:59 UTC）、AWS Locations `14961`（Oregon）。 |
| 144、145、147、150 | Client(s) `ALL`、Routine Release Category `14939`（Feature Release）、Target Issue Change Type `12148`（Normal）、Change Risk `12153`（Low）。 |
| 157、158、159 | CSI: Billable `26539`（Standard）、DS: Products `26521`（PROD/Exchange Rate Parity）、DS: Customers 空数组。 |
| 47、48、56、64、129 | Implementation Plan、Rollback Plan、ADE Links、Code Review Record、Release Notes（依次对应 47、48、56、64、129）。已按原生表单控件 ID 核对，均使用 ADF。Release Notes 每个本期 PG 用一条 Jira Smart Link。 |

请求前按[查重](#jira-查重与回读)留存本期实施日、应用与 PG 集合。已在 DevTools 展开完整的 Request Payload，对两组答案逐项比对。在上述模板的 Feature Release / ISSC / Oregon 配置下，`answers` 含上表 22 项；`fieldAnswers` 中这 22 项的 JSON 值均相同，另有 `"139":{"choices":[]}` 和 `"152":{"choices":[]}` 两项。Release Notes 的 ADF 使用 paragraph 下的 inlineCard（attrs.url 指向本期 PG），各项之间有 hardBreak。模板或条件选择变化时重新核对问题集合。使用以下表达式可生成本配置的 JSON 对象；`answers` 是按上表从本次发布数据生成的对象。

```python
payload = {
    "form": {
        "answers": answers,
        "fieldAnswers": {**answers, "139": {"choices": []}, "152": {"choices": []}},
        "templateFormId": "df8bffb0-1966-48ff-834d-63700c38d82d",
    },
    "fields": {"project": {"id": 23991}, "issuetype": {"id": "3"}},
}
```

本次证据为页面建单成功，独立认证客户端的实单 POST 尚未实测。客户端收到 `201` 和 key 后回读原单，核对 `Create Routine Release Form`、本期全部字段及 PG。超时或响应缺 key 时先按查重条件和提交时间只读找回，结果不明确时暂停写入。

已观察到表单在工单页加载时发出 `POST /gateway/api/proforma/cloudid/{cloudId}/api/cloud/issue/{issueId}/form/{formId}/fielddata` 并返回 `200`。它读取已有表单的关联字段数据。用能读取表单实例的已授权工具核对表单名称和字段。公共 Jira 建单、已有单的 Forms 附挂和提交使用各自接口。参考 [Jira Forms 文档](https://developer.atlassian.com/cloud/forms/rest/api-group-forms-on-issue/)。

## REL Helper 创建

**Windows 客户端**　从本技能目录启动下列命令，使用支持持续标准输入的终端（自动化执行时启用 PTY），并在该进程中完成操作。可用 `--work-dir` 指定当前用户专用的全新暂存目录。默认使用系统临时目录，并在授权后输出路径。

```powershell
python -X utf8 -u scripts/rel_helper.py
```

1. 客户端检查服务端最低兼容版本并发起新的 Jira OAuth。它仅在需要用户同意时打开 Atlassian 官方授权页。提示用户校验应用和站点，等待客户端输出 `AUTHENTICATED`。令牌只驻留在当前进程内存。
2. 输入 `map PG-<本期来源号>`。等到 `MAPPING_READY`，读取暂存目录中的 `mapping.json`，按下文契约从实际 schema 填好 `confirm.json`。文件只含本期表单数据。每个 tab 的全部 schema 字段均须在请求中出现，包括只读值及可选的空值。
3. 核对请求，再在同一进程输入一次 `confirm`。发送前客户端将 taskId 及幂等标识写入 `submission.json`，成功后输出 `CREATED REL-…` 并保存 `result.json`。发生超时或错误时保留这组文件，先只读核对 Jira；重开进程不会自动重提。回读成功后输入 `quit`，释放会话。下次启动重新走正常授权流程。

公司 [REL Helper 指南](https://derbysoft.atlassian.net/wiki/x/tgDFWAE)支持从一个业务 Issue 或 Jira Release 创建 REL。这是正式 shortcut 之外的公司建单渠道。下列契约来自[官方发布的扩展 1.1.2](https://derbysoft.atlassian.net/wiki/x/yADOUgE)。使用已授权的 Helper 客户端；Jira 连接器登录成功只代表可以查询 Jira。正常登录为 Jira OAuth：客户端 GET `/api/v1/auth/jira/authorize-url`，完成用户授权后 GET `/api/v1/auth/jira/callback-result?state=…` 取得该服务的 session。业务请求由已授权客户端发送 `Authorization: Bearer <Helper session>` 和 `X-Plugin-Version`；让客户端管理会话，不导出 Cookie 或令牌。服务升级时以当前客户端契约为准。

默认基址为 `https://jira-release-management.derbysoftsec.com/jira-release-management`。一次只创建一个映射任务。已有本期 Jira Release 时可作为来源，否则从当前已核实的 PG 需求选择与应用对应的 Issue 作为映射起点，并显式填入**全部**本期 PG 父单。以下尖括号是运行时值。

```http
POST /api/v1/rel/mapping-tasks
Content-Type: application/json

{"sourceType":"ISSUE","sourceKey":"<本期 PG 来源单>","projectKey":"PG"}
```

读取 `taskId`。有 `success` 包装时先确认成功再取 `data`，无包装则读取返回对象。`GET /api/v1/rel/mapping-tasks/{taskId}`，直至 `status=WAITING_CONFIRM` 且有 `tabSchemas`；`FAILED` 时读取 `blockingIssues`。插件每 2 秒查询，60 秒超时。已有任务优先使用原 taskId 恢复。来源为 Jira Release 时，使用 Helper 搜索返回的 release key、project key 和 `sourceType=RELEASE`，不要把参考 REL 单号作为创建来源。

用返回的 `tabSchemas`、映射值及当前应用数据构建下列 body。`tabFields` 是以真实 tabKey 为键的对象，每个 tab 的字段来自 `tabSchemas[].fieldGroups[].fields[]`。按 `fieldKey`、`controlType`、`required`、`readonly`、`options` 和 `subFields` 解释默认 `value`，保留公共页和选中的环境页。提交数组的元素为 `{fieldKey,value}`；按 1.1.2 客户端约定把最终 value 序列化为字符串：普通数组以换行拼接，`appDeploy` 是 `{"apps":[…]}` 的 JSON 字符串，附件/图片是附件信息数组的 JSON 字符串。按实际映射和本次阶段填写 Summary、Release Notes、实施日与时段、应用、版本、包签名、审查链接和实施回滚计划；检查动态必填项，防止继承来源 Issue 的旧值。`selectedTypes` 仅选本次目标环境，参考单为 `["ISSC"]`。

以下为构建待定时历史使用的 ISSC `appDeploy` 结构，整个对象应序列化为字符串。按当前 schema 填写，已有可核实的值直接使用，允许留空时留空。必填且支持 `todo` 的待补字段才使用占位，包括适用时的 COMMON `codeReview`。本期 Summary 另按[标题核验与修正](#标题核验与修正)处理。

```json
{"apps":[{"appName":"rate-parity-manager","overrides":{"appVersion":"todo","packageSignature":"todo","sdlc":"todo","awsLocations":["us-west-2 (Oregon)"],"adeLinks":"todo"}}]}
```

```http
POST /api/v1/rel/mapping-tasks/{taskId}/confirm
Content-Type: application/json

{"tabFields":{"<tabKey>":[{"fieldKey":"<schema 中的字段键>","value":"<按字段类型填写>"}]},"selectedTypes":["ISSC"],"idempotencyKey":"<本次确认标识>"}
```

首次发送前记录 taskId 和 idempotencyKey；客户端标识格式为 `idem-` 加当前毫秒数，confirm 超时为 180 秒。客户端不会自动重试此 POST，服务端相同 key 的幂等保证尚未验证。解包后取 `relKey`。超时或缺少 key 时，先查 Jira 中同一实施日、报告人、应用和 PG 清单；可用原 taskId 辅助查映射状态，任务 GET 尚未证实可恢复确认结果。若仍不确定，暂停所有写入，保留现场。只有可靠确认原调用未建单，才可按原任务和原 key 恢复。正式表单操作见[纯 API 创建并挂载正式表单](#纯-api-创建并挂载正式表单)。

## Initialize 与 ISSC 核验

按 [公司发布流程](https://derbysoft.atlassian.net/wiki/spaces/MSF/pages/4439343144/beta+Release+Processes)，发布人在 Open 执行 `Initialize` 后，目标单由 Jira 自动化异步创建。对已确认目标类型为 ISSC 的 Feature Release，预期为已关联的 `ISSC-…`，初始状态为 `Draft`。

在 REL-10203 的网页 Network 中实测，点 Initialize 打开对话框，选择审批人并提交后，浏览器发出同站点 `POST /secure/CommentAssignIssue.jspa`，Form Data 包含 `action=261`、`id=607049`（REL 的数字 ID）、`pid=23991`、`customfield_14646`（审批人 accountId）、`description`、`customfield_14651`、`customfield_15095`，响应 `200 OK`。该页面表单使用网页会话和对话框字段。独立客户端使用下列 Jira REST v3 流转接口，并按其 JSON/ADF 格式发送；不复制浏览器会话头或表单令牌。此案例执行的是网页提交，未在这张单上重复试发 REST 流转。

北京时 14:26:57 原单进入 Initialed，14:27:02 系统创建草稿 [ISSC-49400](https://derbysoft.atlassian.net/browse/ISSC-49400)，14:27:05 建立 ISSC blocks REL 链接并回写 Target Created 字符串 `true`，14:27:06 原单出现 Create Target Issue 评论。仅执行了一次 Initialize。独立客户端按同一组结果验收，不另发 ISSC 创建请求。

1. 读指定 REL 的状态、日期、Target Issue Type（`customfield_14658`）、Target Created（`customfield_14707`）、`issuelinks` 和正式表单。按[标题核验与修正](#标题核验与修正)回读并校正主单及正式表单标题。用同一原单号向 Jira 查询 `GET /rest/api/3/issue/{key}/transitions?expand=transitions.fields`，从结果选 `name=Initialize` 且目标状态为 `Initialed` 的 transition。实查 ID 为 `261`，以当前结果为准。
2. 走 Jira REST `POST /rest/api/3/issue/{key}/transitions`，请求至少含 `{"transition":{"id":"<当前可用 ID>"}}`。使用连接器时调用 `transitionJiraIssue`。按 transition metadata 和已核实的发布数据填流转屏幕字段。当前模板元数据包括 Release Check Plan（`customfield_15095`）、Release Notes（`description`）、Rollback Plan（`customfield_14651`）和 PaaS Release Approver（`customfield_14646`）。保持原单中已核实的值及 ADF，审批人用本期明确指定的 Jira accountId，否则读取选定参考 REL 的 PaaS Release Approver（`customfield_14646`）并核验其 accountId 有效且适用；缺失、无效或不可核实时请用户指定。Jira 公共 REST 正常返回 `204 No Content`。参考 [Jira REST Transitions](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/#api-rest-api-3-issue-issueidorkey-transitions-post)。
3. 回读原 REL，确认其状态为 `Initialed`，并核对 `customfield_14646` 与本次选定的审批人 accountId 一致，然后短时间内只读重查 `issuelinks`、Target Created、活动记录和评论。查对来自 ISSC 项目的实际关联 key，读取该 ISSC 校验链接方向、状态及标题，核对原 REL 标题。可辅以 JQL `project = ISSC AND issue in linkedIssues("REL-…")`。参考 [REL-9971](https://derbysoft.atlassian.net/browse/REL-9971) 实际由 [ISSC-48673](https://derbysoft.atlassian.net/browse/ISSC-48673) blocks REL，Target Created 为 `true`，另有 Create Target Issue 记录。
   纯 API 实测（REL-10205，2026-11-27，北京时间）：确认原单 Open、目标类型 ISSC、正式表单已保存及审批人后，调用 transitionJiraIssue 一次，传入当次查得的 transitionId 261 和 customfield_14646 的 accountId，其余已填流转字段沿用原值。15:06:03 进入 Initialed，15:06:09 自动生成草稿 ISSC-49407，15:06:14 建立 ISSC blocks REL 关联，15:06:15 回写 Target Created，15:06:16 出现 Create Target Issue 评论。首次回读曾暂时为空，两侧工单及关联 JQL 随后均确认同一个 ISSC。此例的审批人及 ID 不作为固定默认值；按本期所选参考 REL 实时读取。

4. 状态已经改变但没有关联 ISSC 时，报告 REL 当前状态、标记、相关活动及链接核对结果，保留原单供后续检查 Jira 自动化执行记录。超时也先读回状态和记录。预期的 ISSC 由 Jira 自动化创建，重复流转或直接建 ISSC 会破坏查重和关联。

## 临时实施日与恢复目标日期

1. 按北京时间和公司工作日历计算最晚建单日。目标日期的前一天起倒数第 3 个工作日，跳过休息日和节假日，计入调休上班日。若今天已过截止日，从目标日期次日起逐日往后查找最早可用的发布日，直到该日的最晚建单日不早于今天，得到最早可选日。未指定临时日期时，默认从最早可选日再顺延 2 个公司工作日；如该日无可用窗口，取下一可用发布日。用户指定临时日期或顺延天数时，按指定值选择并重新核对提前量。日历不明确且影响结果时，先确认相关日期。提前量不足的提醒仍需给出；临时填表日期不会补足实际客户通知提前量。
2. 预览和查重时保留目标发布日期、临时实施日、应用和范围。创建时将临时日期写入 Implementation Date，实施计划的日期提示与字段保持一致，并在计划注明「临时实施日 YYYY-MM-DD，目标发布日期 YYYY-MM-DD，进入 Initialed 后恢复」。继续使用本期已确认的发布范围。拿到 REL 单号后始终在同一张单续办。
3. 确认原单为 `Initialed` 后，检查目标发布窗口仍可用并读取原表单和主单。按[保存原表单的答案](#保存原表单的答案)在同一个 Create Routine Release Form 中把 Implementation Date（问题 83，Jira `customfield_13102`）和 Implementation Plan（问题 47，Jira `customfield_13130`）更新为目标日期，移除临时日期提示，保留其他答案及原实施时段，另有指定时段时同步对应字段与计划。发送前按当前模板确认映射。若两处日期及计划已符合预期，只做回读。若实施日已被另改、表单与主单不一致或 API 拒绝，报告实际日期和待办事项。
4. 回读主单及正式表单的日期、时段和实施计划，并读取已关联 ISSC 的日期。若 ISSC 仍保留临时日期，列出两侧实际日期并标注待同步，等下一次正常流转再核对。无需为了改期重复 Initialize、另建工单或触发部署。

## 保存原表单的答案

先确认原 REL、应用、目标环境与实施日。按[构建核验](#bitbucket-标签pr-和构建)比较最新记录时，查看各步实际构建的应用、环境、完成时间、产物和 SHA-256；同名步骤可能构建 Stream，较新流水线也可能全部是 UAT。用合入 master 的 PR、tag、提交和对应 ADE PRODUCT 构建作交叉核对，构建详情页用于核验产物和签名。ADE Links（表单问题 56 / Jira customfield_14652）填写目标应用在 ADE PRODUCT 的 Deployment 发布页；具体链接从匹配当前应用及环境的参考 REL 取得。创建渠道返回默认映射时也须核对该字段。若用户要的是最新记录，而最近的生产包早于本次范围，将其作为带日期的构建快照，在实施计划内明确覆盖情况及发布前的复核或替换安排。

1. 从目标工单的表单实例列表按名称精确选取 Create Routine Release Form，记下 issue 数字 ID、该实例 UUID、当前可编辑状态及整份答案。初建请求使用的模板 UUID 与已挂载实例 UUID 用途不同。公开 Forms API 可以用 GET /issue/{key}/form 枚举实例，GET /issue/{key}/form/{formId} 读取问题设计和现有答案。
2. 保留所有未改的问题和富文本结构，按当前模板更新 App Version (76)、Package Signature (93)、ADE Links (56)、Code Review Record (64)，本期实际构建 tag 已核验时，补齐数据默认同步标题 (71) 中的版本，用户明确排除标题时除外。按本次回填范围更新 Implementation Plan (47)。Code Review Record 用本期合并 PR 的 inlineCard。初建时按选定参考 REL 准备 ADE Links、Implementation Plan 和 Rollback Plan (48)，核对链接与本期应用、环境及实施窗口一致。REL-9971 的示例为完整可点击的 PRODUCT/kube/deployment?pageNumber=1 地址（保留原链接的 #/app/），实施计划第一段以红色加粗提示本期发布日期和北京时间，随后分段列出可点击的 PRODUCT/kube/configmap 和同一应用 Deployment 地址，回滚计划为“使用ADE回滚至上一版本”。需要说明旧包时在实施计划末尾保留简短复核说明。保存前复核本期发布窗口、全部 PG 链接和回滚计划；如原值发生并发修改，基于新的答案重新合并。
3. 以下为历史网页证据，本技能仅使用第 4 步公开 API。网页入口为原单「已附加表单 → 对应表单的 … → 编辑表单 → 保存」。在 REL-10203 实测，页面发送以下请求，返回 200 OK。请求体根对象就是按问题 ID 编码的整份答案映射，本次包含 24 项（含 139 和 152 的空选项）。不带 answers、form 或 fieldAnswers 外层。随后页面 POST fielddata 刷新关联字段。保存时不要执行提交或状态流转。

```http
PUT /gateway/api/proforma/cloudid/{cloudId}/api/frontend/jira/issue/{issueNumericId}/form/{formInstanceUuid}/answers
Content-Type: application/json
```

4. 独立客户端使用已授权的 [Atlassian Forms API](https://developer.atlassian.com/cloud/forms/rest/api-group-forms-on-issue/) 执行 Save form answers。其公开契约为 `PUT https://api.atlassian.com/jira/forms/cloud/{cloudId}/issue/{key}/form/{formId}`，JSON 为 `{"answers": <合并后的完整答案映射>}`。网页内部地址和公开契约的请求体不同。公开 API 的读写已在 REL-10205 验证。写入超时先读回并比较再决定是否重试。
   REL-10205 的实测使用已授权客户端通过 HTTP Basic 访问上述 Atlassian 官方 Forms 地址。使用时核对当前站点、权限和表单实例。该次表单列表与实例 GET 都返回 200，精确匹配到一个未提交、未锁定的正式表单，state.answers 含 22 项。每次使用实际读取的答案集合，勿套用网页建单时的字段数量。

   保存前核对 design.questions 中的 jiraField 与 Jira REST v3 当前字段原值。REL-10205 中的表单快照仍保留旧标题、普通文本链接及未格式化的计划。以已确认的 Jira 当前值对齐 71（Summary）、129（Release Notes）、56（ADE Links）、47（Implementation Plan），富文本保留完整 ADF。临写前重读表单及相关 Jira 字段，发现并发变化则重新合并。对同一实例 PUT 一次后 GET 回读，22 项答案逐项相等，主单关联字段（含 8 个 PG Smart Link）与保存前一致。该实测覆盖原有实例的读取、保存和回读；未测试创建或挂载表单。

5. 保存后复读表单及 Jira 主单，核对版本、签名、两条可打开的链接、实施计划与原 PG 集合。已生成 ISSC 时，回读其标题及描述作为对照；若用户要求同步关联 ISSC 标题，在核对实际关联和编辑权限后更新该标题并回读，不重复流转。按发布流程，关联 ISSC 可在 REL 下一次状态流转时同步。待该次业务流转实际发生，再回读同一 ISSC，逐项比对标题版本、Code Review Record 的 PR 链接、SHA256HASH 和 ADE 发布页。以实际字段值报告同步结果。REL-10207 实测至 Initialed 阶段：保存 REL 表单 65 秒后，ISSC-49409 仍保留旧快照；该例尚未验证下一次流转后的结果。

## 实际部署后的记录

- 原流水线只完成 ADE Build 或 Update 时，只能核对构建证据。部署结果需要独立的 ADE Apply 成功证据及同一应用、环境、版本的就绪和完成时间。核对当前 REL 的版本与本次部署一致再记录。
- 在用户授权记录部署结果时，使用 Jira 评论接口在原 REL 写一条可回读的评论，记录应用、环境、tag、完成时间（含时区）、原构建流水线和 ADE 发布证据链接。保存前查询现有评论，按应用、环境、tag 和原构建流水线 UUID 识别本次发布；能取得 ADE Apply 执行 ID 时，一并用它区分同一构建的多次部署。已有相同结果就回读复用，证据冲突先核对。写入返回不确定时先读回，确认未写入后才重试。原 REL 和关联 ISSC 按各自既有业务流程流转。

## Jira 查重与回读

- 将本次选定的参考单解析为 `REL-数字`。收到链接时，核对其 HTTPS origin 为 `https://derbysoft.atlassian.net`，从工单地址提取明确的 REL key（如 `/browse/REL-12345`），再用 key 走本站 Jira 只读接口。通过 `getJiraIssue(issueIdOrKey=referenceRelKey,view="evidence")` 确认返回的 key、REL 项目及参考字段。指定值无效、参考单无法读取或必需内容缺失时，创建前说明原因并确认可用的参考单。保留选定的 key 给后续填写和回读步骤。Jira Forms 项目模板及新单表单实例仍按[正式表单流程](#纯-api-创建并挂载正式表单)取得。
- 常用字段为 `customfield_14646`（PaaS Release Approver，读取并核验其 accountId）、`description`（Release Notes）、`customfield_14656`（应用）、`customfield_14649`（版本）、`customfield_13102`（日期）、`customfield_14659`（时段）、`customfield_14662`（包签名）。复用三项富文本字段时，按字段 ID 对照读取选定参考单与新单。Test Report Record 为 `customfield_14655`，Sonar Metrics Record 为 `customfield_14657`，Release Check Plan 为 `customfield_15095`。创建后若字段缺失或与本期预期值有偏差，用一次 `editJiraIssue(additional_fields=…)` 更新新单。值使用 ADF 文档，保留段落、换行、报告链接及检查项顺序。Release Check Plan 直接复制选定参考单的完整富文本，包括原有的 `[done]` 等标记。回读新单，比对该字段的完整内容与格式，同时核对两项记录及新单工作流状态。
- 建单前使用 `searchJiraIssuesUsingJql` 查 `project = REL AND cf[13102] = "YYYY-MM-DD"`。使用临时实施日时分别查询两个日期，按应用与需求核对是否同一次发布。刚创建的标题可能尚未补齐前缀。异常重试时也检查报告人最近创建的 REL，覆盖索引延迟或日期未持久化的情况。
- 成功后 `getJiraIssue(issueIdOrKey=relKey,view="evidence",responseContentFormat="html")`。按集合比较全部 PG key。若 Jira 将 URL 存为纯文本，用 `editJiraIssue` 只补全新单的 `description`：`contentFormat=html`，每个父单用 `<a href="https://derbysoft.atlassian.net/browse/PG-…" data-card-appearance="inline"></a>`，用 `<br>` 分行，再次回读。默认在表单核验后流转到 Initialed；仅用户明确要求保留 Open 时保留初始状态。
- 核验样例为 [REL-10061](https://derbysoft.atlassian.net/browse/REL-10061)。它由正式 shortcut 创建；已实查 Jira 字段、Smart Links、Bitbucket 远端与生产构建。此次 Cadence 使用工作台已完成的查询。接口创建已用 [REL-10063](https://derbysoft.atlassian.net/browse/REL-10063) 实测，完成 OAuth、来源 Issue 映射、单个 ISSC 环境确认，以及 Jira 回读。5 个 PG Smart Link、生产包签名及原样复用的 Release Check Plan 均已核对。
