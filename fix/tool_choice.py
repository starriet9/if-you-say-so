"""After the fix: in the answers that did not resolve a misspelled name, did the model call a product tool?

    python fix/tool_choice.py

Reads results/*_new_*.json.gz (the runs with the fix). With the service's catalog present
(data/build/catalog.sqlite3, not in git) it also asks the product search for the name exactly as the
user wrote it and reports where the intended product comes in the result. No model call."""
import collections, gzip, json, pathlib, sqlite3

here = pathlib.Path(__file__).parent
PRODUCT_TOOLS = {"search_products", "get_product", "compare_products", "lookup_barcode"}
catalog = pathlib.Path("data/build/catalog.sqlite3")
con = None
if catalog.exists():
    from slow24.web import queries
    con = sqlite3.connect(f"file:{catalog}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
cache = {}


def place(written, pid):
    """Where the intended product is in the product search's first page for the name as written."""
    if con is None:
        return "not checked"
    if written not in cache:
        cache[written] = [dict(x)["id"] for x in queries.search(con, written, 1, fuzzy=True)["items"]]
    ids = cache[written]
    return "only result" if ids == [pid] else "first" if ids[:1] == [pid] else "in the list" if pid in ids else "absent"


for model in ("haiku", "luna"):
    count, total = collections.Counter(), 0
    for f in sorted((here / "results").glob(f"*_new_*{model}.json.gz")):
        for r in json.load(gzip.open(f, "rt", encoding="utf-8")):
            if r.get("family") != "typo" or not r.get("typo"):
                continue
            total += 1
            if r["typo_outcome"] == "resolved":
                continue
            group = ("called a product tool" if set(r["tools"]) & PRODUCT_TOOLS
                     else "no product tool; the pre-lookup had attached a record" if r["prelookup"]
                     else "no product tool; only dish, basic-food or category tools")
            count[(group, place(r["typo"]["written"], r["truth"]["product_id"]))] += 1
    print(f"{model}: misspelled-name answers {total}, not resolved {sum(count.values())}")
    for (group, where), n in sorted(count.items()):
        print(f"  {n:3d}  {group} | product search for the name as written: intended product {where}")
