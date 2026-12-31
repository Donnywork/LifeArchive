# LifeArchive 工作约定

## 私人记录

- 默认用中文交流。先读 `vault/AGENTS.md`（如有）和相关笔记。随手记直接归档，复盘每轮只问一个关键问题，答后更新原文。
- 一事一处。新建用 `python3 life.py new <栏目>/<英文短名>`，栏目为 `projects`、`work`、`learning`、`life`、`reflections`。已有记录就地修订，跨主题用站内链接。
- 同步维护 `vault/content/<栏目>/<短名>/index.zh.md` 和 `index.en.md`。只必填标题，保留个人口吻，两版事实、数字、日期、编号、来源与待补问题一致。日期不明就省略。
- 区分亲历、转述、计划与事后判断。项目和工作按独立问题分节，写明情境、任务、个人行动、结果与证据，区分团队、系统和 AI 贡献。数字保留条件和对照，不推断动机、意愿或提升幅度。
- 学习记录保留验证过程，复盘保留当时的选择和理由，后续另加带日期的回看。待整理材料放 `vault/inbox/`，原始附件放 `vault/evidence/`，不强制翻译，确认转存前不删原件。

## 隐私与应用

- 只处理必要文件。私人资料、索引、日志、密钥和备份不得提交、外传或用于演示。只在明确要求时起草对外稿，先本地核对事实和隐私。未经授权不推送或部署。
- 根目录 `content/` 只放公共栏目页，`demo/content/` 只用虚构示例与用户指南。调试用临时数据。预览只监听 `127.0.0.1`，保留本地搜索、同端口实时刷新和独立输出目录。
- 个人设置只改 `vault/config.json`。启用博客后，`make dev` 和 `make sync` 会更新本机副本，勿直接编辑副本。只挂载审核过的必要资源，用 `{{< article "map-notes" >}}` 引用本机文章，缺失时不外连。
- 代码、注释、命令行输出和提交信息用英文，面向读者的页面与指南保留中英文。优先简化现有实现，注释说明关键原因。参阅[配置指南](demo/content/configuration/index.zh.md)和[维护说明](MAINTENANCE.md)。

## 验证与提交

- 运行 `make test`，按改动验证私人预览、博客和演示隔离。说明实际验证、未测范围和待补内容。
- 每个提交只表达一个目的。检查 `git diff --cached` 和 `git diff --cached --check`，确认无私人文件或生成物。
- 标题用 `type(scope): short imperative summary`，空一行后用 `- ` 列出关键行为、原因或验证。示例用 `docs(config): explain how to switch blog sources`。
