# Παραλλαγές χρώματος → μία κάρτα (Log 375, founder 16/12/2026).
# Ίδια ομάδα = ίδιος έμπορος + ίδιο σχήμα + ίδιος τίτλος χωρίς χρώμα/κωδικό + ίδια τεμάχια + ίδιες διαστάσεις + τιμή μέσα σε 15%, μέσα στο ίδιο κουτί.
# Έξοδος groups.json: {"groups": [["έμπορος|κωδικός", ...], ...]} — μόνο ομάδες ≥2, τα μέλη κατά αύξουσα τιμή. Μόνο ανάγνωση του catalog.json.
# Χρήση: python3 variants.py catalog.json groups.json
import json, re, sys, unicodedata, collections
cat = json.load(open(sys.argv[1], encoding='utf-8'))
def n(s): return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)).replace('ς', 'σ')
COL = (r'μαυρ\w*|λευκ\w*|ασπρ\w*|γκρι\w*|ανθρακι\w*|μπεζ|καφε\w*|κρεμ|πρασιν\w*|μπλε|γαλαζι\w*|κοκκιν\w*|κιτριν\w*|πορτοκαλι\w*|ροζ|μωβ|λαδι|'
       r'φυσικ\w*|ταουπε|σαμπανι|χρυσ\w*|ασημι\w*|καρυδι\w*|τικ|μελι|ανοιχτ\w*|σκουρ\w*|πολυχρωμ\w*|black|white|grey|gray|anthracite|beige|'
       r'brown|cream|green|blue|red|yellow|orange|pink|purple|olive|natural|taupe|champagne|gold|silver|walnut|oak|sand|ecru|ivory|mocha|'
       r'cappuccino|coral|mint|petrol|terracotta|marsala|light|dark|multi\w*|σχεδιο φυλλων|patchwork')
RX_COL = re.compile(r'\b(?:' + COL + r')\b')
def key(x):
    t = n(x[2])
    pcs = ' '.join(re.findall(r'(\d+)\s*(?:τεμ|τμχ|pcs|θεσ)', t))
    t = re.sub(r'\b[a-zα-ω]*\d[\w.,/-]*\b', ' ', t)
    t = RX_COL.sub(' ', t); t = re.sub(r'[-–/&+,()|]', ' ', t)
    t = ' '.join(w for w in t.split() if w not in ('και', 'με', 'σε', 'απο', 'χρωμα', 'αποχρωση', 'and', 'in'))
    return (x[1], x[3] == 'round', t, pcs, round(x[4]), round(x[5]), round(x[6]))  # v33.1: στρογγυλό ≠ τετράγωνο (founder 19/12)
groups = []; cards = 0; total = 0
for k, v in cat.items():
    g0 = collections.defaultdict(list)
    for x in v: g0[key(x)].append(x)
    total += len(v)
    for xs in g0.values():
        xs.sort(key=lambda x: x[7]); i = 0
        for j in range(1, len(xs) + 1):
            if j == len(xs) or xs[j][7] > xs[i][7] * 1.15:
                cards += 1
                if j - i >= 2: groups.append([f'{x[1]}|{x[0]}' for x in xs[i:j]])
                i = j
json.dump({'groups': groups}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'παραλλαγές: {total} προϊόντα → {cards} κάρτες · {len(groups)} ομάδες με ≥2 χρώματα')
