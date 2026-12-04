---
name: routine-release-jira
description: 为 DerbySoft RateParity 准备 REL Routine Release。默认从 PAAS-GO Scrum 看板的当前 Sprint 读取 PG 候选并按用户指定或默认范围建单，支持指定看板、迭代或 Cadence 工时来源及只读对照、Initialize 和发布证据回填。
---

# RateParity 例行发布单

用户只说“新建 REL 单”时，按初次建单处理。交付可打开的 Open 工单，返回状态、实施窗口、实际使用的参考 REL、本次发布的 PG 清单、需求来源（Cadence 快照日期，或 Scrum 看板和迭代各自的名称与 ID）和待回填字段。用户明确要求时，用 Jira 接口将原单从 Open 流转到 Initialed，并核实 Jira 自动创建并关联的目标单。后续审批和生产部署由发布流程负责人处理。

查询、建单、Initialize 和回填只使用已授权的 API，不使用浏览器登录态。按[授权顺序与只读预检](references/forms-auth.md#授权顺序与只读预检)核对站点、账号和本次操作所需权限；缺少 API 授权时引导用户配置，无法完成预检时停止写入并说明原因。

## 准备字段

用户只问某个迭代有哪些需求时，直接按下方迭代规则只读列出候选即可。发布日期、提前量和范围核验用于实际建单。

1. 目标发布日期默认按 Asia/Shanghai 取下周一，用户指定的日期优先。从目标发布日前一天按公司工作日历倒数，第 3 个工作日为最晚建单日，截止日当天仍可建单。提前量不足时，按[临时实施日与恢复目标日期](references/interfaces.md#临时实施日与恢复目标日期)选择留有额外余量的临时实施日，在建单预览说明两个日期及原因。临时实施日不改变已选 Sprint 或工时区间。
2. 并行查询同日 REL、选定的参考 REL 和本次需求候选。默认参考单是 [REL-9971](https://derbysoft.atlassian.net/browse/REL-9971)，本次可指定其他单号或本站链接，按[参考单读取规则](references/interfaces.md#jira-查重与回读)核验。需求来源按用户输入选择：
   - 默认按[看板与迭代读取规则](references/interfaces.md#paas-go-scrum-看板与迭代)读取所选 PAAS-GO Scrum 看板的当前 Sprint。未指定看板时用 Team Nix（8371），未指定迭代时用该看板唯一处于 `active` 状态的 Sprint。用户指定迭代名时精确匹配，支持历史迭代。用每张非子任务工单自身的单号列候选，按 key 去重。无法唯一确定当前 Sprint 或读取失败时，报告原因并停在预览；没有 active Sprint 时列出可选迭代并由用户指定，不自动选上一期或下一期。
   - 只有用户明确指定按 Cadence 工时日历取需求时，才按[日历读取与归父规则](references/interfaces.md#cadence-与-jira-归父)读取人工登记的工单，逐项归到直接父单（无父单则取自身），去重后筛选 PG 单号。工时成员默认沿用 David Zhang、Lei Cao、XinChen Jiang；双周发布且未指定工时范围时，取目标发布周之前连续两周的周一至周日，按当前排期核对。
   - 建单前列出来源及符合来源规则的完整 PG 候选（单号、标题、Jira 工单类型和状态）。按候选 PG 工单自身的 Jira 类型筛选，默认排除 `Bug`（本站当前类型 ID `1`，中文显示“缺陷”；以当前 Jira 类型元数据为准），只有用户明确指定纳入的 Bug 才可进入本期范围，且仍须符合来源规则。用户明确要求创建发布单时，直接采用筛选后的候选；用户也可指定排除项或仅纳入指定单号。已取消等状态的合格候选仍可纳入，在预览和交付中标明状态，验收状态以实际记录为准。将最终清单逐行写成 Release Notes 的 Jira Smart Link，并在交付时列出完整清单及各项状态。清单为空、读取不完整或指定了候选外的单号时停在预览并说明原因；用户要求先预览或确认时遵照执行。更换来源、看板、迭代、发布日期或选项后重新核验范围。恢复一次已提交的建单时沿用该次清单。
3. 初建时，本期尚未定版且未指定已完成的构建，待补的发布证据优先留空。仅当当前表单或 API 要求非空且接受 `todo` 时，在对应的证据字段（如 App Version、Code Review Record 或 Package Signature）填 `todo`，并在实施计划注明定版后补回原单。跳过对上一期 tag、PR 和构建日志的查询。已有本期发布版本或明确要求核验生产包时，按[接口说明](references/interfaces.md)查对应的 master 提交、合并 PR 和成功的 Manager PROD 构建。沿用上期标签需用户就本期明确同意，并说明上线前还需核实最终包。
4. 从选定的参考 REL 读取本期可复用的 Summary 样式、分类与应用配置、实施时段及计划。初建使用表单 Summary `【rate-parity】Routine Release`，RateParity Manager 主单标题为 `[rate-parity-manager] 【rate-parity】Routine Release`。标题禁止带 `todo` 等版本占位。默认参考单的其他配置为 `rate-parity-manager`、Feature Release、go、ALL、Standard、Rate Parity、us-west-2 (Oregon)、ISSC、Normal、Low、预计停机 0 分钟，时段为 06:00–06:59 UTC，即北京时间 14:00–14:59。按本期确认的应用、目标环境、日期和时段填写；实施计划中的日期和时间须与字段一致。ADE Links 填匹配本期应用和环境的 PRODUCT 应用发布页。实施计划复用适用的日期提醒样式、ConfigMap 和应用发布链接；回滚计划沿用适用的参考文本。发布需求、版本、签名、合并 PR、ISSC/SDLC 编号、审批及完成记录按本期证据和流程填写。具体富文本格式见[表单回填](references/interfaces.md#保存原表单的答案)。
5. 从同一参考 REL 复用 Test Report Record、Sonar Metrics Record 和 Release Check Plan。前两项优先使用本期提供的报告或指标，否则复用参考单中的适用内容（默认参考单均为 `N/A`）。Release Check Plan 原样复制所选参考 REL 的完整字段，保留分组、换行、条目顺序和全部原始标记，包括 `[done]`。回读后将整字段与所选参考单比对。创建表单未展示这三个字段时，拿到新单号后通过 Jira 接口补齐并回读。

## 创建并核验

首次提交前，记下本次发布的日期、应用、选定的参考 REL、需求来源及最终 PG 单号。此处及后续查重、创建、保存表单和回读核验中的“本次发布范围”或“完整 PG 集合”均指这份最终清单。查询或回填已有工单时，以原单当前字段和本期发布证据为准。

1. 使用准备阶段的查重结果，按应用、目标发布日期和本次发布范围识别已有 REL；使用临时实施日时同时查两个日期。Open 单的版本可能仍为 `todo`，本期工时快照也可能增长，先核对是否同一场发布，同一发布复用原单。若用户明确要求另建一张并保留原单，将原单记为查重基线并只读，再单独创建一次。存在范围冲突时，检查用户要创建的是否是另一场发布；明确标注仅供演练、不执行生产发布的单据不作为正式发布单复用。同一 tag 在不同发布日可以复用。
2. 先用选定渠道只读预检 `Create Routine Release Form`，确认能使用正式模板后再建主单。按[纯 API 创建并挂载正式表单](references/interfaces.md#纯-api-创建并挂载正式表单)执行 Jira REST 建单、Forms API 查找或挂载唯一同名表单，再保存并回读。拿到单号后，挂载、保存或流转失败均在该单上续办。若需 [REL Helper](references/interfaces.md#rel-helper-创建) 渠道，先核实其授权及用户意图。一次发布只用一个建单渠道。
3. 拿到 `REL-…` 后，用 Jira 接口核对状态、日期、时间、应用、版本、签名、完整 PG 集合和所选渠道的创建记录。快捷表单的 `Work item created forms` 应有表单实例。首次提交前保留本次查重条件及可用的映射任务标识。若提交超时或结果不明，只读核对 Jira 与原任务，有了单号就结束创建。Jira 搜索暂为零、索引延迟或拿不到结果都不足以证明建单失败。在无法确定原请求未创建工单时停在这里，不通过任一渠道再次建单或确认。仅修正新单确有偏差的字段，例如把需求链接整理成逐项 Smart Link。模板字段与需求链接的偏差可合并为一次编辑，再回读比对。结束时保留创建后的工作流状态。

4. **按名称核对已附加表单。** 参考 REL 提供字段样式与可复用内容，正式表单始终由 Jira REL 项目中当前的 `Create Routine Release Form` 模板提供。使用任一建单渠道后，在新单的「已附加表单」列表中查找该精确名称。已有则复用；若缺少（包括仅有 `REL Multi-Env Form`），在新单按当前项目模板添加一次（使用 Forms API 和模板 UUID），保留其他表单。添加结果不明时先刷新新单复查，避免重复添加或另建 REL。
   回读表单和主单，按[标题核验与修正](references/interfaces.md#标题核验与修正)在本次 REL 上修正空应用前缀和版本占位，等待自动规则处理后复读主单 Summary 与正式表单答案，确认与历史标题格式一致。核对 Release Notes 中的完整 PG 集合、应用、实施日期和时间、目标环境及发布证据；初建待补值和已授权的演练值须与主单及实施计划一致。按已选授权渠道[读取、保存并回读原表单](references/interfaces.md#保存原表单的答案)。先与 Jira 当前关联字段比对，避免把表单旧快照写回主单。初建只需保存，保留工单当前状态。交付时注明已核实的表单名称；若模板不可用或无法核实，返回已有单号和待补项，说明表单验收未完成。

## 只读对照 Cadence 工时

用户要求核对已有 REL 的工时覆盖时，读回原单的实施日和 Release Notes，按发布周期和本期成员获取 Cadence 工时快照，应用同一[归父规则](references/interfaces.md#cadence-与-jira-归父)。列出匹配的 PG、仅发布单中出现的 PG、仅工时中出现的 PG，并注明工时周期、成员和快照时间。差集反映登记工时与发布清单的覆盖差异，无法单独判定发布错误。发布范围以原单的 Release Notes 为准，工时对照全程只读。

## Initialize 并核验目标单

用户明确要求后，从[状态流转接口](references/interfaces.md#initialize-与-issc-核验)返回的可用 transitions 中选择 `Initialize` → `Initialed`。先核对正式表单、实施窗口、目标类型 `ISSC` 及流转接口字段，回读原单 Summary 与正式表单答案并修正自动拼入的版本占位。审批人按本期用户确认的账号填写，不从历史单推定；如临时日和目标日对应的变更类型规则有冲突，展示表单规则并让用户指定本次类型，保留该选择。确认两处标题干净一致后提交一次，随后核对原单状态、Jira 自动关联的 ISSC、目标单状态及两张工单的标题。REL-10205 已实测通过 MCP 流转后自动生成草稿 ISSC；首次回查可能尚无链接，稍后重查并核对两侧。若原单已为 Initialed，直接做只读核验；有明确记录的临时实施日且本次授权包含恢复日期时，仅在原单续办改期。状态已变而目标单未出现时，查询原单的链接、目标创建标记与记录，报告 Jira 自动创建结果，不重复流转或手工建目标单。

使用临时实施日建单时，回读确认 `Initialed` 后，按[临时实施日与恢复目标日期](references/interfaces.md#临时实施日与恢复目标日期)在同一 REL 恢复目标发布日期，核对表单、主单、实施计划和关联 ISSC 的日期。仅要求创建时，在 Open 交付并注明待 Initialize 后恢复的日期。

## 发布证据回填

用户要求为已有 REL 补齐发布证据时，按本次选定的 Jira 授权渠道先读回原单，确认应用、实施日及最终需求范围。接手已结束的 Manager 生产流水线时，用 `ade-pipeline-deploy` 给出的原流水线链接或 UUID、实际构建 tag 和提交核对本期证据。指定原流水线时，证据只取本次对应的构建。按本期已合入 master 的提交核对合并 PR、发布 tag 与 ADE 生产构建，确认它们对应同一版本。将合并 PR 作为 Smart Link 写入 Code Review Record，更新 App Version 和 Package Signature（SHA-256），核对 ADE Links 指向该应用的生产发布页。尚未产生的证据保留待补。补齐发布数据默认包含标题：本期实际生产包对应的 tag 已核验后，将 tag 加入 Summary 并同步正式表单，格式为 `[rate-parity-manager] <已核实 tag> 【rate-parity】Routine Release`；用户明确排除标题时遵从。未核实 tag 和 `todo` 不进入标题。回填只更新指定工单，合并代码、打 tag、触发构建以及工单状态流转由相应发布流程负责。

用户指定按最新记录回填时，使用[保存原表单的答案](references/interfaces.md#保存原表单的答案)更新已挂载的 Create Routine Release Form 并回读 Jira。若最新生产包早于本次需求，标明构建日期及发布前仍待确认的范围，回填时以 REL 表单和主单一致为准。关联 ISSC 可在 REL 下一次状态流转时同步；该次流转完成后再核对同步结果。

部署结果按[实际部署后的记录](references/interfaces.md#实际部署后的记录)处理。确认本期同一版本在指定生产环境实际 Apply 成功且就绪后，按已授权范围在原 REL 记录结果。只读核对时列出拟更新项和待确认项。
