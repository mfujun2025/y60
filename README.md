# 优乐林宽带优选网（y60.cn）

单宽带 / 融合宽带资费聚合站，纯静态页面，按省份、运营商、速率、类型筛选，按「折算月租」排序比较。

- 站点域名：https://y60.cn （CNAME 指向本仓库 GitHub Pages）
- 数据源：`data/products.json`（119 款在售宽带，含运营商、地区、速率、合约期、总价、折算月租、调试费、办理链接）

## 目录

| 路径 | 说明 |
| --- | --- |
| `index.html` | 首页（由 `build.py` 生成，勿手改） |
| `guide.html` | 怎么选宽带（内容页） |
| `process.html` | 办理流程与常见问题（内容页） |
| `about.html` | 关于本站 |
| `404.html` | 404 页 |
| `assets/style.css` | 主样式 |
| `assets/extra.css` | 补充样式（筛选下拉、内容页排版、海报展示） |
| `assets/main.js` | 筛选 / 排序 / 分页加载 / 移动端菜单 |
| `templates/home.html` | 首页模板（含 `{{CARDS}}` 等占位符） |
| `build.py` | 渲染 `index.html` 与 `sitemap.xml` |
| `normalize.py` | 原始数据清洗，输出 `data/products.json` |
| `data/kuandai-raw.json` | 接口原始数据备份 |

## 更新流程

```bash
# 1. 重新采集（接口每页 10 条，翻页取全量后筛 category_name == "宽带"）
python normalize.py
# 2. 生成页面与 sitemap
python build.py
# 3. 提交
git add -A && git commit -m "更新宽带数据" && git push
```

部署方式：GitHub Pages 从 `main` 分支根目录发布，`CNAME` 写 `y60.cn`。
