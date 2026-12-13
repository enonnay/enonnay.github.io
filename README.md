# Enonnay · 个人主页与博客

纸白底色搭配松绿色。首页插画改编自 Renee French 的 [Go Gopher](https://go.dev/blog/gopher)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)），重新绘制了配色、耳机和笔记本电脑。插画保存在 `templates/gopher.svg`，构建时直接嵌入中英文首页，署名见首页页脚。网站输出纯静态 HTML 和 CSS，不依赖在线字体、脚本、数据库、浏览器存储或运行时翻译。

## 一分钟预览

双击 **dist/index.html** 查看正式主页，或打开 **dist/about.html** 查看完整履历。**preview/index.html** 是独立演示站，顶部带演示条，简介、经历和文章均为示例。两个目录都要保留各自的子文件和 style.css，单独复制首页不能打开整站。

从源码重建（Python 3.11+，建议 3.14；在本站目录运行）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py --demo
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe build.py
```

如 Python 已有 requirements.txt 中对应版本，直接 `python build.py --demo` 和 `python build.py` 即可。macOS / Linux 对应解释器为 `.venv/bin/python`。所有生成文件都会在下一次构建时替换，请只编辑源文件。想通过 HTTP 浏览演示版，可以运行 `python -m http.server 8765 --bind 127.0.0.1 --directory preview`，访问 http://127.0.0.1:8765/ ，按 Ctrl+C 退出。

## 更新中英文主页

- 在 `content/site.toml` 顶部填写站名和 GitHub 主页地址。首页简介下方直接链接到 GitHub。关于页还可以显示公开邮箱 `email`、X 用户名 `x`（不带 @）和微信号 `wechat`。对应字段留空时隐藏该项。微信号可直接选中复制。
- 联系图标采用 [Bootstrap Icons](https://icons.getbootstrap.com/) 1.13.1，SVG 路径保存在 `templates/icons.html`，MIT 许可随 `style.css` 一起发布。
- 分别维护 `[zh]` 和 `[en]`。首页使用 `intro`，关于页使用 `bio`。两页共用开源贡献栏目名 `home_heading`。学校、竞赛和个人兴趣写在 `[zh.interests]` 和 `[en.interests]` 下，每行一个主题和一段文字，只在关于页展示。
- 开源贡献按显示顺序放入 `[[zh.experience]]` 和 `[[en.experience]]`，首页取前两项。项目经历放入 `[[zh.projects]]` 和 `[[en.projects]]`，首页单独列出。没有项目时自动隐藏这个栏目。
- 每项填写 `period`、`title`、`detail`，可附 `highlight`、`more` 和 `links`。首页和关于页都显示 `detail` 和 `highlight`。首页标题指向第一个链接，关于页另显示 `more` 和全部链接。每个链接都要有 `label` 和公开的 HTTPS 地址 `url`。
- 项目标题旁的图标由可选的 `icon` 字段指定，中英文分别设置。`cubesandbox` 和 `dify` 使用 [CubeSandbox 项目标志](https://github.com/TencentCloud/CubeSandbox/blob/master/docs/assets/cube-sandbox-logo.svg) 和 [Dify 网站图标](https://dify.ai/favicon.svg) 的原始 SVG 轮廓，配色跟随本站主题。`howagentic-go` 使用本站绘制的叶芽终端图标。
- `pick` 填已公开文章的文件名，不含 .md。没有文章时，首页只保留文章入口。有文章但未设置 `pick` 时只显示最新更新。精选和最新可以指向同一篇文章。最新按日期降序，同日按文件名升序。
- 首页、博客目录和关于页都有中英文界面。正文只生成一次，保留作者原文。短记和长文共用一条时间线，各自的分类页都可直接收藏。

## 写文章

在 `content/posts/` 放 Markdown 文件，例如 `my-first-note.md`。文件名只用小写英文字母、数字和单个连字符，正文前使用 TOML 头：

```markdown
+++
title = "文章标题"
date = 2026-12-13
kind = "note"
lang = "zh"
summary = "在列表里显示的一句话介绍。"
draft = true
+++

从这里开始正文。一级标题由模板生成。

## 小节标题

支持列表、链接、表格和围栏代码块。
```

- `kind`：`essay` 是长文，`note` 是短记。语言为 `zh` 或 `en`。日期不加引号。无定时发布功能，未来日期也会在 draft 为 false 时展示。
- `draft = true` 的文章不会出现在静态站；**公开仓库仍能看到已提交的源文件**。私密草稿只放根目录下已被忽略的 `drafts/`，定稿后再移入 `content/posts/`。仅编译可信作者撰写的 Markdown，不要粘入陌生 HTML。
- 发布前设 `draft = false` 并检查本地构建；`examples/` 永远只供演示和测试。不要把真实邮箱或私有资料填进演示内容。
- 文章内链需相对于生成页，例如同级文章 `[另一篇](other-post.html)`。静态输出的网址不依赖域名，适合根站点和子路径。

## GitHub Pages

站点地址为 [enonnay.github.io](https://enonnay.github.io/)。[源码仓库](https://github.com/enonnay/enonnay.github.io) 的默认分支为 `main`。每次推送到 `main`，[Enonnay Pages](https://github.com/enonnay/enonnay.github.io/actions/workflows/pages.yml) 都会运行测试并构建正式站，只将 `dist/` 的内容发布到 GitHub Pages。无需手动上传 HTML。

仓库的 Pages 发布源使用 **GitHub Actions**，仓库变量 `ENABLE_PAGES` 设为 `true`。移除该变量可暂停后续发布，现有站点仍会保留。重新启用后，在 `main` 分支手动运行工作流或再推送一次即可。
