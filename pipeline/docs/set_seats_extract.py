# Διαστάσεις ΚΑΘΙΣΜΑΤΩΝ των σετ από τίτλο + περιγραφή feed (founder 13/12, δρόμος 1). Μόνο κανόνες, χωρίς AI.
# Είσοδοι: typoi/catalog_typoi.json · product_descriptions.json   Έξοδος: typoi/set_seats.json + typoi/set_seats_report.md
import json, re, html, collections, os
H = os.path.dirname(os.path.abspath(__file__))
P = [p for p in json.load(open(f'{H}/typoi/catalog_typoi.json', encoding='utf-8'))['products'] if p['group'] != 'Εκτός' and p['is_set']]
R = json.load(open(f'{H}/product_descriptions.json', encoding='utf-8'))
CAT = {(x[1], str(x[0])): (x[4], x[5]) for v in json.load(open(f'{H}/../code/catalog_base.json', encoding='utf-8')).values() for x in v}
def text(r):
    if not r: return ''
    s = r if isinstance(r, str) else ' '.join(str(v) for v in (r.values() if isinstance(r, dict) else r))
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s)).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', s)
N = r'(\d{2,3}(?:[.,]\d+)?)'
X = r'\s*(?:x|X|×|χ|Χ|\*)\s*'
TRI = re.compile(r'(Φ\s*)?' + N + X + N + r'(?:' + X + N + r')?\s*(?:cm|εκ)?', re.I)
SEATW = re.compile(r'καρεκλ|πολυθρον|καθισμ|σκαμπ|καναπ|ξαπλωστρ|πολυθρόν|καρέκλ|κάθισμ|καναπέ|σκαμπό|chair', re.I)
TABW = re.compile(r'τραπ[εέ]ζ|τραπεζάκ|table', re.I)
PACK = re.compile(r'συσκευασ|κουτ[ιί]|package|packag', re.I)
def f(v): return float(v.replace(',', '.'))
def triples(s):
    out = []
    for m in TRI.finditer(s):
        a, b = f(m.group(2)), f(m.group(3)); c = f(m.group(4)) if m.group(4) else None
        ctx = s[max(0, m.start() - 70):m.start()]
        if m.group(1): out.append({'d': (a, a, b), 'ctx': ctx, 'raw': m.group(0), 'round': True}); continue  # Φ60x70 = στρογγυλό Φ60, ύψος 70
        out.append({'d': (a, b, c), 'ctx': ctx, 'raw': m.group(0)})
    # «Μήκος: 55 cm, Πλάτος: 72 cm, Ύψος: 91» (με ή χωρίς Βάθος)
    # και σύντομα: «Μ:55cm Π:72cm Υ:91cm» · «Μ:58εκΠ:77εκ Υ:94»
    for m in re.finditer(r'(?<![Α-Ωα-ωA-Za-z])(?:Μήκος|Πλάτος|Μ)\s*:\s*' + N + r'[^0-9]{0,25}?(?:Πλάτος|Βάθος|Μήκος|Π|Β)\s*:\s*' + N + r'(?:[^0-9]{0,25}?(?:Ύψος|Υ|Y)\s*:\s*' + N + ')?|(?:Μήκος|Πλάτος)\s+' + N + r'[^0-9]{0,25}?(?:Πλάτος|Βάθος|Μήκος)\s+' + N + r'(?:[^0-9]{0,25}?Ύψος\s+' + N + ')?', s):
        g = [x for x in m.groups() if x is not None]
        if len(g) < 2: continue
        out.append({'d': (f(g[0]), f(g[1]), f(g[2]) if len(g) > 2 else None), 'ctx': s[max(0, m.start() - 70):m.start()], 'raw': m.group(0)})
    return out
res, rep = {}, collections.Counter()
for p in P:
    tw, td = CAT.get((p['merchant'], str(p['id'])), (0, 0))  # τραπέζι όπως το ξέρει σήμερα η μακέτα
    sofa = p['type'] == 'Σετ καθιστικού'
    for skip_cat in (True, False):  # 2ο πέρασμα: όταν ο κατάλογος έχει την ΠΟΛΥΘΡΟΝΑ στη θέση του τραπεζιού
      seat = table = None
      for src, s in [('title', p['name']), ('desc', text(R.get(p['key'])))]:
          for t in triples(s):
              a, b, c = t['d']
              if PACK.search(t['ctx'][-35:]): continue
              big, small = max(a, b), min(a, b)
              near = t['ctx'][-45:]
              named_seat = bool(SEATW.search(near)) and not TABW.search(t['ctx'][-25:])
              tableish = t.get('round') or (TABW.search(t['ctx'][-30:]) and not named_seat) or (c is not None and 35 <= c <= 80 and big >= 60 and not named_seat and big > 80)
              if tableish and table is None and big >= 40:
                  table = {'w': big, 'd': small, 'h': c, 'round': bool(t.get('round')), 'raw': t['raw'].strip(), 'src': src}
                  continue
              if skip_cat and abs(big - max(tw, td)) <= 2 and abs(small - min(tw, td)) <= 2 and not named_seat: continue  # το τραπέζι του καταλόγου
              if not (35 <= small <= 100 and 35 <= big <= (250 if sofa else 110)): continue
              if c is not None and not (55 <= c <= 120): continue
              if p['type'] == 'Σετ τραπεζαρίας' and c is not None and small >= 65 and c <= 76: continue  # τετράγωνο χαμηλό = τραπέζι, όχι καρέκλα (π.χ. 70x70x70)
              cand = {'w': small, 'd': big, 'h': c, 'src': src, 'raw': t['raw'].strip(), 'named': named_seat}
              if seat is None or (named_seat and not seat['named']): seat = cand
      cat_ok = None
      if table:
          cat_ok = abs(table['w'] - max(tw, td)) <= 3 and abs(table['d'] - min(tw, td)) <= 3
      if seat or cat_ok is not False: break
    res[p['key']] = {'seat': seat, 'table': table, 'cat_table': [tw, td], 'cat_table_ok': cat_ok}
    rep[(p['type'], 'κάθισμα ✓' if seat else 'κάθισμα ✗', 'τραπέζι περιγραφής: ' + ('—' if cat_ok is None else 'ίδιο με κατάλογο' if cat_ok else 'ΔΙΑΦΕΡΕΙ'))] += 1
json.dump(res, open(f'{H}/typoi/set_seats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for k, v in sorted(rep.items()): print(v, k)
