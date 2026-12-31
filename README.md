# LifeArchive

[在线演示](https://donnywork.github.io/LifeArchive/) · [English](README.en.md) · [配置指南](demo/content/configuration/index.zh.md) · [使用指南](demo/content/guide/index.zh.md) · [安装与维护](MAINTENANCE.md)

LifeArchive 是一款在本机运行的中英文个人档案应用。用 Markdown 记录项目、工作、学习、生活和重要选择，在浏览器里按时间浏览、切换语言、搜索全文。也可以接入自己的公开博客。

**应用和私人资料分开存放。** 下载应用即可开始使用，不需要创建 GitHub 仓库。下图是虚构人物小满的演示档案。

![小满的示例档案，展示时间线、主题分类和使用指南](docs/demo-zh.png)

## 先看看效果

打开[中文演示](https://donnywork.github.io/LifeArchive/)或[英文演示](https://donnywork.github.io/LifeArchive/en/)，试试搜索“地图”。演示只读取虚构样例。

也可以解压应用后在根目录运行 `python3 life.py demo`（Windows 用 `py -3 life.py demo`），打开[本机演示](http://127.0.0.1:1314/)。

## 打开自己的档案

准备好 Python 3.9 或更高版本。首次启动需联网下载 Hugo 和主题，之后都保存在应用目录中。新档案默认没有博客，也没有演示内容。

| 系统 | 在解压后的目录里启动 |
| --- | --- |
| macOS | 双击 `start.command`，或在终端运行 `sh start.command` |
| Windows | 双击 `start.cmd` |
| Linux | 在终端运行 `sh start.command` |

浏览器会打开[我的档案](http://127.0.0.1:1313/)。保持终端运行，按 `Ctrl+C` 停止。习惯用 Make 的用户可以先运行 `make setup`，以后用 `make dev`。

要接入自己的博客，按[配置指南](demo/content/configuration/index.zh.md)修改 `vault/config.json`，填入 GitHub 博客源码仓库地址。`.local/` 由应用管理。可查看[数据流示意图](docs/overview.png)。

## 记录一件事

在根目录另开一个终端。下面五条命令任选一条，把最后一段换成自己的文件夹名。Windows 上把 `python3` 换成 `py -3`。

| 我想记录 | 创建一对中英文 Markdown |
| --- | --- |
| 项目 | `python3 life.py new projects/reading-map` |
| 工作 | `python3 life.py new work/library-desk` |
| 学习 | `python3 life.py new learning/place-names` |
| 生活 | `python3 life.py new life/ferry-walk` |
| 选择与复盘 | `python3 life.py new reflections/scope` |

每条记录有一个独立目录。修改 `index.zh.md` 和 `index.en.md` 里的标题与正文，保存后网页会自动刷新。两版可以共用同目录的图片。参考[中文示例](demo/content/projects/reading-map/index.zh.md)和[英文示例](demo/content/projects/reading-map/index.en.md)。

```text
LifeArchive/
├── vault/                         你的私人资料，Git 忽略
│   ├── content/
│   │   ├── projects/reading-map/
│   │   │   ├── index.zh.md         中文正文
│   │   │   ├── index.en.md         英文正文
│   │   │   └── overview.png        可选配图
│   │   ├── work/
│   │   ├── learning/
│   │   ├── life/
│   │   └── reflections/
│   ├── inbox/                     暂存笔记，网页不显示
│   ├── evidence/                  原始附件，网页不显示
│   └── config.json                显示名称、语言、博客和端口
├── demo/content/                  公开演示用的虚构样例
├── archetypes/                    五类写作模板
├── .local/                        本机工具和博客缓存
└── dist/                          导出的 ZIP
```

## 备份与换电脑

**换电脑只需运行 `make pack`**，把 `dist/` 下生成的 `LifeArchive-pack-*.zip` 拷到新电脑，解压后按上面的步骤启动。没有 Make 时可运行 `python3 life.py pack`。

| 目的 | 命令 | 包含什么 |
| --- | --- | --- |
| 整机迁移 | `make pack` | 应用、主题、私人资料和已启用的博客快照 |
| 只备份数据 | `make export` | 笔记、原始附件、配置和已启用的博客快照 |
| 恢复数据 | `make import FILE=backup.zip` | 导入空档案，已有资料时停止 |
| 给别人一份应用 | `make app` | 通用程序、使用指南和虚构样例 |

**只有 `LifeArchive-app-*.zip` 用于分享。** 另外两种 ZIP 含私人资料和原始附件，未加密。博客快照取自本机，打包前可运行 `make sync` 获取最新版本。

[接入自己的博客、修改端口与离线使用](demo/content/configuration/index.zh.md) · [写作约定](AGENTS.md)
