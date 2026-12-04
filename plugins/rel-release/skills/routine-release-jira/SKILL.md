---
name: routine-release-jira
description: 为 DerbySoft RateParity 准备 REL Routine Release。按 PAAS-GO Scrum 看板和迭代读取 PG 候选，经明确确认后建单，支持 Cadence 工时来源或只读对照、Initialize 和发布证据回填。
---

# RateParity 例行发布单

用户只说“新建 REL 单”时，按初次建单处理。交付可打开的 Open 工单，返回状态、实施窗口、实际使用的参考 REL、已确认发布的 PG 清单、需求来源（Cadence 快照日期，或 Scrum 看板和迭代各自的名称与 ID）和待回填字段。用户明确要求时，用 Jira 接口将原单从 Open 流转到 Initialed，并核实 Jira 自动创建并关联的目标单。后续审批和生产部署由发布流程负责人处理。

## 准备字段

用户只问某个迭代有哪些需求时，直接按下方迭代规则只读列出候选即可。发布日期、提前量和范围确认用于实际建单。

1. 使用当前发布周期的人员和日期。默认沿用 RateParity 的 David Zhang、Lei Cao、XinChen Jiang；如用户指定范围则以其为准。双周发布且未另指定时，以计划发布周之前连续两周的周一至周日作为候选 Cadence 范围，核对当前工作台或排期。实施日默认按 Asia/Shanghai 取下周一，用户指定的日期优先。 确定实施日后先检查建单提前量：从实施日前一天起，按公司工作日历倒数，第 3 个工作日为最晚建单日（跳过休息日和节假日，计入调休上班日）。以 Asia/Shanghai 的今天比较，截止日当天仍可建单。若今天已过截止日，先告知用户指定或默认的实施日、最晚建单日及今天的日期，暂停创建，等待用户决定是否改期或明确要求按原日期继续。改期后重新计算；日历不明确且会影响判断时，先确认相关日期是否上班。
2. 并行查询同日 REL、选定的参考 REL 和本次需求候选。默认参考单是 [REL-9971](https://derbysoft.atlassian.net/browse/REL-9971)，本次可指定其他单号或本站链接，按[参考单读取规则](references/interfaces.md#jira-查重与回读)核验。需求来源按用户输入选择：
   - 按迭代准备时，先确定 PAAS-GO Scrum 看板和 Sprint，再按[看板与迭代读取规则](references/interfaces.md#paas-go-scrum-看板与迭代)读取两者交集中的 PG 工单。看板可用全名或 ID 指定。只给迭代名时沿用 Team Nix（8371），只给看板时列出该看板的迭代供用户选择。用每张非子任务工单自身的单号列候选，按 key 去重。
   - 用户选择 Cadence 工时，或既未指定看板也未指定迭代时，按[日历读取与归父规则](references/interfaces.md#cadence-与-jira-归父)读取成员人工登记的工单，逐项归到直接父单（无父单则取自身），去重后筛选 PG 单号。
   - 建单前列出来源及完整候选（单号、标题，迭代方式附类型和状态），等待用户在对话中明确回复确认全部或指定本次发布的单号。收到回复后，仅将确认项逐行写成 Release Notes 的 Jira Smart Link。范围为空、读取不完整、选择含清单外工单或仍未确认时停在预览。更换来源、看板、迭代、发布日期或选项后重新确认。恢复一次已提交的建单时沿用该次已确认的清单。
3. 初建时，本期尚未定版且未指定已完成的构建，可将版本、Code Review 和包签名填为正式表单支持的 `todo`，在实施计划注明定版后补回原单。跳过对上一期 tag、PR 和构建日志的查询。已有本期发布版本或明确要求核验生产包时，按[接口说明](references/interfaces.md)查对应的 master 提交、合并 PR 和成功的 Manager PROD 构建。沿用上期标签需用户就本期明确同意，并说明上线前还需核实最终包。
4. 从选定的参考 REL 读取本期可复用的 Summary 样式、分类与应用配置、实施时段及计划。默认参考单的 RateParity Manager 范例使用表单 Summary `【rate-parity】Routine Release`（Jira 自动加上应用和版本前缀）、`rate-parity-manager`、Feature Release、go、ALL、Standard、Rate Parity、us-west-2 (Oregon)、ISSC、Normal、Low、预计停机 0 分钟，时段为 06:00–06:59 UTC，即北京时间 14:00–14:59。按本期确认的应用、目标环境、日期和时段填写；实施计划中的日期和时间须与字段一致。ADE Links 填匹配本期应用和环境的 PRODUCT 应用发布页。实施计划复用适用的日期提醒样式、ConfigMap 和应用发布链接；回滚计划沿用适用的参考文本。发布需求、版本、签名、合并 PR、ISSC/SDLC 编号、审批及完成记录按本期证据和流程填写。具体富文本格式见[表单回填](references/interfaces.md#保存原表单的答案)。
5. 从同一参考 REL 复用 Test Report Record、Sonar Metrics Record 和 Release Check Plan。前两项优先使用本期提供的报告或指标，否则复用参考单中的适用内容（默认参考单均为 `N/A`）。Release Check Plan 原样复制所选参考 REL 的完整字段，保留分组、换行、条目顺序和全部原始标记，包括 `[done]`。回读后将整字段与所选参考单比对。创建表单未展示这三个字段时，拿到新单号后通过 Jira 接口补齐并回读。

## 创建并核验

首次提交前，记下本次发布的日期、应用、选定的参考 REL、需求来源及已确认的 PG 单号。此处及后续查重、创建、保存表单和回读核验中的“本次发布范围”或“完整 PG 集合”均指这份已确认清单。查询或回填已有工单时，以原单当前字段和本期发布证据为准。

1. 使用准备阶段的查重结果，按应用、实施日和本次发布范围识别已有 REL。Open 单的版本可能仍为 `todo`，本期工时快照也可能增长，先核对是否同一场发布，同一发布复用原单。若用户明确要求另建一张并保留原单，将原单记为查重基线并只读，再单独创建一次。存在范围冲突时，检查用户要创建的是否是另一场发布。同一 tag 在不同发布日可以复用。
2. 使用纯 API 时，先按[Forms API 授权与只读预检](references/forms-auth.md)验证当前凭据能读取正式模板。用户要求纯 API 或不打开浏览器时，凭据或模板不可用就停在提交前。预检通过后，优先走已实测的[纯 API 创建并挂载正式表单](references/interfaces.md#纯-api-创建并挂载正式表单)：Jira REST 建单，Forms API 查找或挂载唯一同名表单，保存并回读本期答案。拿到单号后，挂载、保存或流转失败均在该单上续办。若需替代渠道，核实其授权及用户意图，再参考[正式表单网页请求](references/interfaces.md#正式表单创建)或 [REL Helper](references/interfaces.md#rel-helper-创建)。一次发布只用一个建单渠道。
3. 拿到 `REL-…` 后，用 Jira 接口核对状态、日期、时间、应用、版本、签名、完整 PG 集合和所选渠道的创建记录。快捷表单的 `Work item created forms` 应有表单实例。首次提交前保留本次查重条件及可用的映射任务标识。若提交超时或结果不明，只读核对 Jira 与原任务，有了单号就结束创建。Jira 搜索暂为零、索引延迟或拿不到结果都不足以证明建单失败。在无法确定原请求未创建工单时停在这里，不通过任一渠道再次建单或确认。仅修正新单确有偏差的字段，例如把需求链接整理成逐项 Smart Link。模板字段与需求链接的偏差可合并为一次编辑，再回读比对。结束时保留创建后的工作流状态。

4. **按名称核对已附加表单。** 参考 REL 提供字段样式与可复用内容，正式表单始终由 Jira REL 项目中当前的 `Create Routine Release Form` 模板提供。使用任一建单渠道后，在新单的「已附加表单」列表中查找该精确名称。已有则复用；若缺少（包括仅有 `REL Multi-Env Form`），通过 Forms API 在新单按当前项目模板 UUID 添加一次，保留其他表单。添加结果不明时先刷新新单复查，避免重复添加或另建 REL。
   回读表单和主单，核对本次的 Summary、Release Notes 中的完整 PG 集合、应用、实施日期和时间、目标环境及发布证据；初建待补值和已授权的演练值须与主单及实施计划一致。已有实例优先通过[公开 Forms API](references/interfaces.md#保存原表单的答案)读取、保存并回读。先与 Jira 当前关联字段比对，避免把表单旧快照写回主单。初建只需保存，保留工单当前状态。交付时注明已核实的表单名称；若模板不可用或无法核实，返回已有单号和待补项，说明表单验收未完成。

## 只读对照 Cadence 工时

用户要求核对已有 REL 的工时覆盖时，读回原单的实施日和 Release Notes，按发布周期和本期成员获取 Cadence 工时快照，应用同一[归父规则](references/interfaces.md#cadence-与-jira-归父)。列出匹配的 PG、仅发布单中出现的 PG、仅工时中出现的 PG，并注明工时周期、成员和快照时间。差集反映登记工时与发布清单的覆盖差异，无法单独判定发布错误。发布范围以已确认的 Release Notes 为准，工时对照全程只读。

## Initialize 并核验目标单

用户明确要求后，用[状态流转接口](references/interfaces.md#initialize-与-issc-核验)从原单当前可用的 transitions 中选择 `Initialize` → `Initialed`。先核对正式表单、实施窗口、目标类型 `ISSC` 及流转页面字段。提交一次后检查原单状态、Jira 自动关联的 ISSC 和目标单状态。REL-10205 已实测通过 MCP 流转后自动生成草稿 ISSC；首次回查可能尚无链接，稍后重查并核对两侧。若原单已为 Initialed，直接做只读核验。状态已变而目标单未出现时，查询原单的链接、目标创建标记与记录，报告 Jira 自动创建结果，不重复流转或手工建目标单。

## 发布证据回填

用户要求为已有 REL 补齐发布证据时，在当前会话使用已授权的 Jira 接口，先读回原单，确认应用、实施日及最终需求范围。接手已结束的 Manager 生产流水线时，用 `ade-pipeline-deploy` 给出的原流水线链接或 UUID、实际构建 tag 和提交核对本期证据。指定原流水线时，证据只取本次对应的构建。按本期已合入 master 的提交核对合并 PR、发布 tag 与 ADE 生产构建，确认它们对应同一版本。将合并 PR 作为 Smart Link 写入 Code Review Record，更新 App Version 和 Package Signature（SHA-256），核对 ADE Links 指向该应用的生产发布页。尚未产生的证据保留待补。回填只更新指定工单，合并代码、打 tag、触发构建以及工单状态流转由相应发布流程负责。

用户指定按最新记录回填时，使用[保存原表单的答案](references/interfaces.md#保存原表单的答案)更新已挂载的 Create Routine Release Form 并回读 Jira。若最新生产包早于本次需求，标明构建日期及发布前仍待确认的范围，回填时以 REL 表单和主单一致为准。关联 ISSC 可在 REL 下一次状态流转时同步；该次流转完成后再核对同步结果。

部署结果按[实际部署后的记录](references/interfaces.md#实际部署后的记录)处理。确认本期同一版本在指定生产环境实际 Apply 成功且就绪后，按已授权范围在原 REL 记录结果。只读核对时列出拟更新项和待确认项。
