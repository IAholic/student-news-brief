# 学生版新闻简报

这是 2026-12-25 中午从 GitHub Trending 选出的学习小项目。借鉴的是今日榜第 17 名（Python 今日榜第 8 名）[Thysrael/Horizon](https://github.com/Thysrael/Horizon) 的思路：把多个订阅源收到一起，按自己关心的方向筛掉不相关的条目，再整理成一份简报。

代码是新写的，没有复制 Horizon 的程序。只用 Python 标准库，读的是事先保存好的订阅文件，运行时不联网。普通电脑就能跑。

## 它做什么

输入两样东西：

1. 一个目录，里面放 RSS 或 Atom 订阅文件。
2. 一份兴趣词文件，每行一个词和它的权重。

程序会：

- 读出每条的标题、链接、时间和摘要，并去掉摘要里的 HTML 标签。
- 只保留指定时间范围内的条目。
- 按兴趣词打分：词出现在标题里，得“权重 × 3”；只出现在摘要里，得“权重”。英文词按整词匹配，所以 `sql` 不会误中 `sqlite`。
- 分数低于门槛的丢掉。标题去掉标点和大小写差异后相同的，只留分数更高的一条。
- 按分数从高到低写成 Markdown 简报。

兴趣词文件的写法：

```
# 注释
词语 权重
```

示例在 [data/interests.txt](data/interests.txt)：

```
sqlite 3
datasette 2
python 3
sql 2
```

## 怎么运行

```bash
cd student-news-brief
python3 -m newsbrief data/feeds --interests data/interests.txt --hours 72 --now 2026-12-25T04:19:39Z --threshold 3
python3 -m unittest discover -s tests -v
```

常用选项：

- `--hours 72`：只看截止时间之前 72 小时内的条目。
- `--now 2026-12-25T04:19:39Z`：把“现在”固定住，重复运行会得到同样结果。不写就用当前时间。
- `--all-time`：不按时间过滤。
- `--threshold 3`：至少 3 分才入选。
- `--limit 5`：最多列出 5 条。
- `--out 文件名`：把简报写到文件。

退出码：有入选条目是 0，一条都没有是 1，文件读不到或兴趣词写错是 2。

实际输出在 [demo/demo-output.txt](demo/demo-output.txt)，72 小时简报在 [demo/briefing.md](demo/briefing.md)，放宽到 14 天的简报在 [demo/briefing-14d.md](demo/briefing-14d.md)。测试输出在 [demo/test-output.txt](demo/test-output.txt)。9 个测试全部通过。

## 数据

[data/feeds](data/feeds) 里有两份 2026-12-25 保存的公开订阅：

- `simonwillison.xml`：Simon Willison's Weblog，Atom，30 条。这是 Horizon 说明里用作例子的订阅。
- `python-blog.xml`：Python Insider，RSS，50 条。用来同时演示两种订阅格式。

## 实际结果

和 Horizon 这次试用对齐，截止时间取 2026-12-25 04:19:39 UTC（北京时间 12:19），时间范围 72 小时。

两份订阅一共 80 条。72 小时内只剩 Simon Willison 的 7 条，Python Insider 最近一篇是 2026-12-15，所以这 72 小时里没有它的文章。

这 7 条的分数：

| 分数 | 标题 |
|---:|---|
| 20 | Sharing SQLite databases with others on dbshare.town (Datasette Advent Day 24) |
| 16 | Using OpenTelemetry Traces in Datasette to fix slow SQL (Datasette Advent Day 22) |
| 11 | Datasette Edit (Datasette Advent Day 23) |
| 8 | datasette-export-database 0.3a3 |
| 0 | Quoting Boris Cherny |
| 0 | llm-anthropic 0.32 |
| 0 | asgi-gzip 0.4 |

门槛 3 分时入选 4 条，另外 3 条分数不够。

把时间范围放宽到 336 小时（14 天）后，Python Insider 的 “Python 3.16.0 alpha 3 is now available” 进入简报，分数 12，排在第 3。这一次读到的 80 条里，时间范围外 48 条，分数不够 13 条，入选 19 条。

## 和 Horizon 对照

本机浅克隆了 Horizon 2.0.0，提交 `4791f6b`（2026-12-24 20:58 北京时间）。配置里只放了 Simon Willison 这一路 RSS，时间范围用它的默认 72 小时，没有配置任何大模型密钥。

它先完成了收集：

- RSS 找到 7 条，和上面学生版在同一时间范围里数到的 7 条一致。
- Hacker News 即使用户配置里没写，默认仍然打开，又找到 21 条。
- 全部来源合计 28 条。

随后进入 “Analyzing content with AI”，因为没有 `OPENAI_API_KEY`，程序报错退出，退出码 1，没有生成简报。Horizon 支持把提供方设成 Ollama，本机没有安装 Ollama。

所以这次能对照的是收集阶段：同一份订阅、同一个 72 小时窗口，两边都得到 7 条。后面的 AI 打分、去重和摘要，Horizon 需要模型服务，学生版改成了可以手算核对的兴趣词分数。

## 和 Horizon 的差别

Horizon 会从 RSS、Hacker News、Reddit、GitHub 等来源收集内容，再用大模型按 profile 打分、去重、写摘要，并支持邮件、Webhook 等发送方式。这个学生版只做最小的一块：解析本地 RSS/Atom、按时间过滤、按兴趣词打分、按标题去重、输出 Markdown。它不调用大模型，也不负责下载订阅。

## 可以继续练的地方

- 加一个下载订阅的步骤，用标准库 `urllib` 把 RSS 存到 `data/feeds`。
- 给兴趣词加上“必须排除”的词，例如标题里有某个词就丢掉。
- 标题不完全相同、但很像的两条，也当作重复。

## 局限

- 只读本地文件，不会自己上网抓订阅。
- 去重只看规范化后的标题是否完全相同。
- 英文整词匹配按字母和数字划界，不处理更复杂的词形变化。
- 示例兴趣词偏向 SQLite、Datasette 和 Python，换一组词，入选结果会变。
