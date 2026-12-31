# LifeArchive

[在线演示](https://donnywork.github.io/LifeArchive/) · [English](README.en.md)

LifeArchive 是一本保存在本机的中英文个人档案。用 Markdown 写下项目、工作、学习、生活和选择，在浏览器里按年份回看、按栏目筛选、按标签串起不同记录，也能搜索全文。无需注册账号。

## [快速开始 · 写下第一篇记录 →](demo/content/guide/index.zh.md)

装好 Python 3.9+ 和 GNU Make，在项目目录运行 `make start`。首次启动会自动下载 Hugo 和 OINK 主题，个人资料保存在 `vault/`。

想先读读别人的档案？打开[小满的故事](https://donnywork.github.io/LifeArchive/)，从借阅台前的一条河读起。演示中的人物、书名和经历均为虚构。

## 文件放在哪里？

```text
LifeArchive/
├── vault/                         你的私人资料，Git 忽略
│   ├── content/
│   │   ├── life/river-walk/        一篇记录，一个目录
│   │   │   ├── index.zh.md         中文正文
│   │   │   ├── index.en.md         英文正文
│   │   │   └── bridge.jpg          可选配图
│   │   ├── projects/
│   │   ├── work/
│   │   ├── learning/
│   │   └── reflections/
│   ├── inbox/                     待整理的笔记，网页不显示
│   ├── evidence/                  原始附件，网页不显示
│   └── config.json                名称、语言、端口和可选的博客地址
├── demo/content/                  虚构样例和指南
├── archetypes/                    写作模板
├── .local/                        本机工具和博客缓存
└── dist/                          导出的 ZIP
```

**加密备份用 `make export-encrypted`。** 普通 `make export` 和 `make pack` 包含未加密的私人资料。只分享 `make app` 生成的应用包。

## 进阶参考

- [个人设置](demo/content/configuration/index.zh.md)涵盖语言、端口、GitHub 博客来源与离线阅读。参见[数据流示意图](docs/overview.png)。
- [维护说明](MAINTENANCE.md)涵盖安装、升级、打包、测试与演示发布。[AGENTS.md](AGENTS.md) 记录写作和代码约定。
