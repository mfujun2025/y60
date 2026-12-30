# 优乐林宽带优选网（y60.cn）

单宽带 / 融合宽带资费聚合站，纯静态页面，按省份、运营商、速率、类型筛选，按「实付总价 / 折算月租」比较。首页之外还有一套「宽带资讯」文章体系（`/news/`），用于持续发 SEO 长尾词内容。

- 站点域名：https://y60.cn （CNAME 指向本仓库 GitHub Pages）
- 数据源：`data/products.json`（119 款在售宽带，含运营商、地区、速率、合约期、总价、折算月租、调试费、办理链接）
- 长尾词库：`content/y60-SEO词库.csv`（735 条：12 个通用词 + 6 个实务词 + 9 个商用词 + 区域词 + 337 个地级市 × 2 类城市词，含优先级、slug、URL、发布状态）
- 每日轮转队列：`content/rotation_queue.json`（21 个重点长尾词，每天 3 篇、7 天一轮，由定时任务自动执行）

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
| `content/rotation_queue.json` | 21 词每日轮询队列（游标、轮次、每词执行记录） |
| `content/topics/*.md` | 9 个商用/专线长尾词的待发布底稿（含 `{{ROT_DATA}}`、`{{ROT_FAQ}}` 占位符） |
| `daily_rotation.py` | 每日取 3 词发布/刷新文章、重建全站、自检并提交推送 |
| `assets/style.css` | 主样式 |
| `assets/extra.css` | 补充样式（筛选下拉、内容页排版、海报展示、资讯列表） |
| `assets/main.js` | 筛选 / 排序 / 分页加载 / 移动端菜单 |
| `templates/home.html` | 首页模板（含 `{{CARDS}}` 等占位符） |
| `build.py` | 渲染 `index.html` 与基础 `sitemap.xml`（含全量 ItemList 结构化数据、首屏图片优先加载、区域页与榜单页内链） |
| `build_articles.py` | 渲染 `content/*.md` → `news/*.html`、区域页、价格页、数据榜单页、旧城市页跳转页、分页列表 `news/index.html` 与 `news/index-N.html`，并重写完整 sitemap |
| `region_logic.py` | 按套餐发货范围过滤城市可办套餐，并合并可办清单一致的城市（首页与文章共用） |
| `rankings.py` | 由 `data/products.json` 自动生成 3 个年度最低价数据榜单页（含 Dataset schema） |
| `verify_p1.py` | 发布前量化验收：相似度、内链分布、结构化数据、sitemap、跳转页 |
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
# 4. 发布前校验（自检、相似度、内链、sitemap）
python check_site.py && python verify_p1.py
# 5. 词库变更时重新生成
python make_keyword_lib.py
# 6. 提交
git add 具体文件 && git commit -m "更新宽带数据/新增文章" && git push
```

## 每日长尾词轮询（定时任务）

定时任务「y60.cn 每日长尾词文章更新（3篇）」每天 05:40 执行 `python daily_rotation.py`，按 `content/rotation_queue.json` 的顺序取 3 个长尾词（21 词、每天 3 篇、7 天一轮）：

- 尚未建页的词：从 `content/topics/<slug>.md` 底稿发布到 `content/<slug>.md`，注入当期数据与一条轮换 FAQ；
- 已有文章的词：更新 `updated`、重写「本期在售数据核对」区块（全部数字由 `data/products.json` 实算），并替换「常见问题」最后一条问答（FAQPool 按 4 组轮换，与 FAQPage schema 同步）；
- 随后重跑 `build.py` → `build_articles.py` → `check_site.py` → `verify_p1.py`，自检通过后提交推送 `main`，执行记录写入 `data/rotation_log.json`（保留最近 90 天）。

手动调试：`python daily_rotation.py --dry-run` 预览本次轮到的 3 个词；`--no-push` 本地生成并校验但不提交推送。

部署方式：GitHub Pages 从 `main` 分支根目录发布，`CNAME` 写 `y60.cn`。

规范 URL（Cloudflare 侧配置，静态仓库无法做 301）：
1. SSL/TLS → Edge Certificates → **Always Use HTTPS** 开启（`http://y60.cn/` 301 到 `https://y60.cn/`）。
2. Rules → Redirect Rules：Hostname 等于 `www.y60.cn` 时 301 到 `https://y60.cn/`（已生效）。
3. GitHub Pages 对 `guide.html` 会自动响应 `/guide` 200，已通过 canonical 指回 `/guide.html` 消除重复索引，无需额外处理。

## 实务词（安装、续费、退网、移机）

`content/` 里另有一组手写实务长尾词文章：宽带安装费多少钱、宽带续费多少钱、租房宽带怎么办理、宽带不用了怎么注销、宽带移机怎么办理、宽带违约金。写法同样是 front matter + Markdown，数字全部由 `data/products.json` 实算（例如调试费只有 0 元与 100 元两档、共 3 款收 100 元，月付型套餐共 13 款）。词库中分类为「实务词」、状态「已发布」。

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
3. 跑 `python build_articles.py`，页面输出到 `news/<slug>.html`，并自动按分组均衡分配进 `news/index.html`（第 1 页，含「最近更新」）与 `news/index-N.html`，每页独立 canonical、上下页导航并纳入 sitemap。
4. 在 `content/y60-SEO词库.csv` 里把对应词的「状态」改为 `已发布`，填上 slug 与 URL。

## 区域页与数据榜单

- `region_logic.py` 的 `CITY_TARGETS` 列出有在售数据的城市，按 `data/products.json` 中 `subtitle` 的发货范围逐条过滤。可办套餐集合完全一致的城市会合并成一个省级页 `<省拼音>-kuandai-banli.html`，原来的城市 URL 保留为带 canonical + meta refresh 的静态跳转页（不进 sitemap，避免 404 与重复收录）。
- 每个区域页按**真实可办套餐**生成表格、速率最低价、运营商与放号构成、同省款数对照和 FAQPage / BreadcrumbList。要扩城市，把城市加进 `CITY_TARGETS` 后重跑即可。
- `rankings.py` 自动生成 3 个年度数据榜单页（全国最低价 TOP10、分速率最低价、17 省市最低价与重点城市实际可办最低价），标题与表格数字全部由 `data/products.json` 实算，带 Dataset schema；更新 `products.json` 后重跑构建即同步更新。

## 价格页（XX宽带多少钱）

- `build_articles.py` 的 `build_region_price_article()` 针对可办款数 ≥ `PRICE_MIN_PRODUCTS`（默认 6）的区域生成 `<同一 slug>-kuandai-duoshao.html`，与办理页 slug 一一对应。
- 内容只讲价格：三档区间、各速率最低价、各速率价格区间、各运营商报价、按合约期的一次性支出、常见问题；办理页与价格页互相内链，「下一步」段落自动带链接。
- 可办款数不足 6 款的区域不生成价格页（避免薄页），构建时会自动删掉不再生成的旧价格页。
- 词库 `content/y60-SEO词库.csv` 由 `make_keyword_lib.py` 依据 `region_logic.build_regions()` 的真实放号范围生成：合并到省页的城市标「并入省页」，价格页覆盖的区域标「已发布 / 随省页」，未纳入清单的城市为「待写」。
