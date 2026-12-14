# Περιγραφές εμπόρου σε κάθε ανανέωση (v29.11, 14/12/2026).
# Χρήση: update_descriptions.py merge <WORK>          → συγχωνεύει τις φρέσκες του feed με τις χθεσινές (για τους κανόνες)
#        update_descriptions.py site <WORK> <ROOT>    → descriptions.json για το καλάθι, μόνο για τα προϊόντα της μακέτας
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'code'))
from desc_clean import clean_rules, clean_show
mode, WORK = sys.argv[1], sys.argv[2]
RAW = os.path.join(WORK, 'docs/product_descriptions.json')
CLEAN = os.path.join(WORK, 'docs/product_descriptions_clean.json')
load = lambda p: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
dump = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
if mode == 'merge':
    old, fresh = load(RAW), load(os.path.join(WORK, 'out/descriptions_feed.json'))
    changed = sum(1 for k, v in fresh.items() if old.get(k) != v)
    added = sum(1 for k in fresh if k not in old)
    merged = {**old, **fresh}   # ό,τι δεν ήρθε σήμερα (έμπορος σε αναμονή, προϊόν που λείπει) κρατά τη χθεσινή
    dump(merged, RAW); dump({k: clean_rules(v) for k, v in merged.items()}, CLEAN)
    with open(os.path.join(WORK, 'out/report.md'), 'a', encoding='utf-8') as f:
        f.write(f'\n#### Περιγραφές\n\nΑπό το feed: {len(fresh):,} · άλλαξαν {changed - added:,} · νέες {added:,} · σύνολο {len(merged):,}\n')
    print(f'περιγραφές: {len(fresh)} από το feed, {changed - added} άλλαξαν, {added} νέες')
else:
    ROOT = sys.argv[3]
    cat = load(os.path.join(WORK, 'code/catalog.json')); raw = load(RAW)
    keys = {f'{x[1]}|{x[0]}' for v in cat.values() for x in v}
    site = {}
    for k in keys:
        t = clean_show(raw.get(k, ''))
        if len(t) >= 20: site[k] = t
    dump(site, os.path.join(ROOT, 'descriptions.json'))
    print(f'descriptions.json: {len(site)} από {len(keys)} προϊόντα της μακέτας')
