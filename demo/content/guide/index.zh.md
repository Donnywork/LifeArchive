---
title: 快速开始
type: docs
description: 下载 LifeArchive，在本机写下第一篇记录，然后在时间线上找到它。
---

完成下面四步，你就能在自己的电脑上看到第一篇中英文记录。用默认设置就能开始，不用注册账号或配置博客。

## 1. 下载并启动

[下载 LifeArchive（ZIP）](https://github.com/Donnywork/LifeArchive/archive/refs/heads/main.zip)，解压后打开包含 `Makefile` 的文件夹。在这里打开终端，联网运行下面的命令。

```sh
make start
```

首次启动会自动下载并校验 Hugo 和 OINK 主题。看到 `Ready.` 后，浏览器会打开你的本机档案。第一次看到空白时间线是正常的。**保持终端打开**，如果浏览器没打开，点击终端显示的地址。

**电脑需要 Python 3.9+ 和 GNU Make。** 如果提示找不到命令，可从 [Python 官网](https://www.python.org/downloads/) 安装 Python。缺少 Make 时，按系统执行下表的命令，再重新打开终端。

| 系统 | 安装 Make |
| --- | --- |
| macOS | `xcode-select --install` |
| Windows（PowerShell） | `winget install -e --id ezwinports.make` |
| Ubuntu / Debian | `sudo apt install make python3-venv` |

也可以在 macOS 双击 `start.command`，在 Windows 双击 `start.cmd`。只想准备环境或重试下载时运行 `make setup`，它不会启动预览。

## 2. 创建一篇记录

在同一个文件夹另开一个终端，记一次散步。

```sh
make new ENTRY=life/river-walk
```

打开新建的 `vault/content/life/river-walk/`。一件事占一个文件夹，里面有两份 Markdown。照片也可以放在这里，两个版本都能引用。

## 3. 写下那天的一个细节

用文本编辑器打开 `index.zh.md`，把文件内容替换成下面的例子，保留两行 `---`。

```markdown
---
title: 雨后的石桥
date: 2025-04-26
description: 我沿着河走到旧码头，发现了一把蓝伞。
params:
  tags: ["walks", "old-pier"]
---

雨刚停，桥上的石板还亮着。修伞师傅把一把蓝伞撑在最矮的石墩上。
```

再把同目录的 `index.en.md` 换成英文版。

```markdown
---
title: The bridge after the rain
date: 2025-04-26
description: I followed the river to the old pier and found a blue umbrella.
params:
  tags: ["walks", "old-pier"]
---

The paving stones were still shining. The repairman had opened a blue umbrella on the lowest stone seat.
```

标题必填。`date` 决定时间线上的位置，记不清日期可以删掉这一行，文章会归到“日期待补”。`description` 是首页显示的摘要，也可以省略。

标签列表 `params.tags` 可选。像示例一样，在 `params:` 下缩进两个空格写 `tags`。只有一个标签也用列表，如 `tags: ["walks"]`。暂时不加就保留 `tags: []`。标签可以自己取名，两种语言用相同的名字，Hugo 就能把对应的标签页关联起来。正文需要小标题时，从 `##` 开始。

## 4. 在时间线上找到它

保存两个文件，回到第 1 步打开的本机首页。在 **2025 → 4月26日** 找到《雨后的石桥》，点“生活”试试筛选。打开文章，切换到 English，确认能看到 *The bridge after the rain*。

下次写另一篇散步记录，也加上 `walks`。打开首页的“全部标签”，点这个标签就能读到两篇。

想显示“散步”和“Walks”，把 `demo/content/tags/walks/` 复制到 `vault/content/tags/walks/`，只改两份文件里的 `title`。如果以前用过 `散步`，先把相关记录里的标识统一成 `walks`。显示名可以含特殊符号，例如用 `c-sharp` 作标识、`C#` 作标题。详见 [Hugo 的标签命名说明](https://gohugo.io/content-management/taxonomies/#term-names)。

现在可以把例子换成自己的经历了。写完后在启动窗口按 `Ctrl+C` 停止预览。下次直接按第 1 步启动，编辑原文件即可。

> **标签或排版没显示对？** 可选用 `make lint FILE=vault/content/life/river-walk` 检查这篇记录。把 `lint` 换成 `fmt` 可以整理空行。第一次使用这两个命令时需要联网安装检查工具，笔记只在本机处理。

## 下次想记点别的？

把第 2 步里的 `life/river-walk` 换成下面任意一种。斜杠后面是你给这篇记录取的英文短名，用小写字母、数字和连字符。

| 记录 | 路径示例 | 可以从这个问题写起 |
| --- | --- | --- |
| 项目 | `projects/reading-map` | 第一个试用的人在哪里卡住了？ |
| 工作 | `work/library-desk` | 这次交班，我给下一位同事留了什么？ |
| 学习 | `learning/place-names` | 我拿什么例子检验了自己的猜想？ |
| 生活 | `life/river-walk` | 今天路过的地方有什么不一样？ |
| 选择与复盘 | `reflections/scope` | 当时我放弃了哪个选项，为什么？ |

## 保存和迁移

个人资料都在 `vault/`。暂时没整理的笔记放 `inbox/`，原始附件放 `evidence/`。这两个目录不会生成网页。

| 我想做什么 | 在应用目录运行 |
| --- | --- |
| 备份资料 | `make export` |
| 用密码加密备份 | `make export-encrypted` |
| 恢复普通备份 | `make import FILE=backup.zip` |
| 恢复加密备份 | `make import FILE=backup.zip.enc` |
| 把应用和资料一起搬到新电脑 | `make pack` |

备份在 `dist/` 下。恢复时把 `FILE=` 后面的示例换成实际路径，目标档案必须为空。在 macOS、Linux 或 PowerShell 中，路径含空格或 `$` 时用单引号，例如 `make import 'FILE=dist/notes $1.zip'`。迁移包可直接解压，再运行 `make start`。

**只有 `make export-encrypted` 会加密。** 按提示输入两次密码，输入时屏幕不显示字符。恢复时会自动识别 AES-256 加密备份并询问密码。第一次使用加密或解密功能需联网安装依赖。请把密码另存到安全的位置，遗忘后无法找回。

普通备份和迁移包都包含未加密的私人资料和原始附件。需要加密迁移时，在新电脑下载应用，再导入 `.zip.enc` 文件。分享应用请用 `make app`。

名称、语言、端口和 GitHub 博客见[配置指南](../configuration/index.zh.md)。临时换端口用 `make start PORT=1320`。
