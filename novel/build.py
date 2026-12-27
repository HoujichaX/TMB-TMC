import re, pathlib
d = pathlib.Path(__file__).parent
core = (d / "core.js").read_text(encoding="utf-8")
core = re.sub(r"if \(typeof module !== 'undefined'\).*\n", "", core)   # ブラウザ用: node用exportを外す
html = (d / "template.html").read_text(encoding="utf-8").replace("/*__CORE__*/", core)
(d / "boku_inu_hana.html").write_text(html, encoding="utf-8")
print("built", len(html), "bytes")
