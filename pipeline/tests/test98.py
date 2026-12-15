# Δοκιμή ≥98% (Log 366): ταξινομεί τα ΓΝΩΣΤΑ προϊόντα μόνο από τον τίτλο και συγκρίνει το τελικό κουτί. Χρήση: python3 pipeline/tests/test98.py <repo>
import json, os, sys, shutil, subprocess, tempfile, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'code'))
from new_products import classify
REPO = sys.argv[1]
def run(base):
    W = tempfile.mkdtemp(); shutil.copytree(os.path.join(REPO, 'pipeline'), W, dirs_exist_ok=True)
    json.dump(base, open(f'{W}/code/catalog_base.json', 'w', encoding='utf-8'), ensure_ascii=False)
    subprocess.run(f'cd {W}/docs && python3 build_typoi.py {W} >/dev/null && python3 set_seats_extract.py >/dev/null && cd {W}/code && python3 buildCatalog.py catalog_base.json >/dev/null', shell=True, check=True)
    cat = json.load(open(f'{W}/code/catalog.json', encoding='utf-8'))
    return {f'{x[1]}|{x[0]}': k for k, v in cat.items() for x in v}
base = json.load(open(os.path.join(REPO, 'pipeline/code/catalog_base.json'), encoding='utf-8'))
actual = run(base)
pred_base = collections.defaultdict(list); res = {}; stat = collections.Counter(); why = collections.Counter()
for k, v in base.items():
    for x in v:
        s = classify(x[2], '', 'κήπου')
        res[f'{x[1]}|{x[0]}'] = (k, s, x); stat[s[0]] += 1
        if s[0] != 'βέβαιο': why[s[6]] += 1; continue
        y = list(x); y[3] = s[2] if s[2] != 'rect' or x[3] not in ('wall',) else x[3]
        y[4], y[5], y[6] = s[3], s[4], s[5]
        pred_base[s[1]].append(y)
pred = run(dict(pred_base))
print('ταξινόμηση των', sum(stat.values()), 'γνωστών:', dict(stat)); print('όχι βέβαια, γιατί:', why.most_common(8))
ok = bad = 0; conf = collections.Counter(); ex = collections.defaultdict(list)
for key, (k, s, x) in res.items():
    if s[0] != 'βέβαιο': continue
    a, p = actual.get(key, 'ΕΚΤΟΣ'), pred.get(key, 'ΕΚΤΟΣ')
    if a == p: ok += 1
    else:
        bad += 1; conf[(a, p)] += 1
        if len(ex[(a, p)]) < 3: ex[(a, p)].append(x[2][:80])
print(f'ΣΥΜΦΩΝΙΑ στα βέβαια: {ok}/{ok+bad} = {100*ok/(ok+bad):.1f}%')
for (a, p), n in conf.most_common(15): print(f'{n:4}  {a} → {p}   e.g. {ex[(a,p)]}')
