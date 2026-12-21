# Κατάλογος μακέτας από εξαγωγή Supabase `products` → catalog.json (ανά archetype_key, ταξινομημένο κατά τιμή)
import csv, json, re, sys, html
src = sys.argv[1]
# v21 · Ο κατάλογος κρατά ΟΛΑ τα αρχέτυπα της βάσης, όχι μόνο όσα ζωγραφίζει η μακέτα (founder 23/9):
# οι καρέκλες και τα σκαμπό μπαρ πωλούνται από την οθόνη προϊόντων χωρίς να είναι σύμβολα στην κάτοψη.
keys = None
out = {}
n = 0
# v21.2 · Επεκτεινόμενα: ο τίτλος κρατά και τα δύο μήκη («150+50x90» ή «160-240x90»). Ο parser της βάσης
# έπαιρνε λάθος νούμερο (π.χ. 90×50 αντί 150×90). Εδώ διορθώνεται: αποτύπωμα = ΚΛΕΙΣΤΟ, και κρατάμε το ΑΝΟΙΧΤΟ.
def extend_len(name):
    m = re.search(r'(\d{2,3})\s*\+\s*(\d{2,3})\s*[xX×]\s*(\d{2,3})', name)
    if m: return float(m.group(1)), float(m.group(1)) + float(m.group(2)), float(m.group(3))
    m = re.search(r'(\d{2,3})\s*[-–]\s*(\d{2,3})\s*[xX×]\s*(\d{2,3})', name)
    if m: return float(m.group(1)), float(m.group(2)), float(m.group(3))
    m = re.search(r'(\d{2,3})\s*[xX×]\s*(\d{2,3})\s*[-–]\s*(\d{2,3})', name)
    if m: return float(m.group(2)), float(m.group(3)), float(m.group(1))
    return None

# Γωνιακός: ο κανόνας διαλογής ένωσε πραγματικές γωνιακές συνθέσεις (~287×236) με ΜΕΜΟΝΩΜΕΝΑ γωνιακά
# κομμάτια modular (70–117, τετράγωνα). Χωρίζονται, αλλιώς κανένα εύρος δεν βγάζει νόημα.
def fix_key(k, name, a, b):
    if k == 'goniaki-synthesi':
        if re.search(r'τραπέζι|catering', name, re.I): return None
        if a < 150 and abs(a - b) <= 25: return 'module-gonias-kanapes'
    return k

# v29.6 · Δέχεται και έτοιμο catalog.json ως είσοδο (δεν υπάρχει πάντα εξαγωγή CSV).
rows_iter = [] if src.endswith('.json') else csv.DictReader(open(src, encoding='utf-8'), delimiter=';')
if src.endswith('.json'):
    for k, v in json.load(open(src, encoding='utf-8')).items():
        out[k] = [list(x[:13]) for x in v]; n += len(v)
for r in rows_iter:
    if r['active'] != 'true' or not r['archetype_key'] or r['dims_flag']: continue
    k = r['archetype_key']
    if keys is not None and k not in keys: continue
    f = lambda x: float(x) if x not in ('', None) else None
    w, d, dia = f(r['footprint_w']), f(r['footprint_d']), f(r['diameter'])
    if r['shape'] == 'round':
        dia = dia or w or d
        if not dia: continue
        w = d = dia
    if not w or not d: continue
    a, b = max(w, d), min(w, d)
    nm = html.unescape(r['name']).strip()
    open_cm = 0.0
    if k == 'trapezi-fagitoy-epekteinomeno':
        e = extend_len(nm)
        if e: a, open_cm, b = max(e[0], e[2]), e[1], min(e[0], e[2])
    k2 = fix_key(k, nm, a, b)
    if not k2: continue
    k = k2
    out.setdefault(k, []).append([r['product_id'], r['merchant'], nm, r['shape'], a, b,
        f(r['height']), float(r['price']), r['url_affiliate'], r['photo_url'], r['brand'] or '', int(float(r['set_seats'])) if r['set_seats'] else 0, open_cm])
    n += 1
# v29.6 · Σειρά: (1) buildCatalog.py <csv|catalog_base.json> γράφει catalog_base.json (χωρίς τύπους)
# (2) docs/build_typoi.py διαβάζει catalog_base.json → catalog_typoi.json (3) εδώ εφαρμόζονται οι τύποι.
if not src.endswith('catalog_base.json'):
    json.dump({k: sorted(v, key=lambda p: p[7]) for k, v in out.items()}, open('catalog_base.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
# v29.6 · ΤΥΠΟΙ (Logs 359–361): ο κατάλογος περνά από το docs/typoi/catalog_typoi.json
# (παράγεται από docs/build_typoi.py + overrides.json). Τα «Εκτός» φεύγουν· στα σετ το [11] = άτομα
# (τίτλος → περιγραφή → τεμάχια−1, αντικαθιστά το set_seats)· [13] = τύπος· [14] = fit_basis.
import os
TP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'typoi', 'catalog_typoi.json')
T = {(p['merchant'], str(p['id'])): p for p in json.load(open(TP, encoding='utf-8'))['products']}
import re, unicodedata
def _n(s): return ''.join(c for c in unicodedata.normalize('NFD', (s or '').lower()) if not unicodedata.combining(c)).replace('ς', 'σ')
BEACH = re.compile(r'παραλι|ακτινασ|θαλασσ|camping|κατασκην|φουσκωτ')
ACCESSORY = re.compile(r'^(?:vidaxl\s+)?(?:καλυμμ|καλυμα|ανταλλακτ|θηκ|πλατη για|πανι\b|καραβοπαν|υφασμα\w*\s+(?:για|ανταλλακτ)|κουκουλ|βαση για|μαξιλαρ\w*\s+(?:\S+\s+){0,4}(?:για|καθισματ|πλατ|καναπ|παλετ|καρεκλ|ξαπλωστρ|πολυθρον|σεζλ|παγκ)|ψαθα\s+καρεκλ)')   # 21/12 ίδιο με new_products · Log 371 · αξεσουάρ επίπλου έξω (founder 16/12)
from new_products import cheap_plastic
acc = 0
plast = 0
beach = 0
drop = miss = 0
for k in list(out):
    keep = []
    for x in out[k]:
        t = T.get((x[1], str(x[0])))
        if t is None: miss += 1; continue
        if t['group'] == 'Εκτός': drop += 1; continue
        if BEACH.search(_n(x[2])): drop += 1; beach += 1; continue   # Log 371 · παραλίας/camping/φουσκωτό έξω (founder 16/12)
        if ACCESSORY.match(_n(x[2])): drop += 1; acc += 1; continue
        if cheap_plastic(x[2], x[7], x[1]): drop += 1; plast += 1; continue   # founder 16/12: φθηνές πλαστικές καρέκλες έξω
        while len(x) < 13: x.append(0.0)
        if t['is_set']: x[11] = int(t['persons'] or 0)
        fl = t.get('filters') or {}
        flags = ('f' if fl.get('folding') else '') + ('d' if fl.get('director') else '') + ('e' if fl.get('extendable') else '') + ('h' if t.get('adjustable_height') else '')
        x[13:] = [t['type'], t.get('fit_basis') or '', flags]  # v29.8 · [15] χαρακτηριστικά: f πτυσσόμενο · d σκηνοθέτη · e επεκτεινόμενο · h ρυθμ. ύψος
        keep.append(x)
    if keep: out[k] = keep
    else: del out[k]
n -= drop + miss
print('τύποι: εκτός', drop, '(παραλίας', beach, '· αξεσουάρ', acc, '· πλαστικά', plast, ') · χωρίς τύπο', miss)
# v29.7 · ΠΑΛΕΤΑ ΑΠΟ ΤΥΠΟΥΣ (founder 13/12): κάθε προϊόν πάει στο κουτί του ΤΥΠΟΥ του, όχι του παλιού αρχετύπου.
# Καρέκλα (χωρίς μπράτσα) → τραπέζι · Πολυθρόνα (με μπράτσα) → καθιστικό. Τραπέζια/σετ τραπεζαρίας/κρεμαστά
# μένουν στα κουτιά χωρητικότητας (Για 2…8). Σετ → κουτί του κύριου κομματιού (Log 360).
TYPE_KEY = {'Καρέκλα': 'karekla-fagitoy', 'Πολυθρόνα': 'polythrona-chalarosis',
    'Σεζλόνγκ / ξαπλώστρα': 'xaplostra-lounge-seiras', 'Κρεμαστή': 'kremasti-polythrona-me-vasi',
    'Σκαμπό': 'skampo', 'Σκαμπό bar': 'skampo-mpar', 'Πουφ καθίσματος': 'poyf',
    'Καναπές': 'dithesios-kanapes', 'Γωνιακός καναπές': 'goniaki-synthesi',
    'Παγκάκι': 'pagkaki-me-plati-compact', 'Κούνια': 'kremasti-polythrona-me-vasi',   # founder 15/12: παγκάκι-κούνια = κούνια
   
    'Τραπεζάκι καθιστικού': 'trapezaki-salonioy', 'Βοηθητικό/πλαϊνό': 'voithitiko-trapezaki-plaino',
    'Τραπέζι μπαρ': 'trapezi-mpar-psilo', 'Κονσόλα': 'konsola', 'Μπαούλο': 'mpaoylo-kathisma',
    'Ντουλάπι χαμηλό': 'ntoylapi-chamilo', 'Ντουλάπα ψηλή': 'mpaoylo-ntoylapi-psilo',
    'Σετ καθιστικού': 'dithesios-kanapes', 'Σετ για 2 με τραπεζάκι': 'polythrona-chalarosis'}
# v29.9 · ΣΕΤ ΜΟΝΟ ΜΕ ΓΝΩΣΤΑ ΚΑΘΙΣΜΑΤΑ (founder 13/12, δρόμος 1): docs/typoi/set_seats.json (docs/set_seats_extract.py).
# Σετ τραπεζαρίας με διάσταση καθίσματος → [16] = [πλάτος, βάθος] καθίσματος· αν ο κατάλογος έχει την πολυθρόνα
# ως τραπέζι (37 σετ), μπαίνει το τραπέζι της περιγραφής. Όλα τα άλλα σετ (χωρίς κάθισμα, «για 2», καθιστικού) ΔΕΝ μπαίνουν.
SS = json.load(open(os.path.join(os.path.dirname(TP), 'set_seats.json'), encoding='utf-8'))
sets_in = sets_out = 0
for k in list(out):
    keep = []
    for x in out[k]:
        if x[13] in ('Σετ τραπεζαρίας', 'Σετ για 2 με τραπεζάκι', 'Σετ καθιστικού'):
            e = SS.get(f"{x[1]}|{x[0]}")
            if x[13] != 'Σετ τραπεζαρίας': sets_out += 1; continue
            # founder 15/12: σετ τραπεζαρίας ΚΑΙ χωρίς γνωστά καθίσματα → τραπέζι + τυπικές καρέκλες (60 cm/άτομο, ζώνη 75) — αντικαθιστά το Log 363
            if not e or not e.get('seat'): sets_in += 1; keep.append(x); continue
            if e.get('cat_table_ok') is False and e.get('table'):
                x[4], x[5] = max(e['table']['w'], e['table']['d']), min(e['table']['w'], e['table']['d'])
            while len(x) < 16: x.append('')
            x[16:] = [[e['seat']['w'], e['seat']['d']]]
            sets_in += 1
        keep.append(x)
    out[k] = keep
print('σετ στη μακέτα:', sets_in, '· εκτός (χωρίς γνωστά καθίσματα ή όχι τραπεζαρίας):', sets_out)
moved = 0
re_out = {}
for k, v in out.items():
    for x in v:
        k2 = TYPE_KEY.get(x[13], k)
        if x[13] == 'Σετ τραπεζαρίας' and x[11]:   # Log 370 · τα άτομα του σετ από τις καρέκλες, όχι από το μήκος (founder 16/12)
            n_ = int(x[11]); k2 = ('trapezi-fagitoy-2-theseon-bistro' if n_ <= 2 else 'trapezi-fagitoy-4-theseon' if n_ <= 4 else 'trapezi-fagitoy-6-theseon' if n_ <= 6 else 'trapezi-fagitoy-8-theseon')
        moved += k2 != k
        re_out.setdefault(k2, []).append(x)
out = re_out
print('παλέτα από τύπους: μετακινήθηκαν', moved)
# v32.2 · ΚΑΝΑΠΕΣ ΧΩΡΙΣ ΜΟΝΑΔΕΣ ΚΑΙ ΧΩΡΙΣ ΛΑΘΟΣ ΔΙΑΣΤΑΣΕΙΣ (founder 18/12, 05b #73).
# Το κουτί «Καναπές» είχε (α) μονάδες modular μίας θέσης (Μονάδα καναπέ, Χωρίς μπράτσα, Μεσαίος, Σειρά καναπέ N-θέσια
# με διάσταση ενός κομματιού ~62 cm) και (β) καναπέδες VidaXL με διάσταση ενός καθίσματος από το feed (Διθέσιος 63,5×63,5,
# Τριθέσιος 70×70). Και τα δύο έκαναν τη μακέτα να προσφέρει «καναπέ» για 1 άτομο. Βγαίνουν από τη μακέτα· οι μονάδες
# θα ξαναμπούν όταν υπάρξει σύνθεση από κομμάτια. Κάτω όριο: μακριά πλευρά ≥ 100 cm.
SOFA_MOD = re.compile(r'μοναδα|αρμονικ|χωρισ μπρατσα|μεσαιο|σειρα καναπε|τμημα καναπε|γωνιακο τεμαχιο|module')
SOFA_MIN = 100
if 'dithesios-kanapes' in out:
    v = out['dithesios-kanapes']; m_ = [x for x in v if SOFA_MOD.search(_n(x[2]))]
    small = [x for x in v if not SOFA_MOD.search(_n(x[2])) and max(x[4], x[5]) < SOFA_MIN]
    out['dithesios-kanapes'] = [x for x in v if not SOFA_MOD.search(_n(x[2])) and max(x[4], x[5]) >= SOFA_MIN]
    # καναπές «σε σχήμα L» = γωνιακή σύνθεση (Log 352), όχι ίσιος καναπές
    L_ = [x for x in out['dithesios-kanapes'] if re.search(r'σχημα l\b|γωνιακ', _n(x[2]))]
    if L_:
        out['dithesios-kanapes'] = [x for x in out['dithesios-kanapes'] if x not in L_]
        out.setdefault('goniaki-synthesi', []).extend(L_); print('καναπές σε σχήμα L → γωνιακός:', len(L_))
    print('καναπές: εκτός μονάδες', len(m_), '· κάτω από', SOFA_MIN, 'cm', len(small), '· μένουν', len(out['dithesios-kanapes']))
for k in out: out[k].sort(key=lambda p: p[7])
json.dump(out, open('catalog.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

# v21.2 · Τα εύρη μεγεθών ΒΓΑΙΝΟΥΝ ΑΠΟ ΤΟΝ ΚΑΤΑΛΟΓΟ (p5–p95) αντί να γράφονται στο χέρι.
def rng(vals, lo=.05, hi=.95):
    v = sorted(vals); q = lambda f: v[min(len(v) - 1, int(len(v) * f))]
    return [round(q(lo) / 5) * 5, round(q(hi) / 5) * 5]
ranges = {}
for k, v in out.items():
    for shp in ('rect', 'round'):
        rows = [x for x in v if (x[3] == 'round') == (shp == 'round')]
        if len(rows) < 3: continue
        w, d = rng([x[4] for x in rows]), rng([x[5] for x in rows])
        if shp == 'round': d = w
        ranges.setdefault(k, {})[shp] = {'w': w, 'd': d, 'n': len(rows)}
# Τυπική προέκταση (διάμεσος «ανοιχτό − κλειστό») για όσα αρχέτυπα ανοίγουν
for k, v in out.items():
    ex = sorted(x[12] - x[4] for x in v if len(x) > 12 and x[12])
    if len(ex) >= 3: ranges.setdefault(k, {})['ext'] = round(ex[len(ex) // 2] / 5) * 5
json.dump(ranges, open('ranges.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(sum(len(v) for v in out.values()), 'προϊόντα σε', len(out), 'αρχέτυπα · ranges.json για', len(ranges))

# v25 · ΤΑ ΜΕΓΕΘΗ ΤΗΣ ΜΑΚΕΤΑΣ ΒΓΑΙΝΟΥΝ ΑΠΟ ΠΡΑΓΜΑΤΙΚΑ ΠΡΟΪΟΝΤΑ (founder 24/9).
# Τα εύρη p5–p95 επέτρεπαν συνδυασμούς που δεν υπάρχουν στην αγορά (οβάλ τραπέζι για 4 στα 120×55:
# 1 προϊόν στα 637). Εδώ κρατάμε τα ΖΕΥΓΗ που όντως πουλιούνται, με το πλήθος τους.
# Στρογγυλοποίηση ΠΡΟΣ ΤΑ ΠΑΝΩ: το σύμβολο είναι ΟΡΙΟ, άρα ο κάδος πρέπει να χωράει το προϊόν.
# Με στρογγυλοποίηση στο κοντινότερο, ένας καναπές 110x51 έμπαινε στον κάδο 110x50 και μετά «δεν χωρούσε».
import math
def b5(v): return int(math.ceil(v / 5.0) * 5)
sizes = {}
for k, v in out.items():
    rect, rnd = {}, {}
    for x in v:
        if x[3] == 'round': rnd[b5(x[4])] = rnd.get(b5(x[4]), 0) + 1
        else:
            key = (b5(max(x[4], x[5])), b5(min(x[4], x[5])))
            rect[key] = rect.get(key, 0) + 1
    def pick(d, keep=14):
        items = sorted(d.items(), key=lambda kv: -kv[1])
        strong = [i for i in items if i[1] >= 2][:keep]
        return strong if len(strong) >= 3 else items[:max(3, keep // 3)]
    e = {}
    # v28 · ΚΑΔΟΙ ΑΝΑ ΟΙΚΟΓΕΝΕΙΑ ΣΧΗΜΑΤΟΣ (founder 26/9).
    # Σε αρχέτυπα με επιλογή τετράγωνο/ορθογώνιο (π.χ. τραπέζι 6θ/8θ θέσεων), το τετράγωνο
    # είναι σπάνιο στην αγορά (π.χ. 9/403 για 6θ, 4/257 για 8θ). Ένα ενιαίο top-14 βγάζει
    # ΜΗΔΕΝ τετράγωνους κάδους — ο χρήστης διαλέγει «τετράγωνο» και ο μεγεθολόγος δεν έχει
    # τίποτα να προτείνει. Άρα: δύο ξεχωριστοί «κάδοι πλήθους» (τετράγωνο vs ορθογώνιο),
    # ο καθένας με δικό του pick() — έτσι η σπάνια οικογένεια κρατά τουλάχιστον τα δικά της
    # πραγματικά μεγέθη αντί να σβήνεται από την πολυπληθέστερη.
    rect_sq = {kk: vv for kk, vv in rect.items() if abs(kk[0] - kk[1]) <= 5}
    rect_el = {kk: vv for kk, vv in rect.items() if abs(kk[0] - kk[1]) > 5}
    r = pick(rect_sq) + pick(rect_el) if (rect_sq or rect_el) else []
    if r: e['rect'] = [[a, b, n] for (a, b), n in sorted(r, key=lambda kv: kv[0][0] * kv[0][1])]
    o = pick(rnd)
    if o: e['round'] = [[a, n] for a, n in sorted(o)]
    if e: sizes[k] = e
json.dump(sizes, open('sizes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('sizes.json:', len(sizes), 'αρχέτυπα ·',
      sum(len(x.get('rect', [])) + len(x.get('round', [])) for x in sizes.values()), 'μεγέθη')
