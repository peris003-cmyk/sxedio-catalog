# Προσομοίωση: πόσα νέα «βέβαια» θα έμπαιναν στη μακέτα και σε ποιο κουτί. ΔΕΝ γράφει τίποτα στο repo. Χρήση: python3 pipeline/tests/apply_new.py <repo>
import json, os, sys, gzip, shutil, subprocess, tempfile, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'code'))
from new_products import classify
REPO = sys.argv[1]
C = json.load(gzip.open(f'{REPO}/pipeline/new/candidates.json.gz', 'rt', encoding='utf-8'))
num = lambda s: float(str(s).replace(',', '.')) if s not in (None, '') else None
base = json.load(open(f'{REPO}/pipeline/code/catalog_base.json', encoding='utf-8'))
stat = collections.Counter(); per = collections.defaultdict(collections.Counter); why = collections.Counter(); new = {}
for u in C:
    m, pid, name, cat, size, price, stock, hasurl, hasimg, brand, desc = u[:11]
    s = classify(name, size, cat); stat[s[0]] += 1; per[m][s[0]] += 1
    if s[0] != 'βέβαιο': why[(s[0], s[6])] += 1; continue
    new.setdefault(s[1], []).append([pid, m, name, s[2], s[3], s[4], s[5], num(price), 'x', 'x', brand, 0, 0.0])
print('Υποψήφια:', len(C), dict(stat))
for (a, b), n in why.most_common(12): print(f'   {n:6}  {a}: {b}')
print('Ανά έμπορο:'); [print(f'   {m:18}', dict(c)) for m, c in sorted(per.items(), key=lambda kv: -sum(kv[1].values()))]
W = tempfile.mkdtemp(); shutil.copytree(f'{REPO}/pipeline', W, dirs_exist_ok=True)
for k, v in new.items(): base.setdefault(k, []).extend(v)
json.dump(base, open(f'{W}/code/catalog_base.json', 'w', encoding='utf-8'), ensure_ascii=False)
subprocess.run(f'cd {W}/docs && python3 build_typoi.py {W} >/dev/null && python3 set_seats_extract.py >/dev/null && cd {W}/code && python3 buildCatalog.py catalog_base.json | tail -4', shell=True, check=True)
cat = json.load(open(f'{W}/code/catalog.json', encoding='utf-8'))
newids = {f'{x[1]}|{x[0]}' for v in new.values() for x in v}
box = collections.Counter(); boxm = collections.defaultdict(collections.Counter); old = collections.Counter()
for k, v in cat.items():
    for x in v:
        if f'{x[1]}|{x[0]}' in newids: box[k] += 1; boxm[k][x[1]] += 1
        else: old[k] += 1
print(f'ΜΠΑΙΝΟΥΝ ΣΤΗ ΜΑΚΕΤΑ: {sum(box.values())} νέα (από {len(newids)} βέβαια) · σήμερα {sum(old.values())}')
for k in sorted(set(box) | set(old), key=lambda k: -box[k]): print(f'   {k:34} {old[k]:5} → +{box[k]:5}   {dict(boxm[k].most_common(2))}')
