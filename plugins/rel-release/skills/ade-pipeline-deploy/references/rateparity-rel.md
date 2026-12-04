# RateParity Manager 发布后补填

适用于 `derbysoft/rate-parity` 的 `rate-parity-manager` 生产发布。`deploy-prod-manager` 继续执行原有的 ADE Build 和 Update。流水线结束后，在已授权的会话内处理 Jira。

1. 用户给出既有 REL 单号和原流水线链接或编号时，读取该实例的 UUID、selector、步骤与必要日志。以实际构建日志的 tag 和源码 SHA 为准，核对 Manager PRODUCT 构建和合入 master 的 PR。只有 Jira 原单、应用、实施日和本期范围都对应，同一构建的证据才可用于补填。用户还未指定原流水线时，按已知 tag 和 SHA 查找并唯一确认。
2. 将 REL 单号、原流水线链接或 UUID、tag、源码 SHA、PR、包签名和 ADE PRODUCT 发布页交给 `routine-release-jira`。原流水线已结束且对应构建成功时，即可核对构建字段。若 Update 失败或 Apply 尚未完成，交接时同时注明当前状态。
3. 核实实际生产部署时，查 ADE Apply 结果及目标应用运行版本、就绪状态和完成时间。只有同一版本实际部署成功时，才把部署结果和证据链接交给 `routine-release-jira` 记录。
4. 用户要求只读或演练时，列出字段差异和部署证据缺项。有明确补填授权时使用已授权的 Jira Forms 和 Jira 接口，按原单回读确认。Forms API 在当前会话不可用时，可使用同一已授权的 Jira 原单页面保存并回读。缺少访问权限或生产只读证据时，报告具体未完成项。
