# sxedio · ανανέωση καταλόγου από το Linkwise feed (βήμα 1: γνωστά προϊόντα)
# Χρήση: python3 refresh_catalog.py <feed.json|feed.csv> [catalog_base.json] [έξοδος_φάκελος]
# Τι κάνει: για κάθε προϊόν που ΗΔΗ είναι στον κατάλογο (έμπορος + product_id) παίρνει από το feed
# τιμή, link, φωτογραφία, διαθεσιμότητα. Ό,τι λείπει από το feed ή είναι εκτός αποθέματος φεύγει.
# Ασφάλεια: αν ένας έμπορος χάσει πάνω από το 20% των προϊόντων του, κρατάμε τα χθεσινά του
# (πιθανό σπασμένο feed) και το γράφουμε στην αναφορά. Τα άγνωστα (νέα) προϊόντα μετριούνται μόνο.
import json, csv, sys, os, re, html, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from desc_clean import clean_feed, clean_rules
KW = re.compile(r'τραπεζ[αά]κι|τραπ[εέ]ζι|καναπ[εέ]|γωνιακ|πολυθρ[οό]ν|καρ[εέ]κλ|σκαμπ[οό]|πάγκ|παγκ[αά]κι|ξαπλ[ωώ]στρ|σεζλ[οό]ν|υποπ[οό]δι|πουφ|μαξιλ[αά]ρ', re.I)
DIMS = re.compile(r'\d\s*[xXχΧ×]\s*\d')
def facts(d):
    """Σύντομα στοιχεία περιγραφής για τα σετ (15/12): ποια κομμάτια αναφέρει + οι προτάσεις με διαστάσεις (≤700 χαρ.)."""
    t = clean_feed(clean_rules(d))   # 21/12 (R0): πρώτα έξω το CSS του designdrops («#html-body[data-pb-style…]{…}»)
    kws = sorted({m.group(0).lower() for m in KW.finditer(t)})
    dims = [x.strip() for x in re.split(r'(?<=[.!;])\s+|\n|\s+-\s+', t) if DIMS.search(x)]
    return ('κομμάτια: ' + ', '.join(kws) + ' | ' + ' | '.join(dims))[:700]
from collections import Counter, defaultdict
# v33.3 · ΛΙΣΤΑ ΑΓΟΡΩΝ (founder 19/12: «μόνο υλικό από Linkwise»): χρόνος παράδοσης + μεταφορικά, ΑΥΤΟΥΣΙΑ όπως τα δίνει ο έμπορος
def logi(r):
    av = re.sub(r'\s+', ' ', html.unescape(str(r.get('availability') or ''))).strip()[:80]
    sh = num(r.get('shipping'))
    return (av, sh if sh and sh > 0 else None)

HERE = os.path.dirname(os.path.abspath(__file__))
FEED = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'catalog_base.json')
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'out')
GATE = float(os.environ.get('SXEDIO_GATE', '0.80'))  # 0 = αποδοχή όλων (μόνο στην πρώτη εκκίνηση)
os.makedirs(OUT, exist_ok=True)

def num(s):
    if s in (None, ''): return None
    s = str(s).strip().replace('.', '').replace(',', '.') if ',' in str(s) else str(s).strip()
    try: return float(s)
    except ValueError: return None

def rows(path):
    """Ροή γραμμών feed χωρίς να φορτωθεί όλο στη μνήμη (JSON πίνακας με εσοχές, ή CSV)."""
    if path.endswith('.csv'):
        csv.field_size_limit(1 << 30)  # μερικές περιγραφές ξεπερνούν το όριο των 128 KB
        with open(path, encoding='utf-8-sig', newline='') as f:
            first = f.readline(); f.seek(0)
            for r in csv.DictReader(f, delimiter=';' if first.count(';') > first.count(',') else ','):
                yield r
        return
    # JSON πίνακας με εσοχή 4: κάθε αντικείμενο ανοίγει με «    {» και κλείνει με «    }».
    # Όχι μέτρηση αγκίστρων: οι περιγραφές περιέχουν { } μέσα σε κείμενο.
    buf = None
    with open(path, encoding='utf-8') as f:
        for line in f:
            if buf is None:
                if line.rstrip() == '    {': buf = [line]
                continue
            buf.append(line)
            if line.startswith('    }') and not line.startswith('     '):
                try: yield json.loads(''.join(buf).rstrip().rstrip(','))
                except json.JSONDecodeError: pass
                buf = None

def prog(r):
    p = r.get('program')
    if isinstance(p, dict): return p.get('name', '')
    return r.get('program_name', '') or ''

t0 = time.time()
base = json.load(open(BASE, encoding='utf-8'))
def norm(s): return re.sub(r'\W+', ' ', html.unescape(s or '').lower()).strip()
ours = {}   # (έμπορος, id) → λίστα αναφορών [κλειδί, θέση]
byname = {} # (έμπορος, όνομα) → (έμπορος, id): εφεδρικό ταίριασμα όταν ο έμπορος αλλάζει κωδικούς
for k, v in base.items():
    for i, x in enumerate(v):
        ours.setdefault((x[1], str(x[0])), []).append((k, i)); byname[(x[1], norm(x[2]))] = (x[1], str(x[0]))
before = Counter(x[1] for v in base.values() for x in v)

seen = {}; total = 0; per_prog = Counter(); byname_hits = Counter()
unknown = []   # νέα προϊόντα (feed-6, μόνο μέτρηση): άγνωστοι κωδικοί των εμπόρων μας, με τα ελάχιστα πεδία
cols = None
prog_rows = Counter()   # γραμμές feed ανά έμπορο — δείχνει ποιος λείπει ολόκληρος από τη Linkwise
# feed-21 (17/12): τι στέλνει κάθε έμπορος του καταλόγου σε κάθε στήλη (% γραμμών με τιμή· «0» μετράει ως κενό) + παραδείγματα
fill = defaultdict(Counter); samp = defaultdict(lambda: defaultdict(list))
SAMPLE = ['colour', 'custom', 'model_name', 'variations', 'size', 'times_bought', 'shipping', 'availability', 'discount', 'barcode', 'gtin', 'part_number']
for r in rows(FEED):
    if cols is None: cols = list(r.keys())
    prog_rows[prog(r)] += 1
    total += 1
    m = prog(r); per_prog[m] += 1
    if m in before:
        fc = fill[m]; fc['_n'] += 1
        for c, v in r.items():
            v = str(v).strip() if v is not None else ''
            if v in ('', '0', '0.00', '0,00'): continue
            fc[c] += 1
            if c in SAMPLE and len(samp[m][c]) < 2 and v[:60] not in samp[m][c]: samp[m][c].append(v[:60])
    key = (m, str(r.get('product_id', '')))
    if key in ours: seen[key] = r
    elif m in before:
        alt = byname.get((m, norm(r.get('product_name', ''))))
        if alt and alt not in seen: seen[alt] = r; byname_hits[m] += 1
        else:
            unknown.append((m, key[1], r.get('product_name', ''), r.get('category', ''), r.get('size', ''),
                            r.get('price', ''), r.get('in_stock', ''), bool(r.get('tracking_url')), bool(r.get('image_url')),
                            r.get('brand_name', ''), clean_feed(clean_rules(r.get('description') or ''))[:1500],   # 21/12 (R0): καθαρό κείμενο, όχι CSS · 1500 ώστε να φτάνουμε στις «Διαστάσεις:»
                             r.get('image_url', '') or '', facts(r.get('description')), r.get('tracking_url', '') or '',
                            *logi(r)))   # [14] διαθεσιμότητα · [15] μεταφορικά (v33.3)   # [12] στοιχεία περιγραφής · [13] link   # [11] φωτό: για τις σελίδες ελέγχου

# ενημέρωση
stats = defaultdict(Counter); changes = []
new = {}
for k, v in base.items():
    keep = []
    for x in v:
        key = (x[1], str(x[0])); r = seen.get(key); s = stats[x[1]]
        if r is None: s['λείπει'] += 1; keep.append(('missing', x)); continue
        instock = (r.get('in_stock') or 'Y').strip().upper() != 'N'
        p = num(r.get('price'))
        if not instock: s['εκτός αποθέματος'] += 1; keep.append(('oos', x)); continue
        if p is None or p <= 0 or not r.get('tracking_url') or not r.get('image_url'):
            s['ελλιπές'] += 1; keep.append(('incomplete', x)); continue
        y = list(x)
        if abs((y[7] or 0) - p) >= 0.01: s['αλλαγή τιμής'] += 1; changes.append((x[1], x[2], y[7], p))
        y[7] = p; y[8] = r['tracking_url']; y[9] = r['image_url']
        s['ενημερώθηκε'] += 1; keep.append(('ok', y))
    new[k] = keep

# πύλη ασφαλείας ανά έμπορο
held = set()
for m, n in before.items():
    ok = stats[m]['ενημερώθηκε'] + stats[m]['εκτός αποθέματος'] + stats[m]['ελλιπές']
    if n and ok / n < GATE: held.add(m)
final = {}
for k, items in new.items():
    old = base[k]
    out = [old[i] for i, (st, x) in enumerate(items) if old[i][1] in held]       # σε αναμονή: όπως χθες
    out += [x for st, x in items if st == 'ok' and x[1] not in held]             # οι υπόλοιποι: μόνο τα ενημερωμένα
    if out: final[k] = sorted(out, key=lambda p: p[7])

# Περιγραφές εμπόρου (v29.11): φρέσκες από το ίδιο feed για κάθε γνωστό προϊόν που βρέθηκε.
# Κλειδί = έμπορος|κωδικός του καταλόγου (και όταν ταίριαξε με όνομα). Η συγχώνευση με τις χθεσινές γίνεται στο update_descriptions.py.
descs = {f'{m}|{i}': clean_feed(r.get('description'))[:6000] for (m, i), r in seen.items()}
json.dump(descs, open(os.path.join(OUT, 'descriptions_feed.json'), 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True)
# Νέα προϊόντα — ΜΟΝΟ ΜΕΤΡΗΣΗ (feed-6, 14/12/2026). Τίποτα δεν μπαίνει στη μακέτα από εδώ.
# Υποψήφιο = άγνωστος κωδικός εμπόρου μας σε ΚΑΤΗΓΟΡΙΑ του feed όπου έχουμε ήδη τουλάχιστον 1 γνωστό προϊόν.
import gzip
known_cats = defaultdict(Counter)
for (m, i), r in seen.items(): known_cats[m][r.get('category', '')] += 1
DIM = re.compile(r'(?:Φ|Ø|ø)\s*\d+|\d+(?:[.,]\d+)?\s*[xXχΧ×*]\s*\d+')
# Log 369 (16/12): + κατηγορίες που ενέκρινε ο founder (pipeline/new/open_categories.json). Νέα κατηγορία ΠΟΤΕ αυτόματα.
_oc = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'new', 'open_categories.json')
OPEN_CATS = {m: v for m, v in json.load(open(_oc, encoding='utf-8')).items() if not m.startswith('_')} if os.path.exists(_oc) else {}
def opened(m, cat): return any(c in html.unescape(cat or '') for c in OPEN_CATS.get(m, []))
cand = [u for u in unknown if known_cats[u[0]][u[3]] > 0 or opened(u[0], u[3])]
# --- Νέα προϊόντα ΣΤΗ ΜΑΚΕΤΑ (feed-11, founder 15/12): βέβαια → μπαίνουν· αβέβαια → λίστα για τον founder ---
# Ενεργό μόνο με SXEDIO_NEW=1 (στο workflow). Κανόνες: new_products.py · δοκιμή: tests/test98.py (99,6%).
from new_products import classify, cheap_plastic, extras, norm as _nrm
_cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'new', 'confirmed_dims.json')
CONF = {k: v for k, v in json.load(open(_cf, encoding='utf-8')).items() if not k.startswith('_')} if os.path.exists(_cf) else {}
NEW_ON = os.environ.get('SXEDIO_NEW') == '1'
added = defaultdict(int); pending = []; have = {(x[1], str(x[0])) for v in final.values() for x in v}
for u in cand:
    if u[0] in held or (u[0], u[1]) in have: continue
    st, key, shape, w, d, h, why = classify(u[2], u[4], u[3], (u[12] if len(u) > 12 else '') + ' ' + u[10])
    p = num(u[5]); url = u[13] if len(u) > 13 else ''; img = u[11] if len(u) > 11 else ''
    if st == 'αβέβαιο' and f'{u[0]}|{u[1]}' in CONF: key, shape, w, d, h = CONF[f'{u[0]}|{u[1]}'][:5]; st = 'βέβαιο'   # επιβεβαίωση από site (16/12)
    if cheap_plastic(u[2], p, u[0]): st = 'εκτός'   # founder 16/12: φθηνές πλαστικές καρέκλες έξω
    complete = p and p > 0 and url and img and (u[6] or 'Y').strip().upper() != 'N'
    if st == 'αβέβαιο' and complete: pending.append([u[0], u[1], u[2], why, img, p])
    if st != 'βέβαιο' or not complete or not NEW_ON: continue
    final.setdefault(key, []).append([u[1], u[0], html.unescape(u[2]), shape, float(w), float(d), float(h), p, url, img, u[9] or '', 0, 0.0])
    have.add((u[0], u[1])); added[key] += 1
for k in final: final[k].sort(key=lambda q: q[7])
if len(cand) > 40000: cand = [u[:10] + (u[10][:150],) + u[11:] for u in cand]
else: cand = [u[:10] + (u[10][:600],) + u[11:] for u in cand]   # 21/12: οι κανόνες διαβάζουν 1500, το αρχείο κρατά 600 (μέγεθος repo)   # όριο μεγέθους αρχείου στο repo
newstat = defaultdict(Counter)
for u in unknown: newstat[u[0]]['άγνωστα'] += 1
for u in cand:
    s = newstat[u[0]]; s['σε κατηγορίες μας'] += 1
    full = num(u[5]) and num(u[5]) > 0 and u[7] and u[8] and (u[6] or 'Y').strip().upper() != 'N'
    if full: s['πλήρη'] += 1
    if full and (DIM.search(u[2]) or DIM.search(u[4] or '')): s['πλήρη + διαστάσεις τίτλου/size'] += 1
NEWDIR = os.environ.get('SXEDIO_NEWDIR') or os.path.join(OUT, 'new')
os.makedirs(NEWDIR, exist_ok=True)
with gzip.open(os.path.join(NEWDIR, 'candidates.json.gz'), 'wt', encoding='utf-8') as f:
    json.dump(sorted(cand), f, ensure_ascii=False)
json.dump(sorted(pending, key=lambda x: (x[0], x[3], x[2])), open(os.path.join(NEWDIR, 'uncertain.json'), 'w', encoding='utf-8'), ensure_ascii=False)
json.dump({m: dict(c.most_common()) for m, c in known_cats.items()}, open(os.path.join(NEWDIR, 'known_categories.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
json.dump(final, open(os.path.join(OUT, 'catalog_base.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# v33.3 · logistics.json: "έμπορος|κωδικός" → [διαθεσιμότητα, μεταφορικά € ή null], μόνο για προϊόντα του καταλόγου, μόνο από το feed
LOGI = {f'{m}|{i}': list(logi(r)) for (m, i), r in seen.items()}
for u in cand:
    if len(u) > 15: LOGI.setdefault(f'{u[0]}|{u[1]}', [u[14], u[15]])
LOGI = {k: v for k, v in LOGI.items() if tuple(k.split('|', 1)) in have and (v[0] or v[1])}
json.dump(LOGI, open(os.path.join(OUT, 'logistics.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
# v36 · extras.json (founder 21/12): "έμπορος|κωδικός" → {"kg": βάρος, "pack": [α, β, γ] συσκευασία} — ΜΟΝΟ ό,τι γράφει ο έμπορος, ποτέ ως διαστάσεις προϊόντος
EXTRA = {}
for (m, i), r in seen.items():
    e = extras(_nrm(clean_feed(clean_rules(r.get('description') or ''))))
    if e: EXTRA[f'{m}|{i}'] = e
for u in cand:
    if (u[0], u[1]) in have and f'{u[0]}|{u[1]}' not in EXTRA:
        e = extras(_nrm(u[10] or ''))
        if e: EXTRA[f'{u[0]}|{u[1]}'] = e
json.dump(EXTRA, open(os.path.join(OUT, 'extras.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
# v35 · feed_attrs.json: "έμπορος|κωδικός" → [colour, custom] ΑΥΤΟΥΣΙΑ από το feed (πηγή για το attributes.py: χρώμα από `colour`, υλικό από `custom`)
FATTR = {f'{m}|{i}': [str(r.get('colour') or '').strip()[:60], str(r.get('custom') or '').strip()[:80]] for (m, i), r in seen.items()}
FATTR = {k: v for k, v in FATTR.items() if v[0] or v[1]}
json.dump(FATTR, open(os.path.join(OUT, 'feed_attrs.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
after = Counter(x[1] for v in final.values() for x in v)

L = [f'# Αναφορά ανανέωσης καταλόγου · {time.strftime("%Y-%m-%d %H:%M")}', '',
     f'Feed: `{os.path.basename(FEED)}` · {total:,} γραμμές · {time.time()-t0:.0f}″', '',
     f'Στήλες feed ({len(cols or [])}): ' + ', '.join(f'`{c}`' for c in (cols or [])), '',
     'Έμποροι του καταλόγου που **λείπουν ολόκληροι** από το feed: ' + (', '.join(sorted(m for m in before if not prog_rows.get(m))) or '—'), '',
     f'Κατάλογος: **{sum(before.values()):,} → {sum(after.values()):,}** προϊόντα', '',
     '| Έμπορος | Πριν | Ενημερώθηκαν | Αλλαγή τιμής | Λείπουν | Εκτός αποθέματος | Ελλιπή | Μετά | Πύλη |',
     '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
for m in sorted(before, key=lambda m: -before[m]):
    s = stats[m]
    L.append(f'| {m} | {before[m]} | {s["ενημερώθηκε"]} | {s["αλλαγή τιμής"]} | {s["λείπει"]} | {s["εκτός αποθέματος"]} | {s["ελλιπές"]} | {after[m]} | {"⚠ κρατήθηκαν τα χθεσινά" if m in held else "✓"} |')
MS = [m for m in sorted(before, key=lambda m: -before[m]) if fill[m]['_n']]
L += ['', '#### Τι στέλνει κάθε έμπορος ανά στήλη του feed', '',
      '% των γραμμών του εμπόρου στο feed που έχουν τιμή («0» μετράει ως κενό). Πλήρης πίνακας: `pipeline/new/feed_columns.json`.', '',
      '| Στήλη | ' + ' | '.join(MS) + ' |', '| --- |' + ' --- |' * len(MS)]
for c in (cols or []):
    L.append(f'| `{c}` | ' + ' | '.join((f"{100 * fill[m][c] / fill[m]['_n']:.0f}%" if fill[m][c] else '—') for m in MS) + ' |')
L += ['', '#### Παραδείγματα τιμών ανά έμπορο', '', '| Στήλη | Έμπορος | Παραδείγματα |', '| --- | --- | --- |']
for c in SAMPLE[:6]:
    for m in MS:
        if samp[m][c]: L.append(f'| `{c}` | {m} | ' + ' · '.join('«' + x.replace('|', '/') + '»' for x in samp[m][c]) + ' |')
json.dump({m: {'rows': fill[m]['_n'], 'fill_pct': {c: round(100 * fill[m][c] / fill[m]['_n'], 1) for c in (cols or [])},
               'samples': {c: samp[m][c] for c in SAMPLE if samp[m][c]}} for m in MS},
          open(os.path.join(os.environ.get('SXEDIO_NEWDIR') or os.path.join(OUT, 'new'), 'feed_columns.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
L += ['', '#### Μεγαλύτερες αλλαγές τιμής', '', '| Έμπορος | Προϊόν | Πριν | Τώρα |', '| --- | --- | --- | --- |']
for m, nm, a, b in sorted(changes, key=lambda c: -abs(c[3] - (c[2] or 0)))[:15]:
    L.append(f'| {m} | {nm[:60]} | {a:.2f} | {b:.2f} |')
L += ['', '#### Νέα προϊόντα — μέτρηση (δεν μπαίνουν ακόμα στη μακέτα)', '',
      'Υποψήφια = άγνωστος κωδικός σε κατηγορία του feed όπου έχουμε ήδη προϊόντα του ίδιου εμπόρου.', '',
      '| Έμπορος | Άγνωστα | Σε κατηγορίες μας | Πλήρη | Πλήρη + διαστάσεις |', '| --- | --- | --- | --- | --- |']
for m in sorted(newstat, key=lambda m: -newstat[m]['σε κατηγορίες μας']):
    s = newstat[m]; L.append(f"| {m} | {s['άγνωστα']:,} | {s['σε κατηγορίες μας']:,} | {s['πλήρη']:,} | {s['πλήρη + διαστάσεις τίτλου/size']:,} |")
L += ['', f'**Νέα στη βάση σε αυτή την ανανέωση: {sum(added.values()):,}**' + ('' if NEW_ON else ' (ανενεργό — SXEDIO_NEW≠1)') + f' · αβέβαια σε αναμονή απόφασης: {len(pending):,} (`pipeline/new/uncertain.json`)', '']
for k, n in sorted(added.items(), key=lambda kv: -kv[1]): L.append(f'- {k}: +{n}')
L += ['', '#### Γραμμές feed ανά πρόγραμμα (top 15)', '', '| Πρόγραμμα | Γραμμές |', '| --- | --- |']
for m, n in per_prog.most_common(15): L.append(f'| {m} | {n:,} |')
ref = total if not held else int(os.environ.get('FEED_REF') or 0) or None   # αναφορά μόνο από πλήρη ανανέωση
json.dump({'updated': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'feed_rows': total, 'feed_rows_ref': ref, 'products_base': sum(after.values()),
           'held': sorted(held), 'by_name': dict(byname_hits)}, open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False)
open(os.path.join(OUT, 'report.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L[:20 + len(before)]))
