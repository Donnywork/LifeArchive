---
title: 使用指南
type: docs
description: 在自己的电脑上创建第一条双语记录，把档案带到另一台电脑。
---

这里是 LifeArchive 的公开演示。小满和她的故事都是虚构的。试着按 `/` 搜索“地图”，打开一篇文章，再切换到英文。你的私人笔记只需保存在自己的电脑上。

[修改名称、语言、端口或接入自己的博客](../configuration/index.zh.md)

<!-- download -->

## 第一次打开

下载应用 ZIP，解压到自己的文件夹。确保已安装 Python 3.9 或更新版本。首次启动会下载 Hugo 和主题。

- **macOS** 打开 `start.command`，或在终端运行 `sh start.command`。
- **Windows** 双击 `start.cmd`。
- **Linux** 在解压目录运行 `sh start.command`。

浏览器打开后，自己的档案起初是空的。关闭终端服务可按 `Ctrl+C`。启动和使用本地档案不需要 GitHub 账号。

## 写一条记录

在解压目录打开另一个终端。以下命令在 Windows 上可将 `python3` 换成 `py -3`。

```bash
python3 life.py new projects/reading-map
```

打开 `vault/content/projects/reading-map/`，用文本编辑器修改 `index.zh.md` 和 `index.en.md`。把标题改成自己的项目名，写下你做过的事。保存后回到首页查看。

其他分类用同一条命令，把 `projects` 换成 `work`、`learning`、`life` 或 `reflections`。原始笔记放在 `vault/inbox/`，原始报告放在 `vault/evidence/`，它们不会出现在网页上。

## 备份或换电脑

运行 `python3 life.py export` 备份个人数据，或用 `python3 life.py pack` 打包应用和数据。到新电脑后解压完整包，再用上面的启动方式打开。私人 ZIP 包含原始附件，未加密，切勿公开上传。
