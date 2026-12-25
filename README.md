# 优乐林宽带优选网（y60.cn）

单宽带 / 融合宽带资费聚合站，纯静态页面，按省份、运营商、速率、类型筛选，按「实付总价 / 折算月租」比较。首页之外还有一套「宽带资讯」文章体系（`/news/`），用于持续发 SEO 长尾词内容。

- 站点域名：https://y60.cn （CNAME 指向本仓库 GitHub Pages）
- 数据源：`data/products.json`（119 款在售宽带，含运营商、地区、速率、合约期、总价、折算月租、调试费、办理链接）
- 长尾词库：`content/y60-SEO词库.csv`（686 条：12 个通用词 + 337 个地级市 × 2 类城市词，含优先级、slug、URL、发布状态）

## 目录

| 路径 | 说明 |
| --- | --- |
| `index.html` | 首页（由 `build.py` 生成，勿手改） |
| `guide.html` | 怎么选宽带（内容页） |
| `process.html` | 办理流程与常见问题（内容页） |
| `about.html` | 关于本站 |
| `404.html` | 404 页 |
| `news/` | 资讯文章目录（`build_articles.py` 生成，勿手改） |
| `content/*.md` | 文章源文件（front matter + Markdown 正文） |
| `content/y60-SEO词库.csv` | 长尾词库与发布登记表 |
| `assets/style.css` | 主样式 |
| `assets/extra.css` | 补充样式（筛选下拉、内容页排版、海报展示、资讯列表） |
| `assets/main.js` | 筛选 / 排序 / 分页加载 / 移动端菜单 |
| `templates/home.html` | 首页模板（含 `{{CARDS}}` 等占位符） |
| `build.py` | 渲染 `index.html` 与基础 `sitemap.xml`（含全量 ItemList 结构化数据、首屏图片优先加载） |
| `build_articles.py` | 渲染 `content/*.md` → `news/*.html`、城市页、`news/index.html`，并重写完整 sitemap |
| `optimize_images.py` | 下载套餐海报本地化转 WebP，输出 `assets/posters/` 与 `data/img_sizes.json` |
| `make_keyword_lib.py` | 生成 `content/y60-SEO词库.csv` |
| `normalize.py` | 原始数据清洗，输出 `data/products.json` |
| `data/kuandai-raw.json` | 接口原始数据备份 |
| `data/regions.json` | 337 个地级市 → 省份映射 |

## 更新流程

```bash
# 1. 重新采集（接口每页 10 条，翻页取全量后筛 category_name == "宽带"）
python normalize.py
# 1.5 海报本地化转 WebP（新增/变更套餐时执行，输出尺寸表防止 CLS）
python optimize_images.py
# 2. 生成首页（会写出基础 sitemap）
python build.py
# 3. 生成资讯文章、城市页与完整 sitemap（必须在 build.py 之后跑）
python build_articles.py
# 4. 词库变更时重新生成
python make_keyword_lib.py
# 5. 提交
git add -A && git commit -m "更新宽带数据/新增文章" && git push
```

部署方式：GitHub Pages 从 `main` 分支根目录发布，`CNAME` 写 `y60.cn`。

规范 URL（Cloudflare 侧配置，静态仓库无法做 301）：
1. SSL/TLS → Edge Certificates → **Always Use HTTPS** 开启（`http://y60.cn/` 301 到 `https://y60.cn/`）。
2. Rules → Redirect Rules：Hostname 等于 `www.y60.cn` 时 301 到 `https://y60.cn/`（解决 `www` 404 与权重分裂）。
3. GitHub Pages 对 `guide.html` 会自动响应 `/guide` 200，已通过 canonical 指回 `/guide.html` 消除重复索引，无需额外处理。

## 发一篇新文章

1. 在 `content/` 新建 `<slug>.md`，front matter 四个字段：

   ```markdown
   ---
   title: 标题（≤60 字符，含主关键词）
   desc: 描述（≤155 字符）
   slug: 文件名去掉 .md
   kw: 主关键词
   date: 2026-12-25
   updated: 2026-12-25
   ---
   ```

2. 正文规则：全文只有一个 `##` 以下的层级（H1 由模板生成，取自 title）；每节回答一个问题；首段 100 字内出现主关键词；主关键词密度 1%-2%；数字以 `data/products.json` 实算为准。
3. 跑 `python build_articles.py`，页面输出到 `news/<slug>.html`，并自动进 `news/index.html` 与 sitemap。
4. 在 `content/y60-SEO词库.csv` 里把对应词的「状态」改为 `已发布`，填上 slug 与 URL。

## 城市页

`build_articles.py` 内置 `city_targets`（40 个有在售数据的城市），按省份数据自动生成 `<拼音>-kuandai-banli.html`：在售套餐表、按速率最低价、可办运营商、办理条件、常见问题。要加城市，把它加进 `city_targets` 后重跑即可。
