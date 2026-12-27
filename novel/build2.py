import re, pathlib
d = pathlib.Path(__file__).parent
strip = lambda s: re.sub(r"if \(typeof module !== 'undefined'\).*\n", "", s)
core = strip((d / "core.js").read_text(encoding="utf-8"))
checks = strip((d / "checks.js").read_text(encoding="utf-8")).replace("'use strict';", "")
html = (d / "checker_template.html").read_text(encoding="utf-8").replace("/*__CORE__*/", core).replace("/*__CHECKS__*/", checks)
(d / "checker.html").write_text(html, encoding="utf-8")
print("built", len(html), "bytes")
