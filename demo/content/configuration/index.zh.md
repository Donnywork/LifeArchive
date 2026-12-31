---
title: 配置指南
description: 修改显示名称、语言和端口，选择从哪个 GitHub 仓库读取博客。
type: docs
---

**只改应用目录里的 `vault/config.json`。** 第一次启动后，这个文件会自动生成。找不到时，在应用目录运行 `python3 life.py setup`。Windows 可把下文的 `python3` 换成 `py -3`。

`config.example.json` 是新用户的默认值。`.local/` 是程序管理的缓存。两处都不用手动填写博客地址。

## 先用默认设置

以下是一份完整的配置。没有博客时可以直接使用。修改后保存为 UTF-8，按 `Ctrl+C` 停止旧预览，再运行 `python3 life.py dev`。

```json
{
  "name": "",
  "languages": ["zh", "en"],
  "blog": {
    "enabled": false,
    "repository": ""
  },
  "server": {
    "port": 1313
  }
}
```

| 想改什么 | 填在哪里 | 示例 |
| --- | --- | --- |
| 站点名称 | `name` | 填 `"小满的档案"`，留空显示 LifeArchive |
| 默认语言 | `languages` | `["zh", "en"]` 中文优先，`["en", "zh"]` 英文优先 |
| 只显示一种语言 | `languages` | `["zh"]` 或 `["en"]`，另一版原稿仍然保留 |
| 本机端口 | `server.port` | 填 `1314` 后打开 `http://127.0.0.1:1314/` |

只临时换端口可以用 `python3 life.py dev --port 1314` 或 `make dev PORT=1314`。命令行设置只影响这次运行。如果演示站正在使用 1314，请选另一个空闲端口。

## 从 GitHub 读取博客

1. 安装 Git。在 GitHub 打开你信任的 Hugo 博客**源码仓库**，点击 **Code → HTTPS**，复制以 `.git` 结尾的地址。不要用博客首页地址，也不要在地址里写令牌。
2. 检查每种启用语言都有对应栏目文件，例如 `content/blog/_index.zh.md`、`content/blog/_index.en.md`。文章可放在 `content/blog/my-post/index.zh.md` 和 `index.en.md`。其他框架的目录或自定义短代码可能需要适配。
3. 在上面的配置中，把 `blog.enabled` 改成 `true`，把 `blog.repository` 改成刚复制的地址。下面仅展示 `blog` 这一项的值，请换掉 OWNER 和 REPO。

```json
{
  "enabled": true,
  "repository": "https://github.com/OWNER/REPO.git"
}
```

4. 运行 `python3 life.py dev`。首次会下载博客，之后每次启动都会检查更新。终端显示分支和提交号，首页会出现博客文章。只想更新文件时运行 `python3 life.py sync`。

博客保存在 `.local/blog/`。同步只从 GitHub 下载，不会把私人笔记写进博客仓库。把 `enabled` 改回 `false` 并重启，即可隐藏博客。已有副本仍保留在电脑上，之后的备份不再包含博客。

**换电脑后**，用启动脚本打开迁移包时，会先读取 `vault/blog/` 里的快照。要恢复自动更新，安装 Git 后运行一次 `python3 life.py sync`。下次用启动脚本就会检查更新。

## 遇到问题怎么办？

- **换博客地址**。先停止预览。用 `git -C .local/blog status -sb` 检查旧副本，保存本地改动并将旧目录移到应用外。然后修改地址，重新运行 `dev`。程序遇到来源不一致会停止。
- **GitHub 连不上或博客地址填错**。用 `python3 life.py notes` 只读笔记。已有本机博客副本或迁移快照时，用 `python3 life.py offline` 一起阅读。读取 Git 副本需要 Git，读取同一仓库的迁移快照无需 Git。
- **配置无法读取**。检查双引号、逗号和括号。端口是 1 到 65535 的整数，开关写成小写 `true` 或 `false`，两者都不要加引号。
