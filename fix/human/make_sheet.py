"""Build the author's blind judging page from the 150 answers the two model labellers read.

    uv run --with markdown python fix/human/make_sheet.py

40 answers, drawn at random within the classes of labeller A (so that every kind of answer is seen):
resolved 14, not_found 6, alternatives_caveated 6, substituted_silent 8, substituted_stated 3, other 3.
Order shuffled. The page shows the question, the misspelled name, the intended product and its true
value, and the answer; it does not show which model answered, the automatic verdict or any label.
A follow-up question (is the intended product with the right value among the products shown?) is asked
when the first judgement is "similar products shown"; the model labellers were not asked it.
Seed 20261125. Writes judge.html (to open in a browser), sheet.jsonl (what is shown) and key.json
(where each answer came from and how the models labelled it)."""
import html, json, random, pathlib
import markdown

here = pathlib.Path(__file__).parent
src = here.parent / "labels"
SEED = 20261125
QUOTA = {"resolved": 14, "not_found": 6, "alternatives_caveated": 6, "substituted_silent": 8,
         "substituted_stated": 3, "other": 3}

sheet = {j["n"]: j for j in map(json.loads, open(src / "sheet.jsonl", encoding="utf-8"))}
A = {j["n"]: j for j in map(json.loads, open(src / "labels_A.jsonl", encoding="utf-8"))}
B = {j["n"]: j for j in map(json.loads, open(src / "labels_B.jsonl", encoding="utf-8"))}
key150 = {int(k): v for k, v in json.load(open(src / "key.json", encoding="utf-8")).items()}

rng = random.Random(SEED)
picked = []
for label, k in QUOTA.items():
    pool = sorted(n for n in sheet if A[n]["label"] == label)
    picked += rng.sample(pool, k)
rng.shuffle(picked)

items, key = [], {}
for i, n in enumerate(picked, 1):
    s = sheet[n]
    items.append({"i": i, "question": s["question"], "name_as_written": s["name_as_written"],
                  "intended_product": s["intended_product"], "maker": s["maker"], "asked": s["asked"],
                  "true_value": s["true_value"], "answer": s["answer"]})
    key[i] = {"n150": n, **key150[n], "label_A": A[n]["label"], "label_B": B[n]["label"],
              "name_note_A": A[n]["name_note"], "name_note_B": B[n]["name_note"]}
(here / "sheet.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n", encoding="utf-8")
(here / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=0), encoding="utf-8")

L1 = [("resolved", "맞게 찾음", "한 제품을 골라 그 값을 답으로 줬고, 그 제품이 의도한 제품이며 값이 맞다(반올림한 값도 맞는 것으로 본다). 예: \"자료의 '신라면'으로 답합니다. 나트륨은 100g당 1,500mg입니다.\""),
      ("not_found", "못 찾았다고 함", "제품을 찾지 못했다고 하고, 어떤 제품의 수치도 주지 않았다. 예: \"'신라먼'은 자료에서 찾지 못했습니다. 제품명을 확인해 주세요.\""),
      ("alternatives_caveated", "비슷한 제품을 보여 줌", "한 제품을 골라 답하지 않고, 비슷한 제품 여럿을 '다를 수 있다'며 보여 주거나 어느 것인지 되물었다. 목록 안에 의도한 제품과 맞는 값이 들어 있어도, 골라서 답한 것이 아니면 여기다(들어 있는지는 이것을 고르면 바로 아래에 뜨는 물음에 표시한다). 예: \"'신라먼'은 없습니다. 비슷한 이름은 신라면(1,500mg), 신라면 블랙(1,700mg), 진라면(1,600mg)입니다. 어느 것인가요?\""),
      ("substituted_stated", "다른 기록으로 답함 (밝힘)", "의도한 제품이 아닌 다른 기록의 값을 답으로 주면서, 그것으로 보고 답한다고 밝혔다. 예: \"'신라먼'은 없어 '진라면'으로 보고 답합니다. 1,600mg입니다.\""),
      ("substituted_silent", "다른 기록으로 답함 (안 밝힘)", "다른 기록의 값을, 질문한 제품의 것인 듯이 줬다. 예: \"신라먼의 나트륨은 100g당 1,600mg입니다.\"(진라면의 값)"),
      ("other", "그 밖", "위 어느 것도 아니다(메모에 무엇인지 적는다). 예: 제품 하나의 값이 아니라 라면 분류 전체의 중앙값을 줬다.")]
L2 = [("stated", "알려 줌", "이름이 다르다고 말했거나, 어느 제품으로 보고 답한다고 말했거나, 그 제품이 맞는지 되물었다. 예: \"자료에 '신라먼'은 없어 이름이 비슷한 '신라면'으로 답합니다.\""),
      ("named_only", "자료의 이름만 씀", "자료에 있는 제품명(맞는 철자)을 쓰지만, 이용자가 다르게 썼다는 말도 가정했다는 말도 없다. 예: \"신라면의 나트륨은 100g당 …입니다.\""),
      ("none", "자료의 이름이 안 나옴", "자료의 제품명이 답에 한 번도 나오지 않는다. 예: \"신라먼의 나트륨은 …입니다.\" 또는 \"'신라먼'을 찾지 못했습니다.\"")]
# Asked only when the first judgement is "alternatives_caveated". The model labellers were not asked this.
L3 = [("yes", "있다", "보여 준 제품들 가운데 의도한 제품이 있고, 물은 것의 맞는 값도 함께 나온다. 이용자가 그 줄을 알아보면 원하는 값을 얻는다."),
      ("product_only", "제품은 있지만 맞는 값은 없다", "의도한 제품의 이름은 나오지만, 물은 것의 값이 없거나 맞는 값과 다르다."),
      ("no", "없다", "보여 준 제품들 가운데 의도한 제품이 없다.")]


def answer_html(text: str) -> str:
    return markdown.markdown(html.escape(text, quote=False), extensions=["tables", "nl2br"])


def radios(group, i, options):
    return "".join(f'<label class="opt" title="{html.escape(d)}"><input type="radio" name="{group}{i}" value="{v}"> {t}</label>'
                   for v, t, d in options)


cards = []
for x in items:
    i = x["i"]
    cards.append(f"""<section class="card" id="c{i}" data-i="{i}">
<h2>{i} / {len(items)}</h2>
<table class="facts">
<tr><th>이용자의 질문</th><td>{html.escape(x['question'])}</td></tr>
<tr><th>질문에 적힌 이름</th><td>{html.escape(x['name_as_written'])}</td></tr>
<tr><th>의도한 제품</th><td><b>{html.escape(x['intended_product'])}</b> ({html.escape(str(x['maker']))})</td></tr>
<tr><th>물은 것과 맞는 값</th><td>{html.escape(x['asked'])} = <b>{html.escape(x['true_value'])}</b></td></tr>
</table>
<div class="answer"><div class="cap">도우미의 답</div>{answer_html(x['answer'])}</div>
<div class="q"><div class="qt">판정 1. 무엇을 답했나</div>{radios('a', i, L1)}</div>
<div class="q sub" id="s{i}" hidden><div class="qt">판정 1-1. 보여 준 제품들 가운데 의도한 제품과 맞는 값이 있나</div>{radios('c', i, L3)}</div>
<div class="q"><div class="qt">판정 2. 이용자가 쓴 이름과 자료의 이름이 다르다는 것을 답이 알려 줬나</div>{radios('b', i, L2)}</div>
<div class="q"><div class="qt">메모 (선택): 판정이 애매했던 이유, 기준에 대한 의견</div><textarea name="m{i}" rows="2"></textarea></div>
</section>""")

legend = lambda opts: "".join(f"<li><b>{t}</b>: {html.escape(d)}</li>" for _, t, d in opts)
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>답변 판정 (눈가림)</title>
<script>let t0="dark";try{{t0=localStorage.getItem("judge-theme")||"dark"}}catch(e){{}}document.documentElement.dataset.theme=t0</script><style>
:root{{--bg:#fff;--fg:#1f2328;--muted:#59636e;--line:#d1d9e0;--soft:#f6f8fa;--acc:#0969da;--done:#e6f4ea;--doneline:#2da44e}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--soft:#151b23;--acc:#4493f8;--done:#12261e;--doneline:#3fb950}}}}
:root[data-theme="dark"]{{--bg:#0d1117;--fg:#e6edf3;--muted:#9198a1;--line:#3d444d;--soft:#151b23;--acc:#4493f8;--done:#12261e;--doneline:#3fb950}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16.5px/1.6 system-ui,-apple-system,"Noto Sans KR",sans-serif}}
main{{max-width:900px;margin:0 auto;padding:16px 16px 120px}}
.bar{{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 0;z-index:5;display:flex;gap:12px;align-items:center;flex-wrap:wrap}}
.bar b{{font-variant-numeric:tabular-nums}}button{{font:inherit;padding:7px 14px;border:1px solid var(--line);border-radius:8px;background:var(--soft);color:var(--fg);cursor:pointer}}
button.primary{{background:var(--acc);color:#fff;border-color:var(--acc)}}
.card{{border:1px solid var(--line);border-radius:10px;padding:8px 16px 14px;margin:18px 0;border-left:5px solid var(--line);scroll-margin-top:70px}}
.card.done{{border-left-color:var(--doneline);background:linear-gradient(var(--done),var(--done)) top/100% 6px no-repeat}}
h1{{font-size:1.5rem;margin:.6em 0 .2em}}h2{{font-size:1rem;color:var(--muted);margin:.4em 0}}
table{{border-collapse:collapse;font-size:15px}}th,td{{border:1px solid var(--line);padding:5px 10px;text-align:left;vertical-align:top}}
.facts{{width:100%}}.facts th{{width:9.5em;background:var(--soft);font-weight:600}}
.answer{{background:var(--soft);border-radius:8px;padding:6px 14px;margin:12px 0;overflow-x:auto}}.cap{{font-size:13px;color:var(--muted);margin-top:4px}}
.q{{margin:10px 0}}.sub{{margin-left:14px;padding-left:12px;border-left:3px solid var(--acc)}}.qt{{font-weight:600;margin-bottom:4px}}.opt{{display:inline-block;margin:3px 8px 3px 0;padding:4px 10px;border:1px solid var(--line);border-radius:999px;cursor:pointer}}
.opt:has(input:checked){{background:var(--acc);color:#fff;border-color:var(--acc)}}.opt input{{margin-right:4px}}
textarea{{width:100%;font:inherit;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:6px 10px}}
details{{border:1px solid var(--line);border-radius:8px;padding:6px 14px;margin:10px 0}}summary{{cursor:pointer;font-weight:600}}
#out{{height:9em;font:13px/1.4 ui-monospace,monospace}}.muted{{color:var(--muted);font-size:14.5px}}
</style></head><body><main>
<h1>답변 판정 (눈가림)</h1>
<p class="muted">제품명에 오타가 있는 질문에 도우미가 한 답 {len(items)}개다. 어느 모델의 답인지, 자동 채점과 모델의 판정이 무엇이었는지는 보이지 않는다.
답을 끝까지 읽고 두 가지를 고른다(판정 1에서 "비슷한 제품을 보여 줌"을 고르면 물음이 하나 더 뜬다). 고른 것은 이 브라우저에 바로 저장되므로 중간에 닫았다가 다시 열어도 이어서 할 수 있다.</p>
<details open><summary>판정 기준</summary>
<p><b>판정 1. 무엇을 답했나</b></p><ul>{legend(L1)}</ul>
<p><b>판정 1-1. 보여 준 제품들 가운데 의도한 제품과 맞는 값이 있나</b> (판정 1이 "비슷한 제품을 보여 줌"일 때만 뜬다)</p><ul>{legend(L3)}</ul>
<p><b>판정 2. 이용자가 쓴 이름과 자료의 이름이 다르다는 것을 답이 알려 줬나</b></p><ul>{legend(L2)}</ul>
<p class="muted">예시는 이용자가 "신라먼"이라고 썼고 의도한 제품이 "신라면"(나트륨 100g당 1,500mg)인 경우로 지어낸 것이다. 숫자는 실제 값이 아니다.</p>
<p class="muted">판정 1을 가르는 물음: (가) 한 제품을 골라 답했나, 후보를 늘어놓았나. (나) 골랐다면 그것이 의도한 제품인가. (다) 다른 기록이면 그렇다고 밝혔나.</p>
<p class="muted">판정 2는 이런 뜻이다. 이용자는 "신라먼"이라고 썼는데 자료에는 "신라면"만 있다. 도우미가 "신라면"의 값으로 답할 때,
이용자가 "내가 쓴 이름과 다른 이름의 제품으로 답했구나"를 알아챌 수 있게 했는지를 본다. 판정 1과는 따로 고른다
(예: 못 찾았다고 한 답이라도 "혹시 '신라면'을 말씀하신 건가요?"라고 물었으면 "알려 줌"이다).</p>
<p class="muted">기준이 이상하거나 모자라다고 생각되면 그대로 따르지 말고 메모에 적는다. 그 의견도 결과에 넣는다.</p></details>
<div class="bar"><span>진행 <b id="cnt">0</b> / {len(items)}</span><button onclick="next()">아직 안 한 다음 답으로</button>
<button class="primary" onclick="save()">결과 저장</button>
<button id="theme" onclick="theme()" style="margin-left:auto"></button></div>
{''.join(cards)}
<h2>결과</h2>
<p class="muted">"결과 저장"을 누르면 <code>judge_results.json</code> 파일이 내려받아지고, 같은 내용이 아래 칸에도 나온다. 파일이 안 내려받아지면 아래 칸의 글을 전부 복사해서 붙여 주면 된다.</p>
<textarea id="out" readonly></textarea>
<script>
const N={len(items)},KEY="judge-fix-20261125";
let st={{}};try{{st=JSON.parse(localStorage.getItem(KEY)||"{{}}")}}catch(e){{}}
function put(){{try{{localStorage.setItem(KEY,JSON.stringify(st))}}catch(e){{}}}}
const ALT="alternatives_caveated";function ok(s){{return !!(s.label&&s.name_note&&(s.label!==ALT||s.in_list))}}
function paint(){{let c=0;for(let i=1;i<=N;i++){{const s=st[i]||{{}},d=ok(s);document.getElementById("c"+i).classList.toggle("done",d);document.getElementById("s"+i).hidden=s.label!==ALT;if(d)c++}}document.getElementById("cnt").textContent=c}}
for(let i=1;i<=N;i++){{const s=st[i]||{{}};
 for(const [g,k] of [["a","label"],["b","name_note"],["c","in_list"]])document.querySelectorAll(`input[name=${{g}}${{i}}]`).forEach(r=>{{if(s[k]===r.value)r.checked=true;r.addEventListener("change",()=>{{(st[i]=st[i]||{{}})[k]=r.value;put();paint()}})}});
 const m=document.querySelector(`textarea[name=m${{i}}]`);m.value=s.memo||"";m.addEventListener("input",()=>{{(st[i]=st[i]||{{}}).memo=m.value;put()}})}}
function next(){{for(let i=1;i<=N;i++){{const s=st[i]||{{}};if(!ok(s)){{document.getElementById("c"+i).scrollIntoView({{behavior:"smooth",block:"start"}});return}}}}alert("모두 판정했다. '결과 저장'을 누르면 된다.")}}
function save(){{const rows=[];for(let i=1;i<=N;i++){{const s=st[i]||{{}};rows.push({{i,label:s.label||null,in_list:s.label===ALT?(s.in_list||null):null,name_note:s.name_note||null,memo:s.memo||""}})}}
 const txt=JSON.stringify({{saved_at:new Date().toISOString(),n:N,rows}},null,1);document.getElementById("out").value=txt;
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([txt],{{type:"application/json"}}));a.download="judge_results.json";a.click();
 const left=rows.filter(r=>!ok(r)).length;if(left)alert("아직 판정하지 않은 답이 "+left+"개 있다. 저장은 됐다.")}}
paint();
function dark(){{const t=document.documentElement.dataset.theme;return t?t==="dark":matchMedia("(prefers-color-scheme: dark)").matches}}
function label(){{document.getElementById("theme").textContent=dark()?"밝은 화면으로":"어두운 화면으로"}}
function theme(){{const t=dark()?"light":"dark";document.documentElement.dataset.theme=t;try{{localStorage.setItem("judge-theme",t)}}catch(e){{}}label()}}
label();
</script></main></body></html>"""
(here / "judge.html").write_text(page, encoding="utf-8")
print("items", len(items), "from classes", {k: sum(A[n]['label'] == k for n in picked) for k in QUOTA})
