import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
files = ["guide.html", "process.html", "about.html", "404.html"]
for f in files:
    s = open(f, encoding="utf-8").read()
    if "news/index.html" in s:
        print("skip", f)
        continue
    a = '<a href="index.html#packages">宽带套餐</a>'
    b = '<li><a href="index.html#packages">宽带套餐</a></li>'
    s = s.replace(a, a + '\n      <a href="news/index.html">宽带资讯</a>', 1)
    s = s.replace(b, b + '\n          <li><a href="news/index.html">宽带资讯</a></li>', 1)
    open(f, "w", encoding="utf-8", newline="\n").write(s)
    print(f, "ok")
