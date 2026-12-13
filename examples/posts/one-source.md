+++
title = "一份 Markdown，三个阅读入口"
date = 2026-10-09
kind = "essay"
lang = "zh"
summary = "把内容和呈现拆开，让更新一篇文章只需要改一个文件。"
draft = false
+++
## 从一个小问题开始

写完文章以后，我最不想做的事就是再打开三份模板，逐一把标题粘进去。漏改一个链接，读者就会从不同入口看见两个版本的首页。

更简单的办法是只保留一份稿件。标题、日期和类型是文章的属性；它出现在哪里，则由网站决定。

## 先排好，再挑选

```python
published = [entry for entry in posts if not entry.draft]
latest = max(published, key=lambda entry: entry.date, default=None)
```

这段代码只回答“哪篇最新”。至于哪篇值得先读，不妨留给作者自己决定。

> 更新频率和阅读价值，不必共用同一把尺子。

当站点足够简单时，连筛选都不一定需要脚本：为每类内容生成一个地址即可。这样的文件可以直接放到 [GitHub Pages](https://pages.github.com/)。
