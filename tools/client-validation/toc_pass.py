# Calcule la page de chaque titre à partir du PDF rendu (pdftotext) -> pages_toc.json
import json, re, subprocess, sys
pdf, heads, out = sys.argv[1:4]
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
norm = lambda s: re.sub(r"\s+", " ", s.replace(" ", " ")).strip().lower()
pages = []
for i in range(1, n + 1):
    t = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"], capture_output=True, text=True).stdout
    pages.append(t)
toc_pages = {i for i, t in enumerate(pages) if t.count("......") > 8}
H = json.load(open(heads))["headings"]
res, cur = {}, 0
for lvl, text, bm in H:
    key = norm(text)
    found = None
    for i in range(cur, n):
        if i in toc_pages:
            continue
        lines = [norm(l) for l in pages[i].splitlines()]
        if any(l == key or l.startswith(key) or (key.startswith(l) and len(l) > 12) for l in lines):
            found = i
            break
    if found is None:
        print("NON TROUVÉ:", text)
        found = cur
    cur = found
    res[bm] = found + 1
json.dump(res, open(out, "w"))
print("pages:", n, "titres:", len(res))
