# LifeArchive 维护说明

日常操作见 [README](README.md)。普通 Git 仓库管理应用代码。初次启动时，程序会在本机创建独立的 `vault/`，不需要在 GitHub 建立个人仓库。

## 安装和更新

使用 Python 3.9 或以上。macOS、Linux 用 `python3 life.py setup`，Windows 用 `py -3 life.py setup`。安装了 GNU Make 时也可用 `make setup`。日常命令可换成 `python3 life.py <命令>`，创建条目或导入时将路径作为最后一个参数。

安装脚本会复用已有的 Hugo 0.171.0 或以上版本，否则按平台下载并校验 Hugo。支持 macOS 通用版、Windows 和 Linux 的 x86-64 与 ARM64。其他平台需自行准备兼容的 Hugo。

主题 OINK v1.9.1 从 Go 模块代理下载并核对 SHA-256，运行资源和许可存放在 `_vendor/`。无需安装 Go 或 Python 第三方库。版本与校验值在 `scripts/setup_env.py`。升级主题时同步更新依赖记录，先移走旧的 `_vendor/` 再运行 setup。用 Git 更新应用前先导出数据，有本地修改时先检查差异。不要把旧目录整个替换或清空。

## 配置和同步

修改名称、语言、博客来源和端口见[配置指南](demo/content/configuration/index.zh.md)（[English](demo/content/configuration/index.en.md)）。默认设置只保存在 [config.example.json](config.example.json)，不会覆盖已存在的个人配置。

![本机档案和可选博客的数据流](docs/overview.png)

- `scripts/blog.py` 限定可以挂载的文章、作者、样式、图标和短代码。新增资源时先审查上游模板和脚本。挂载配置每次都用本机绝对路径重新生成。
- 同步只操作 `.local/blog/`。首次克隆，之后检查来源、未提交改动和跟踪分支，只允许快进更新，并核对 GitHub 默认分支和提交。不会推送或重置。
- 离线时优先用 Git 校验本地副本。缺少 Git 或没有副本时，可读取来源匹配的 `vault/blog/` 快照。首次联网同步另建工作树。备份不含 Git 历史。
- 笔记中用 `{{< article "map-notes" >}}` 引用同语言博客。文章未载入时显示提示。

## 文件与备份

| 位置 | 用途 |
| --- | --- |
| `vault/` | 私人数据，含笔记、附件、配置，可选个人约定 `AGENTS.md` 和迁移的博客快照 |
| `content/` | 应用自带的中英文栏目标题和简介，不放个人笔记 |
| `archetypes/` | 新建双语记录使用的模板 |
| `demo/content/` | 虚构样例与中英文指南 |
| `layouts/`、`data/`、`i18n/` | 主题扩展、首页数据及界面翻译 |
| `scripts/`、`life.py`、`Makefile` | 配置、启动、同步和打包入口 |
| `.local/` | 工具、博客工作树、生成的配置与构建结果 |
| `dist/` | 应用包、私人迁移包与数据备份 |

备份从私人目录读取 `content/`、`inbox/`、`evidence/`、`config.json`、可选的 `AGENTS.md` 和启用的博客快照。原始附件请放在 `evidence/`。除系统元数据外，附件按原样保留。遇到符号链接、`.git`、环境文件（保留 `.env.example`）或不兼容 Windows 的文件名时，打包会停止并提示路径。已启用博客但没有副本时请先执行 `make sync`。

只导入自己信任的备份。导入先在 `.local/` 下校验路径和文件摘要，再检查原档案是否仍为空。若已初始化空档案，会将原目录保留在 `.local/before-import-*/`。已有私人资料时停止导入。

全量迁移包包含主题，不带 Python、Hugo 二进制、Git 历史、旧路径或静态构建结果。在没有 Hugo 的新电脑上需要联网安装一次。原始材料不会生成网页，但会进入私人备份。ZIP 未加密。浏览器历史、本地搜索索引和缓存可能包含私人内容。不要打开公共端口或用预览隧道分享。

## GitHub Pages 演示

运行 `make demo` 后打开 [本机演示](http://127.0.0.1:1314/)。运行 `make pages` 生成静态文件，可用 `BASE_URL=https://example.org/LifeArchive/ make pages` 测试项目子路径。此构建只在临时目录复制界面、公共栏目页、主题与样例，不读取私人配置、笔记和博客快照。可在本机检查 `.local/pages/` 的网页与搜索索引。

新增演示页面时，在 `demo/content/` 下提供两种语言的文件，并将页面目录加入 `scripts/public.py` 的 `SAMPLES`。演示站和分享包共用这份清单。新增应用文件时也要更新该脚本的打包清单。

推送到 `main` 或提交拉取请求时，[CI](.github/workflows/ci.yml) 按改动选择测试。仅修改根目录 Markdown 或 `docs/` 时跳过。站点和样例在 Linux 上验证。启动脚本会加测对应平台，共享程序或测试变更会并行验证 Linux、macOS 和 Windows。

确认相关检查通过后，在 GitHub Actions 中选择 [GitHub Pages](.github/workflows/pages.yml)，点击 **Run workflow** 并选择 `main`。发布只构建和上传 `.local/pages/`，不重复运行测试。普通推送不会部署。

单个测试任务限时 5 分钟。[限时工作流](.github/workflows/deadline.yml) 从首次请求开始计时，包含排队时间。到 9 分钟仍未完成就请求取消，预留 1 分钟给 GitHub 处理。若限时任务本身也排队或手动重跑旧任务，实际时长可能超过 10 分钟。

提交前运行 `make test`，在 Git 仓库里会额外检查暂存区和已跟踪的文件清单。切勿上传整个 `.local/`、`dist/`、`vault/` 或私人预览结果。

## 验收

运行 `make test` 或 `python3 -m unittest discover -s tests`。测试只使用临时样例，核对指南中的 JSON、端口覆盖、导入保护和附件完整性。有 Git 时还会检查中文博客路径与离线快照。先运行 `make setup` 准备主题，否则会跳过五类新建、演示隔离和双语搜索索引检查。
