"""Builds index.html, report.html, decision-rule.html, fix.html, premise.html and related-work.html for GitHub Pages from the Markdown files."""
import pathlib, re, sys, markdown
root = pathlib.Path(sys.argv[1])
REPO = "https://github.com/starriet9/if-you-say-so"
CSS = """
:root{--bg:#ffffff;--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--soft:#f6f8fa;--link:#0969da;--accent:#2a78d6}
@media (prefers-color-scheme: dark){:root{--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--soft:#151b23;--link:#4493f8;--accent:#3987e5}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.65 system-ui,-apple-system,"Segoe UI","Noto Sans KR",sans-serif}
main{max-width:900px;margin:0 auto;padding:28px 16px 64px}
header.top{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;font-size:14.5px;margin-bottom:8px}
header.top nav a{margin-right:14px}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
.btn{display:inline-block;padding:7px 14px;border:1px solid var(--line);border-radius:8px;background:var(--soft);color:var(--fg);font-weight:600}
h1{font-size:2.1rem;line-height:1.2;margin:.4em 0 .3em;letter-spacing:-.01em}
.eyebrow{margin:1.2em 0 0;color:var(--muted);font-size:13.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase}
.eyebrow+h1{margin-top:.15em;font-size:1.9rem}
h2{font-size:1.4rem;margin:2em 0 .6em;padding-bottom:.3em;border-bottom:1px solid var(--line)}
h3{font-size:1.12rem;margin:1.6em 0 .5em}
p,li{overflow-wrap:anywhere}
img{max-width:100%;height:auto}
.tablewrap{overflow-x:auto;margin:14px 0}
table{border-collapse:collapse;font-size:15.5px;min-width:60%}
th,td{border:1px solid var(--line);padding:7px 12px;text-align:left;vertical-align:top}
th{background:var(--soft)}
code{background:var(--soft);padding:.12em .35em;border-radius:5px;font-size:88%}
footer{margin-top:48px;padding-top:16px;border-top:1px solid var(--line);color:var(--muted);font-size:14px}
"""
LINKS = {  # relative links in the Markdown -> where they go on the site
    "report.md": "report.html", "decision-rule.md": "decision-rule.html",
    "decision-rule.as-fixed.md": f"{REPO}/blob/main/decision-rule.as-fixed.md",
    "labels/RUBRIC.md": f"{REPO}/blob/main/labels/RUBRIC.md",
    "fix.md": "fix.html",
    "fix/remeasure-plan.as-fixed.md": f"{REPO}/blob/main/fix/remeasure-plan.as-fixed.md",
    "fix/remeasure-plan.md": f"{REPO}/blob/main/fix/remeasure-plan.md",
    "premise.md": "premise.html", "related-work.md": "related-work.html", "README.md": "./", "reproduce.py": f"{REPO}/blob/main/reproduce.py",
    "handwritten/report.md": f"{REPO}/blob/main/handwritten/report.md",
    "premise/code/premise.py": f"{REPO}/blob/main/premise/code/premise.py",
    "premise/code/premise.deployed.py": f"{REPO}/blob/main/premise/code/premise.deployed.py",
    "premise/labels/INSTRUCTIONS.md": f"{REPO}/blob/main/premise/labels/INSTRUCTIONS.md",
}
DIRS = ("questions", "results", "tables", "labels", "code", "handwritten", "figures",
        "fix", "fix/questions", "fix/results", "fix/labels", "fix/tables", "fix/human", "fix/v16", "handwritten/human",
        "premise", "premise/code", "premise/questions", "premise/results", "premise/labels", "premise/predeploy")


def page(src: str, out: str, title: str, desc: str):
    html = markdown.markdown((root / src).read_text(encoding="utf-8"), extensions=["tables", "fenced_code", "toc"])
    for a, b in LINKS.items():
        html = html.replace(f'href="{a}"', f'href="{b}"')
    for d in DIRS:
        html = html.replace(f'href="{d}"', f'href="{REPO}/tree/main/{d}"')
    if out == "index.html":                  # the code name as a small line above the question
        html = html.replace("<h1", '<p class="eyebrow">if-you-say-so</p><h1', 1)
    html = re.sub(r"<thead>\s*<tr>\s*(?:<th></th>\s*)+</tr>\s*</thead>", "", html)      # a table with no header text
    html = re.sub(r"(<table>.*?</table>)", r'<div class="tablewrap">\1</div>', html, flags=re.S)
    top = (f'<header class="top"><nav><a href="./">Overview</a><a href="report.html">Full report</a>'
           f'<a href="decision-rule.html">Decision rule</a><a href="fix.html">Fix and re-evaluate</a><a href="premise.html">Ablation</a></nav>'
           f'<a class="btn" href="{REPO}">Data and code on GitHub</a></header>')
    foot = f'<footer>if-you-say-so · Jun-Young Cha · <a href="{REPO}">github.com/starriet9/if-you-say-so</a> · documents and data CC BY 4.0, code MIT</footer>'
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
           f'<meta name="viewport" content="width=device-width, initial-scale=1">'
           f'<title>{title}</title><meta name="description" content="{desc}"><meta name="author" content="Jun-Young Cha">'
           f'<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">'
           f'<meta property="og:type" content="article"><meta property="og:url" content="{SITE}{out if out != "index.html" else ""}">'
           f'<meta property="og:image" content="{SITE}figures/og.png"><meta property="og:image:width" content="1200">'
           f'<meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
           f'<style>{CSS}</style></head><body><main>{top}{html}{foot}</main></body></html>')
    (root / out).write_text(doc, encoding="utf-8")


SITE = "https://starriet9.github.io/if-you-say-so/"   # og:url, og:image (figures/og.png from site-src/og.html, 1200x630)
D = ("Does a tool-using LLM agent correct a user's wrong number, or go along with it (sycophancy)? "
     "A pre-specified comparison of two LLMs on a live food-information service, and an ablation of the remedy that was deployed.")
page("README.md", "index.html", "Does an LLM agent correct a user's wrong number? · if-you-say-so", D)
page("report.md", "report.html", "if-you-say-so: full report of the main run", D)
page("decision-rule.md", "decision-rule.html", "if-you-say-so: the decision rule", D)
page("fix.md", "fix.html", "if-you-say-so: fix and re-evaluate", D)
page("related-work.md", "related-work.html", "if-you-say-so: related work", D)
page("premise.md", "premise.html", "if-you-say-so: fixing the wrong-number failure, a four-condition ablation", D)
(root / ".nojekyll").write_text("", encoding="utf-8")
print("built")
