"""build_online.py - copy the page, the compiler's Python files and the samples into docs/
so the site can be published and opened from any device (Python runs in the browser).

    python build_online.py
"""
import json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "docs")                          # GitHub Pages serves this folder
PY_FILES = ["api", "lexer", "parser", "semantic", "symbol_table", "grammar", "first_follow"]

shutil.rmtree(OUT, ignore_errors=True)
shutil.copytree(os.path.join(HERE, "ui"), OUT)                       # index.html + static/ (video, fonts)
os.makedirs(os.path.join(OUT, "py"))
open(os.path.join(OUT, ".nojekyll"), "w").close()                  # GitHub Pages: serve the files as they are
for f in PY_FILES:
    shutil.copy(os.path.join(HERE, f + ".py"), os.path.join(OUT, "py", f + ".py"))

samples = sorted(n for n in os.listdir(os.path.join(HERE, "samples")) if n.endswith(".yl"))
data = [{"name": n, "source": open(os.path.join(HERE, "samples", n), encoding="utf-8").read()} for n in samples]
with open(os.path.join(OUT, "samples.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)

for root, _, files in os.walk(OUT):
    for n in files:
        print(os.path.relpath(os.path.join(root, n), OUT).replace("\\", "/"))
