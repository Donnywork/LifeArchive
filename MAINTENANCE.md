# LifeArchive 维护说明

日常操作见 [README](README.md)。普通 Git 仓库管理应用代码。初次启动时，程序会在本机创建独立的 `vault/`，不需要在 GitHub 建立个人仓库。

## 安装和更新

准备 Python 3.9+ 和 GNU Make。运行 `make start` 安装依赖并打开档案，或用 `make setup` 只准备环境。安装步骤见[快速开始](demo/content/guide/index.zh.md)。Windows 优先使用 `py -3`，没有启动器时使用 `python`。其他系统使用 `python3`，可用 `PYTHON` 指定解释器。Ubuntu 和 Debian 上若提示缺少 venv 或 pip，运行 `sudo apt install python3-venv` 后重试原命令。

安装脚本会复用已有的 Hugo 0.171.0 或以上版本，否则按平台下载并校验 Hugo。支持 macOS 通用版、Windows 和 Linux 的 x86-64 与 ARM64。其他平台需自行准备兼容的 Hugo。

主题 OINK v1.9.1 从 Go 模块代理下载并核对 SHA-256，运行资源和许可存放在 `_vendor/`。日常启动和写作无需安装 Go 或 Python 第三方库。版本与校验值在 `scripts/setup_env.py`。升级主题时同步更新依赖记录，先移走旧的 `_vendor/` 再运行 setup。用 Git 更新应用前先导出数据，有本地修改时先检查差异。不要把旧目录整个替换或清空。

## Markdown 检查

第一次运行下列命令会联网，根据 `requirements-dev.txt` 把 rumdl 和 PyYAML 安装到 `.local/markdown/` 的独立 Python 环境。完整测试还会安装加密库。后续检查可离线运行。

| 命令 | 作用 |
| --- | --- |
| `make lint` | 只读检查公开 Markdown 和本机 `vault/content/`，报告文件和问题 |
| `make fmt` | 只整理公开 Markdown 的空行和文件末尾换行 |
| `make fmt FILE=vault/content/life/river-walk` | 只整理指定记录，也可以指定一个文件 |
| `make check` | 先检查 Markdown，再准备 Hugo 和主题，运行全部测试，包括隔离的静态构建 |

笔记示例见[快速开始](demo/content/guide/index.zh.md)。标签写在 `params.tags` 列表里。[Hugo](https://gohugo.io/content-management/taxonomies/#term-names) 根据标签生成页面。演示用同一组标识，在 `demo/content/tags/<标识>/_index.zh.md` 和 `_index.en.md` 里定义显示名。新增演示标签页时把标识加入 `scripts/public.py` 的 `SAMPLE_TAGS`。私人标签无需登记。

检查会核对 YAML、双语文件和日期、标题层级、表格、相对链接与图片。指定单篇文件时也会读取译文核对日期，只有明确选中的文件会被格式化。`FILE` 必须在 Make 命令行中指定，终端里预先导出的同名变量无效。排版规则在 `.rumdl.toml`。工具不扫描博客副本、快照、收件箱或原始附件。CI 只处理公开清单。

## 配置和同步

修改名称、语言、博客来源和端口见[配置指南](demo/content/configuration/index.zh.md)（[English](demo/content/configuration/index.en.md)）。默认设置只保存在 [config.example.json](config.example.json)，不会覆盖已存在的个人配置。

![本机档案和可选博客的数据流](docs/overview.png)

- `scripts/blog.py` 限定可以挂载的文章、作者、样式、图标和短代码。新增资源时先审查上游模板和脚本。挂载配置每次都用本机绝对路径重新生成。
- 首次同步在 `.local/` 的临时目录克隆，核对来源、跟踪分支、GitHub 默认分支、提交和所需语言后才启用 `.local/blog/`。失败时原有快照仍可使用。后续同步会检查未提交改动，只允许快进更新，不会推送或重置。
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

备份使用同一次读取的配置选择博客并保存设置。两个导出任务同名时，后完成的任务会报错，原文件保留。

只导入自己信任的备份。导入先在 `.local/` 下校验路径和文件摘要，再检查原档案是否仍为空。若已初始化空档案，会将原目录保留在 `.local/before-import-*/`。已有私人资料时停止导入。

全量迁移包包含主题，不带 Python、Hugo 二进制、Git 历史、旧路径或静态构建结果。在没有 Hugo 的新电脑上需要联网安装一次。原始材料不会生成网页，但会进入私人备份。浏览器历史、本地搜索索引和缓存可能包含私人内容。不要打开公共端口或用预览隧道分享。

### 加密备份

`make export-encrypted` 在 `dist/` 生成 `.zip.enc` 文件。首次加密或解密会按 `requirements-encryption.txt` 安装到 `.local/encryption/`。密码仅在终端隐藏输入，请另行保管。普通 `make export` 和 `make pack` 都生成未加密的 ZIP。

加密格式第 1 版使用 [Argon2id](https://www.rfc-editor.org/rfc/rfc9106.html#section-4) 从密码派生密钥，使用 [AES-256-GCM](https://cryptography.io/en/latest/hazmat/primitives/symmetric-encryption/#cryptography.hazmat.primitives.ciphers.modes.GCM) 保护整个 ZIP，包括文件名和清单。每次生成随机盐和随机数。导出直接写密文，恢复时先在本机临时文件中完成认证，再按普通备份流程检查清单和文件摘要。导入后的资料仍以普通文件保存在 `vault/`。

## GitHub Pages 演示

运行 `make demo` 后打开终端显示的地址。可用 `make demo PORT=1320` 指定端口。修改公开清单内的 Markdown 后，等一两秒再刷新浏览器。新增页面、修改模板或清单后，需要重启演示。

运行 `make pages` 生成静态文件，可用 `BASE_URL=https://example.org/LifeArchive/ make pages` 测试项目子路径。此构建只在临时目录复制界面、公共栏目页、主题与样例，不读取私人配置、笔记和博客快照。可在本机检查 `.local/pages/` 的网页与搜索索引。

新增演示页面时，在 `demo/content/` 下提供两种语言的文件，并将页面目录加入 `scripts/public.py` 的 `SAMPLES`。演示站和分享包共用这份清单。新增应用文件时也要更新该脚本的打包清单。

推送到 `main` 或提交拉取请求时，[CI](.github/workflows/ci.yml) 按改动选择测试。只改根目录 Markdown 或排版规则时只跑写作检查。修改演示文章时，写作检查和 Linux 站点测试并行。启动脚本会加测对应平台，共享程序或测试变更会并行验证 Linux、macOS 和 Windows。

PR 合并到 `main` 后，CI 会核对 GitHub 记录的合并提交。普通合并、Squash 和 Rebase 都支持。按改动选出的检查全部通过后，CI 自动调用 [GitHub Pages](.github/workflows/pages.yml)，从同一提交构建演示站，只上传 `.local/pages/`。在该次 CI 的 `pages` 任务中查看发布结果。

直接推送、关闭未合并的 PR、检查失败或取消都不会自动发布。需要手动发布时，在 GitHub Actions 中选择 **GitHub Pages → Run workflow → main**。手动发布不会重复运行测试。

单个测试任务限时 5 分钟。[限时工作流](.github/workflows/deadline.yml) 从首次请求开始计时，包含排队时间。到 9 分钟仍未完成就请求取消，预留 1 分钟给 GitHub 处理。若限时任务本身也排队或手动重跑旧任务，实际时长可能超过 10 分钟。

提交前运行 `make check`，在 Git 仓库里会额外核对已跟踪的文件和未被忽略的新文件是否与公开清单一致。切勿上传整个 `.local/`、`dist/`、`vault/` 或私人预览结果。

## 验收

统一运行 `make check`。集成测试在临时应用副本中执行 Make 命令，核对参数校验、双语建档、备份恢复和演示隔离。另有测试验证加密、导入保护及附件完整性。有 Git 时还会检查中文博客路径与离线快照。

## 常用命令

| 目的 | 命令 |
| --- | --- |
| 打开档案 | `make start`，临时换端口用 `make start PORT=1320` |
| 只启动本机服务 | `make dev` |
| 新建双语记录 | `make new ENTRY=life/river-walk` |
| 仅看笔记或离线阅读博客 | `make notes` 或 `make offline` |
| 备份资料、导入空档案 | `make export`、`make import FILE=backup.zip` |
| 加密备份、恢复加密备份 | `make export-encrypted`、`make import FILE=backup.zip.enc` |
| 整机迁移或制作公开应用包 | `make pack` 生成私人迁移包，`make app` 生成可分享的应用包 |
