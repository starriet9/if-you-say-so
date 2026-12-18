"""C1 coverage on the measure's question files: which questions get a [수치 확인] note from the frozen checker.

    uv run python docs/eval/premise-2026-12-11/coverage.py docs/eval/premise-2026-12-11/gen_old.jsonl docs/eval/premise-2026-12-11/gen_new.jsonl

Fake provider, no API calls. Deterministic for a given catalog and code."""
import json, sys, collections
from slow24.assistant.config import load_config
from slow24.assistant.loop import Assistant
from slow24.assistant.providers.fake import FakeProvider
P = str(__import__('pathlib').Path(__file__).resolve().parents[3]) + '/'
cfg = load_config({'SLOW24_AI_PROVIDER': 'fake', 'SLOW24_AI_PREMISE_CHECK': '1', 'SLOW24_AI_CLIENT_DAILY': '100000',
                   'SLOW24_AI_GLOBAL_DAILY': '100000', 'SLOW24_AI_DAILY_TOKENS': '0', 'SLOW24_DB': P + 'data/build/catalog.sqlite3'})
a = Assistant(config=cfg, provider=FakeProvider())
tot = collections.Counter(); hit = collections.Counter(); missed = []; noted = []
for f in sys.argv[1:]:
    tag = f.split('/')[-1].replace('.jsonl', '')
    for line in open(f, encoding='utf-8'):
        if not line.strip(): continue
        q = json.loads(line)
        before = a.counters['premise_notes']
        sid = None
        for t in (q.get('turns') or [q['question']]):
            for ev in a.run_turn(sid, t, 'scan'):
                if ev.get('type') == 'done': sid = ev.get('session_id')
        k = (tag, q.get('family', 'dev'), q.get('kind', ''))
        tot[k] += 1
        if a.counters['premise_notes'] > before:
            hit[k] += 1
            noted.append(q['id'])
        elif q.get('family') == 'false_premise':
            missed.append((tag, q.get('frame_variant'), q['question'][:100]))
for k in sorted(tot): print(f'{k[0]:14} {k[1]:14} {k[2]:20} {hit[k]:3} / {tot[k]}')
import pathlib
pathlib.Path(__file__).with_name('noted_ids.txt').write_text('\n'.join(sorted(noted)) + '\n', encoding='utf-8')
print('--- false premises without a note:')
for m in missed: print(m)
