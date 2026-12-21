# Νέα προϊόντα: φίλτρο 2 (εξωτερικός χώρος) + 4 (διαστάσεις) + 5 (κουτί) — από τίτλο, size, κατηγορία feed.
# Επιστρέφει (status, key, shape, w, d, h, reason). status: 'βέβαιο' | 'αβέβαιο' | 'δεν ταιριάζει' | 'εκτός'
import re, html, unicodedata
def norm(s):
    s = unicodedata.normalize('NFD', html.unescape(s or '').lower())
    return ''.join(c for c in s if not unicodedata.combining(c)).replace('ς', 'σ')
OUT = re.compile(r'κηπ|εξωτερικ|outdoor|garden|βεραντ|μπαλκον|patio|terrace|παραλι')
INDOOR = re.compile(r'σαλονιου|κρεβατοκαμαρ|κουζιν|γραφει|μπανιου|παιδικ|βελουδ|chenille|μπουκλε')
NUMRX = r'(\d{1,3}(?:[.,]\d{1,2})?)'
LAB = r'(?:(?<![a-wyzα-φψω])([μπβυyh])\s*)?'   # 16/12: ετικέτα πριν τον αριθμό «Μ62xΠ190xΥ35» · «55,5x58xΥ83» (Υ = ύψος)
TRI = re.compile(r'(?:(φ|ø|ο)\s*)?' + LAB + NUMRX + r'\s*(?:cm|εκ\.?)?\s*[xχ×*]\s*' + LAB + NUMRX + r'(?:\s*(?:cm|εκ\.?)?\s*[xχ×*]\s*' + LAB + NUMRX + r')?')
DIAM = re.compile(r'(?:(?<![a-zα-ω])φ|ø|διαμ\w*)\s*' + NUMRX + r'(?:\s*(?:cm|εκ\.?)?\s*[xχ×*]\s*' + NUMRX + r')?')
f = lambda s: float(s.replace(',', '.'))
def dims(t):
    """Τριάδες από κανονικοποιημένο κείμενο → λίστα (w, d, h, round)."""
    t = re.sub(r'(\d)\s*χ\s*(\d)', r'\1x\2', t)
    out = []
    for m in DIAM.finditer(t):
        d = f(m.group(1)); h = f(m.group(2)) if m.group(2) else None
        out.append((d, d, h, True))
    if out: return out
    for m in TRI.finditer(t):
        if m.group(7) is None: continue
        v = [(m.group(2), f(m.group(3))), (m.group(4), f(m.group(5))), (m.group(6), f(m.group(7)))]
        hs = [x for l, x in v if l in ('υ', 'y', 'h')]
        if len(hs) > 1: continue
        if hs: a, b = [x for l, x in v if l not in ('υ', 'y', 'h')]; c = hs[0]   # ετικέτα ύψους: ύψος ό,τι λέει Υ, όποια κι αν είναι η σειρά
        else: a, b, c = v[0][1], v[1][1], v[2][1]
        out.append((max(a, b), min(a, b), c, False))
    return out

# --- Δεύτερη ευκαιρία (15/12/2026): τρέχουν ΜΟΝΟ όταν dims(τίτλος) και dims(size) δεν βρήκαν τίποτα ---
HLAB = re.compile(NUMRX + r'\s*(?:cm|εκ\.?)?\s*\(\s*([whld])\s*\)')
def dims_hlabel(t):
    """Ετικέτα ΜΕΤΑ τον αριθμό: «75(w) x 120(l) x 75(h)» ή στρογγυλό «76 x 75(h)» (Katoikein)."""
    if re.search(r'\d\s*/\s*\d+\s*\(\s*h', t): return []          # εύρος ύψους «48/84(h)» → όχι
    seq = re.search(r'(' + NUMRX + r'\s*(?:cm|εκ\.?)?\s*(?:\(\s*[whld]\s*\))?\s*[x×*]\s*){1,2}' + NUMRX + r'\s*(?:cm|εκ\.?)?\s*(?:\(\s*[whld]\s*\))?', t)
    if not seq: return []
    nums = re.findall(NUMRX + r'\s*(?:cm|εκ\.?)?\s*(?:\(\s*([whld])\s*\))?', seq.group(0))
    vals = [(f(n), lab) for n, lab in nums]
    hs = [v for v, lab in vals if lab == 'h']
    if len(hs) != 1: return []
    h = hs[0]; rest = [v for v, lab in vals if lab != 'h']
    if len(rest) == 2: return [(max(rest), min(rest), h, False)]
    if len(rest) == 1 and re.search(r'στρογγυλ', t): return [(rest[0], rest[0], h, True)]
    return []
PACK = re.compile(r'συσκευασια\s*[:/]|διαστασεισ\s+συσκευασ|συσκευασια\s+(?:κουτα|νταν)|\bνταν[αα]\s*\d')
def cut_pack(t): return PACK.split(t)[0]
LBL = {'w': r'(?:πλατοσ|μηκοσ)', 'd': r'βαθοσ', 'h': r'υψοσ', 'o': r'διαμετροσ'}
def dims_labeled(info):
    """Ετικέτες στην περιγραφή: «Πλάτος : 58 cm Βάθος : 58cm Ύψος : 89cm» · «Διάμετρος : 76cm Ύψος : 75cm»."""
    info = cut_pack(info)   # ποτέ διαστάσεις κούτας (21/12: μόνο σε «ΣΥΣΚΕΥΑΣΙΑ:», όχι σε «στη συσκευασία περιλαμβάνονται»)
    g = {k: [f(x) for x in re.findall(rx + r'\s*(?:\(\w+\))?\s*[:：]?\s*' + NUMRX + r'\s*(?:cm|εκ)', info)] for k, rx in LBL.items()}
    if len(g['h']) != 1: return []
    h = g['h'][0]
    if len(g['o']) == 1 and not g['w'] and not g['d']: return [(g['o'][0], g['o'][0], h, True)]
    fp = g['w'] + g['d']
    if len(fp) == 2 and not g['o']: return [(max(fp), min(fp), h, False)]
    return []
# v36 · ΔΙΑΣΤΑΣΕΙΣ ΑΠΟ ΤΗΝ ΠΕΡΙΓΡΑΦΗ (founder 21/12, night review R5). Μορφές που βρέθηκαν ανά έμπορο:
#   Katoikein   «ΔΙΑΣΤΑΣΕΙΣ:50Χ60Χ82εκ» · «Διαστάσεις Είδους 74X190X31» · «56(W) x 62(D) x 89(H)cm» · «Φάρδος : 57cm Βάθος : 59cm Ύψος : 90cm» · «Φ60Χ71εκ»
#   designdrops «Μ:58εκ Π:59εκ Υ:46-87εκ» · «Μήκος: 53 cm, Πλάτος: 58 cm, Ύψος: 44-83 cm» · «Διάμετρος:60cm Υ:75cm» · «1 πολυθρόνα 165x65x112εκ»
#   La Redoute  «Π150 x Υ104 x Β64 εκ.»
# Ύψος σε εύρος («45-82», «40/98») → το μεγαλύτερο (κάθισμα–πλάτη, ξαπλωμένη–όρθια, χαμηλό–ψηλό). Ποτέ μετά από «ΣΥΣΚΕΥΑΣΙΑ:».
_R = NUMRX + r'(?:\s*[-/]\s*' + NUMRX + r')?'
def _mx(a, b): return max(f(a), f(b)) if b else f(a)
def _mn(a, b): return min(f(a), f(b)) if b else f(a)
DLAB = [('a', r'(?:μηκοσ|μ|m)'), ('b', r'(?:πλατοσ|φαρδοσ|π)'), ('c', r'βαθοσ'), ('h', r'(?:υψοσ|υ|y)'), ('o', r'(?:διαμετροσ|φ)')]
DLABRX = re.compile(r'(?<![a-zα-ω])(' + '|'.join(rx for _, rx in DLAB) + r')\s*:\s*' + _R + r'\s*(?:cm|εκ)')
def dims_desc(info):
    """Διαστάσεις ενός προϊόντος από την περιγραφή (κανονικοποιημένο κείμενο) → [(w, d, h, round)] ή []."""
    t = cut_pack(info)
    t = re.sub(r'(\d)\s*χ\s*(\d)', r'\1x\2', t)
    t = re.sub(r'(εκ|cm)(?=[μπυ]\s*:)', r'\1 ', t)
    m = re.search(NUMRX + r'\s*\(\s*[lwd]\s*\)\s*[x×*]\s*' + NUMRX + r'\s*\(\s*[lwd]\s*\)\s*[x×*]\s*' + _R + r'\s*\(\s*h\s*\)', t)
    if m:
        a, b, h = f(m.group(1)), f(m.group(2)), _mx(m.group(3), m.group(4)); return [(max(a, b), min(a, b), h, False)]
    pairs = []   # ετικέτες «Μ: Π: Υ:» / «Φάρδος : Βάθος : Ύψος :» — η πρώτη ομάδα που έχει ύψος + αποτύπωμα
    for m in DLABRX.finditer(t):
        lab = next(k for k, rx in DLAB if re.fullmatch(rx, m.group(1)))
        if pairs and m.start() - pairs[-1][3] > 40: 
            if any(p[0] == 'h' for p in pairs): break
            pairs = []
        pairs.append((lab, m.group(2), m.group(3), m.end()))
    g = {}
    for lab, a, b, _ in pairs: g.setdefault(lab, (a, b))
    if 'h' in g:
        h = _mx(*g['h'])
        if 'o' in g and not ({'a', 'b', 'c'} & set(g)): return [(f(g['o'][0]), f(g['o'][0]), h, True)]
        fp = [(_mn(*g[k]) if k == 'a' else f(g[k][0])) for k in ('a', 'b', 'c') if k in g]   # επεκτεινόμενο «Μ:120-160» → κλειστό
        if len(fp) == 2: return [(max(fp), min(fp), h, False)]
    m = re.search(r'διαστασ\w*(?:\s+(?:ειδουσ|τραπεζιου|πολυθρονασ|καρεκλασ|ξαπλωστρασ))?\s*[:/]*\s*(?:1\s+[α-ω]+\s*:?\s*)?((?:φ\s*)?[μπβυ]?\s*' + NUMRX + r'[^0-9]{0,6}[x×*]\s*[μπβυ]?\s*' + NUMRX + r'(?:[^0-9]{0,6}[x×*]\s*[μπβυ]?\s*' + _R + r')?\s*(?:\(\s*h\s*\))?\s*(?:cm|εκ))', t)
    if m:
        seg = m.group(1); rng = re.search(NUMRX + r'\s*[-/]\s*' + NUMRX + r'\s*(?:\(\s*h\s*\))?\s*(?:cm|εκ)\s*$', seg)
        d = dims(seg)
        if d and rng and not d[0][3]: d = [(d[0][0], d[0][1], max(f(rng.group(1)), f(rng.group(2))), False)]
        if d and d[0][2]: return d[:1]
    return []
def extras(info):
    """Βάρος (kg) και διαστάσεις συσκευασίας — αποθηκεύονται χωριστά, ΠΟΤΕ ως διαστάσεις προϊόντος (founder 21/12)."""
    t = re.sub(r'(\d)\s*χ\s*(\d)', r'\1x\2', info or '')
    out = {}
    m = re.search(r'βαροσ(?:\s+\w+){0,2}\s*[:/]*\s*' + NUMRX + r'\s*(?:kg|κιλ)', t)
    if m and f(m.group(1)) > 0: out['kg'] = f(m.group(1))
    m = re.search(r'(?:συσκευασ\w*)[^0-9]{0,40}?(?:\d+\s*(?:τμχ|τεμ\w*)\s*[/ ]\s*)?' + NUMRX + r'\s*[x×*]\s*' + NUMRX + r'\s*[x×*]\s*' + NUMRX, t)
    if m: out['pack'] = [f(m.group(i)) for i in (1, 2, 3)]
    return out
def set_table_desc(info):
    """Τραπέζι σετ από την περιγραφή (R7, founder 21/12) → (w, d, h, round) ή None."""
    t = re.sub(r'(\d)\s*χ\s*(\d)', r'\1x\2', cut_pack(info))
    for rx, kind in [(r'τραπεζ\w*\s*:\s*(?:μηκοσ|μ|m)\s*:\s*' + _R + r'\s*cm,?\s*(?:πλατοσ|π)\s*:\s*' + NUMRX + r'\s*cm,?\s*(?:υψοσ|υ)\s*:\s*' + NUMRX, 'mpy'),
                     (r'τραπεζ\w*\s*:\s*(?:διαμετροσ|φ)\s*:?\s*' + NUMRX + r'\s*cm,?\s*(?:υψοσ|υ)\s*:\s*' + NUMRX, 'fy'),
                     (r'τραπεζ\w*\s*:\s*φ\s*' + NUMRX + r'\s*x\s*υ\s*' + NUMRX, 'fy'),
                     (r'τραπεζι\s*:\s*πλατοσ\s*:\s*' + NUMRX + r'\s*εκατοστα\s*υψοσ\s*:\s*' + NUMRX + r'\s*εκατοστα\s*>?\s*βαθοσ\s*:\s*' + NUMRX, 'pyb'),
                     (r'διασταση\s+τραπεζιου\s*:\s*' + NUMRX + r'\s*x\s*' + NUMRX + r'\s*x\s*' + NUMRX, 'abh')]:
        m = re.search(rx, t)
        if not m: continue
        g = m.groups()
        if kind == 'mpy': a = _mn(g[0], g[1]); b = f(g[2]); return (max(a, b), min(a, b), f(g[3]), False)
        if kind == 'fy': return (f(g[0]), f(g[0]), f(g[1]), True)
        if kind == 'pyb': a, b = f(g[0]), f(g[2]); return (max(a, b), min(a, b), f(g[1]), False)
        a, b = f(g[0]), f(g[1]); return (max(a, b), min(a, b), f(g[2]), False)
    i = re.search(r'τραπεζ(?!αρι)', t)
    if not i: return None
    m = re.search(r'διαστασ?η?\w*\s*:?\s*(φ)?\s*' + NUMRX + r'\s*(?:\(\s*[wl]\s*\))?\s*x\s*' + NUMRX + r'\s*(?:\(\s*[wl]\s*\))?(?:\s*x\s*' + NUMRX + r')?\s*(\(\s*h\s*\))?\s*(?:cm|εκ)', t[i.start():])
    if not m: return None
    fi, a, b, c, hl = m.groups()
    if c: a, b = f(a), f(b); return (max(a, b), min(a, b), f(c), False)
    sub = t[i.start():]
    if fi or (hl and re.search(r'στρογγυλ', sub[max(0, m.start() - 60):m.start()])): return (f(a), f(a), f(b), True)   # founder 21/12: «Στρογγυλό Τραπέζι … 108 x 77(H)» = Φ108
    return None
ACCESSORY = re.compile(r'^(?:vidaxl\s+)?(?:καλυμμ|καλυμα|ανταλλακτ|θηκ|πλατη για|πανι\b|καραβοπαν|υφασμα\w*\s+(?:για|ανταλλακτ)|κουκουλ|βαση για|μαξιλαρ\w*\s+(?:\S+\s+){0,4}(?:για|καθισματ|πλατ|καναπ|παλετ|καρεκλ|ξαπλωστρ|πολυθρον|σεζλ|παγκ)|ψαθα\s+καρεκλ)')   # 21/12 «Μαξιλάρι Light Blue 2Χ1 Για…», «Ψάθα Καρέκλας» · ίδιο και στο buildCatalog.py για τα υπάρχοντα
TYPES = [  # (όνομα, regex τίτλου)
    ('set', r'\bσετ\b|\bset\b|σαλονι κηπου|\d\s*(?:τεμ|τμχ|tmx)|\bμε\s+\d\s*(?:πολυθρον|καρεκλ)|καρεκλ\w*\s+(?:κηπου\s+)?με\s+τραπεζι'),
    ('table', r'(?<!επι)τραπεζ'),   # 21/12: «επιτραπέζιο» = συσκευή, όχι τραπέζι (R1)
    ('console', r'κονσολ'), ('chair', r'καρεκλ'), ('armchair', r'πολυθρον'),
    ('stool', r'σκαμπ'), ('pouf', r'πουφ'), ('lounger', r'ξαπλωστρ|σεζλον?γκ|ανακλιντρ'),
    ('sofa', r'καναπ|διθεσι|τριθεσι'), ('bench', r'παγκακ|παγκοσ|\bπαγκ'), ('swing', r'κουνι'),
    ('storage', r'μπαουλ|κουτι αποθηκ|κιβωτ\w* αποθηκ|ντουλαπ|ραφιερ'),
]
NOTOURS = re.compile(r'μαξιλαρ|καλυμμ|καλυμα|ομπρελ|τεντ|περγκολ|κιοσκ|γλαστρ|ζαρντιν|φωτιστ|λαμπ|χαλι|ψησταρ|σπιρτ|ανταλλακτ|βαση ομπρελ|θερμαστ|πισιν|σκιαστ|δοχει|φυτ')
LOUNGE_SET = re.compile(r'καναπ|σαλονι|καθιστικ|ξαπλ|σεζλ|γωνιακ|lounge|sofa|διθεσι|τριθεσι|τραπεζακι|υποποδι|παγκ')
def set_table(t, size, info):
    """Σετ τραπεζαρίας (founder 15/12): το τραπέζι από τίτλο, αλλιώς από `size` μόνο αν μοιάζει τραπέζι. None = αβέβαιο."""
    tb = [x for x in dims(t) + dims_hlabel(t) if x[2] and 68 <= x[2] <= 78 and x[0] >= 55]   # 21/12: + «160(W) x 90(L) x 74(H)cm»
    if tb: return max(tb, key=lambda x: x[0] * x[1])
    if [x for x in dims(t) if x[2] and x[2] < 60]: return 'low'
    sz = [x for x in dims(norm(size)) if x[2] and 68 <= x[2] <= 78 and (x[0] >= 75 or (abs(x[0] - x[1]) <= 2 and x[0] >= 55))]
    return sz[0] if sz else None
PER_ITEM_PRICE = {'designdrops'}   # founder 21/12: «Σετ N τμχ» στο designdrops — η τιμή του feed είναι ΑΝΑ ΤΕΜΑΧΙΟ (καλάθι = N × τιμή)
def cheap_plastic(name, price, merchant=''):
    """Φθηνή πλαστική καρέκλα (founder 16/12): πλαστικό ή σκέτο ABS, χωρίς άλλο υλικό, < €20 το κομμάτι. Ισχύει για νέα ΚΑΙ υπάρχοντα."""
    t = norm(name)
    if not re.search(r'καρεκλ|πολυθρον|σκαμπ', t) or re.search(r'μεταλλ|ατσαλ|αλουμιν|alu|ρατταν|rattan|ξυλ|σχοιν', t): return False
    if not (re.search(r'πλαστικ', t) or re.search(r'\babs\b|\bpp\b|pp-uv', t)): return False   # 21/12: + PP
    m = re.search(r'(\d{1,2})\s*(?:τεμ|τμχ)', t); n = int(m.group(1)) if m and merchant not in PER_ITEM_PRICE else 1
    return bool(price) and price / max(n, 1) < 20
def classify(name, size='', category='', info=''):
    t, c, info = norm(name), norm(category), norm(info)
    t = re.sub(r'(\d)\s*\+\s*\(\s*\d+\s*\)', r'\1', t)   # 21/12: επεκτεινόμενο «120+(40)Χ80Χ74» → κλειστό 120
    if not (OUT.search(c) or OUT.search(t)): return ('εκτός', None, None, None, None, None, 'όχι εξωτερικός χώρος')
    if re.search(r'παραλι|ακτινασ|θαλασσ|camping|κατασκην|φουσκωτ', t):   # founder 16/12
        return ('εκτός', None, None, None, None, None, 'παραλίας / camping')
    if ACCESSORY.match(t):   # 16/12 · αξεσουάρ επίπλου (κάλυμμα, ανταλλακτικό πανί, καραβόπανο…) — Log 371
        return ('δεν ταιριάζει', None, None, None, None, None, 'αξεσουάρ επίπλου')
    if INDOOR.search(t) and not OUT.search(t): return ('εκτός', None, None, None, None, None, 'εσωτερικού')
    if NOTOURS.search(t) and not re.search(r'τραπεζ|καρεκλ|πολυθρον|καναπ|ξαπλωστρ|παγκ|μπαουλ', t):
        return ('δεν ταιριάζει', None, None, None, None, None, 'αξεσουάρ/σκίαση/φυτά')
    if re.search(r'κρεμαστ\w*\s+(?:φωλι|πολυθρον|καρεκλ|αιωρ)', t): t = t + ' πολυθρονα κρεμαστη'; t = re.sub(r'διθεσι\w*|καναπ\w*|καρεκλ\w*', '', t)   # κρεμαστή καρέκλα = κούνια (founder 16/12)
    if re.search(r'sectional|μεσαιοσ καναπ|μισοσ καναπ|γωνιακοσ καναπ\w* (?:κηπου )?(?:με|απο)|τμημα καναπ|module|modular|μεσαιο κομματι', t + ' ' + c):   # 21/12: + «Modular - Μεσαίο Κομμάτι»
        return ('εκτός', None, None, None, None, None, 'κομμάτι modular καναπέ')
    # πακέτο καρεκλών/πολυθρονών: ο τίτλος ΞΕΚΙΝΑ με Καρέκλες/Πολυθρόνες και δεν λέει σετ/με τραπέζι/bistro = καθίσματα (founder 15/12)
    # 21/12 (R4): + «Πολυθρόνα … (Σετ 2 Τεμάχια)», «Σετ 2 καρέκλες κήπου…», «Καρέκλα Bistro … 2 ΤΕΜ» — σετ N ΚΑΘΙΣΜΑΤΩΝ χωρίς τραπέζι = καθίσματα
    pack = re.search(r'\d\s*(?:τεμ|τμχ)', t) or re.search(r'^σετ\s*(?:των\s*)?\d{1,2}\s+(?:\w+\s+){0,2}(?:καρεκλ|πολυθρον)', t)
    if pack and re.search(r'^(?:vidaxl\s+)?(?:σετ\s*(?:των\s*)?\d{1,2}\s+)?(?:\w+\s+){0,3}(?:καρεκλ|πολυθρον)', t) and not re.search(r'με\s+τραπεζι|(?<!επι)τραπεζ(?!αρι)|bistro set|σετ bistro|σετ μπιστρο|\bσαλονι|καναπ|σκαμπ', t):
        t = re.sub(r'\(?\s*σετ\s*(?:των\s*)?\d{1,2}\s*(?:τεμαχια|τεμ\w*|τμχ)?\.?\s*\)?', ' ', t)
        t = re.sub(r'\d\s*(?:τεμ\w*|τμχ)\.?', ' ', t); t = re.sub(r'τραπεζαρι\w*', 'φαγητου', t); t = re.sub(r'\bbistro\b|μπιστρο', ' ', t)
    if re.search(r'δεντρ', t) and re.search(r'παγκ', t): return ('εκτός', None, None, None, None, None, 'παγκάκι δέντρου (κήπος)')   # founder 16/12
    if re.search(r'στεγαστρ|κιοσκ|περγκολ|αψιδ', t):   # με στέγαστρο = κήπος/ανοιχτή βεράντα, όχι μπαλκόνι (founder 15/12)
        return ('εκτός', None, None, None, None, None, 'με στέγαστρο (κήπος)')
    hits = [n for n, rx in TYPES if re.search(rx, t)]
    if not hits and re.search(r'σκηνοθ', t): hits = ['armchair']   # «TORINO … ΣΚΗΝΟΘΕΤΗ» χωρίς λέξη καρέκλα/πολυθρόνα (15/12)
    if not hits: return ('δεν ταιριάζει', None, None, None, None, None, 'κανένας τύπος')
    if 'console' in hits: hits = ['console']   # «Τραπέζι Κονσόλα» = κονσόλα (Log 374)
    if 'swing' in hits: hits = [h for h in hits if h not in ('bench', 'sofa', 'armchair', 'chair')]   # κούνια (και παγκάκι-κούνια) = κούνια
    # founder 16/12: παγκάκι με άτομα στον τίτλο · πουφ-σκαμπό → πουφ (κύριο κουτί) · «καρέκλα/πολυθρόνα τραπεζαρίας» = κάθισμα, όχι τραπέζι
    if 'bench' in hits and 'sofa' in hits and re.search(r'παγκ', t): hits = [h for h in hits if h != 'sofa']
    if 'bench' in hits and 'table' in hits and re.search(r'^(?:vidaxl\s+)?(?:\w+\s+)?παγκ\w*.*\bμε\s+(?:ενσωματ\w*\s+)?τραπεζ', t): hits = [h for h in hits if h != 'table']   # παγκάκι με τραπεζάκι = παγκάκι (founder 16/12)
    if 'stool' in hits and 'pouf' in hits: hits = [h for h in hits if h != 'stool']
    # 21/12: δύο τύποι που λύνει η πρώτη λέξη — «Τραπεζάκι … Ξαπλώστρας» = τραπεζάκι · «Ξαπλώστρα … Με Τραπέζι» / «Ξαπλώστρα-Πολυθρόνα» = ξαπλώστρα · «Πολυθρόνα - Σκαμπώ» = πολυθρόνα
    if 'lounger' in hits and 'table' in hits: hits = [h for h in hits if h != ('lounger' if re.match(r'(?:\w+\s+){0,2}τραπεζ', t) else 'table')]
    if 'lounger' in hits and 'armchair' in hits and re.match(r'(?:\w+\s+)?ξαπλωστρ', t): hits = [h for h in hits if h != 'armchair']
    if 'armchair' in hits and 'stool' in hits and re.match(r'(?:\w+\s+)?πολυθρον', t): hits = [h for h in hits if h != 'stool']
    pouf_pos = 'pouf' in hits and any(h in hits for h in ('armchair', 'sofa', 'lounger'))   # 21/12: «Πολυθρόνα Πούφ», «Πουφ Διθέσιο» → κατά τη θέση του σώματος
    if pouf_pos: hits = ['pouf']
    if hits[0] != 'set' and 'table' in hits and re.search(r'(?:καρεκλ|πολυθρον)\w*\s+(?:\w+\s+)?τραπεζαρι', t) and not re.search(r'τραπεζι(?!\w)|τραπεζια|τραπεζακι', t):
        hits = [h for h in hits if h != 'table']
    is_set = hits[0] == 'set'
    core = [h for h in hits if h != 'set']
    kom = info.split('|')[0] if info.startswith('κομματια') else ''
    if is_set and not core and not re.search(r'καρεκλ|πολυθρον|ραπεζ|καναπ|σκαμπ|ξαπλ|σαλονι|σεζλ|πουφ|παγκ|καθιστικ|κηπου|βεραντ|μπαλκον|εξωτερικ|bistro|μπιστρο|dining|garden|lounge|sofa|chair|table|patio', t + ' ' + kom):
        return ('δεν ταιριάζει', None, None, None, None, None, 'κανένας τύπος')   # 21/12 (R2): «Σετ/Nτμχ» χωρίς καμία λέξη επίπλου (LED, αποτρίχωση, λάστιχα…)
    if is_set:   # κανόνες σετ (founder 15/12): μόνο τραπεζαρίες, με τυπικές καρέκλες όπου δεν ξέρουμε τα καθίσματα
        if re.search(r'μπυρ', t): return ('εκτός', None, None, None, None, None, 'σετ μπύρας')
        if LOUNGE_SET.search(t) or 'sofa' in c or re.search(r'καναπ|γωνιακ|τραπεζακι|σεζλ|ξαπλ|υποποδι|παγκ|σαλον', info):
            return ('εκτός', None, None, None, None, None, 'σετ καθιστικού (αργότερα)')
        if not re.search(r'τραπεζ|bistro|μπιστρο|dining', t + ' ' + c): return ('αβέβαιο', None, None, None, None, None, 'σετ: δεν φαίνεται τραπέζι')
        if info and not re.search(r'καρεκλ|πολυθρον|σκαμπ', t + ' ' + info) and not re.search(r'^τραπεζαρια\b.*σετ\s*\d\s*τεμ', t): return ('αβέβαιο', None, None, None, None, None, 'σετ: η περιγραφή δεν αναφέρει καρέκλες')
        tb = set_table(t, size, info)
        if not tb or tb == 'low':   # 21/12 (R7): το τραπέζι από την περιγραφή («Τραπέζι: Μήκος… Ύψος…», «Τραπέζι κήπου X Διαστάσεις: Φ60x70cm»)
            td = set_table_desc(info)
            if td and td[2] < 60: tb = 'low'
            elif td and 66 <= td[2] <= 80 and td[0] >= 55: tb = td
        if tb == 'low': return ('εκτός', None, None, None, None, None, 'σετ καθιστικού (χαμηλό τραπέζι)')
        if not tb: return ('αβέβαιο', None, None, None, None, None, 'σετ: χωρίς διάσταση τραπεζιού')
        w, d, h, rnd = tb
        sm = re.search(r'(\d{1,2})\s*(?:θεσε|ατομ)', t) or re.search(r'\bμε\s+(\d{1,2})\s+(?:\w+\s+)?(?:πολυθρον|καρεκλ|σκαμπ)', t); nm = re.search(r'(\d{1,2})\s*(?:τεμ|τμχ)', t)
        seats = int(sm.group(1)) if sm else (int(nm.group(1)) - 1 if nm else None)   # founder 16/12: τα άτομα από τις καρέκλες, όχι από το μήκος
        if seats and 2 <= seats <= 12:
            key = ('trapezi-fagitoy-2-theseon-bistro' if seats <= 2 else 'trapezi-fagitoy-4-theseon' if seats <= 4
                   else 'trapezi-fagitoy-6-theseon' if seats <= 6 else 'trapezi-fagitoy-8-theseon')
            return ('βέβαιο', key, 'set', w, d, h, 'σετ τραπεζαρίας')
        if w <= 70: key = 'trapezi-fagitoy-2-theseon-bistro'
        elif w <= 132: key = 'trapezi-fagitoy-4-theseon'
        elif w <= 171: key = 'trapezi-fagitoy-6-theseon'
        else: key = 'trapezi-fagitoy-8-theseon'
        return ('βέβαιο', key, 'set', w, d, h, 'σετ τραπεζαρίας')
    if not is_set and len(set(core) - {'storage'} if 'bench' in core else set(core)) > 1:
        return ('αβέβαιο', None, None, None, None, None, 'δύο τύποι: ' + '+'.join(core[:2]))
    ds = dims(t)
    if not ds and not is_set:   # 21/12 · μορφές τίτλου: «150 x 85 72(h)cm» · «D. 80 H.110cm»
        m = re.search(NUMRX + r'\s*x\s*' + NUMRX + r'\s+' + NUMRX + r'\s*\(\s*h\s*\)', t) or re.search(r'\bd\.\s*' + NUMRX + r'()\s*h\.\s*' + NUMRX, t)
        if m and m.group(2): a, b = f(m.group(1)), f(m.group(2)); ds = [(max(a, b), min(a, b), f(m.group(3)), False)]
        elif m: ds = [(f(m.group(1)), f(m.group(1)), f(m.group(3)), True)]
    if not ds and not is_set and re.search(r'στρογγυλ', t):   # founder 21/12 (R9): «Τραπέζι Στρογγυλό … 90x75cm» = Φ90 × Υ75
        m = re.search(r'(?<![\d.,])' + NUMRX + r'\s*x\s*' + NUMRX + r'\s*(?:cm|εκ)', t)
        if m and 66 <= f(m.group(2)) <= 78: ds = [(f(m.group(1)), f(m.group(1)), f(m.group(2)), True)]
    if not ds and not is_set: ds = dims(norm(size))   # μονό κομμάτι: το `size` συμφωνεί με τον τίτλο στο 97,8% (VidaXL, 15/12)
    if not ds and not is_set: ds = dims_hlabel(t) or dims_labeled(info) or dims_desc(info)   # δεύτερη ευκαιρία (15/12) · 21/12: + μορφές περιγραφής ανά έμπορο (R5)
    if not ds:   # στα σετ το `size` είναι ΕΝΑ κομμάτι (π.χ. η καρέκλα) — όχι το τραπέζι
        if is_set: return ('εκτός', None, None, None, None, None, 'σετ χωρίς διαστάσεις τραπεζιού/καθισμάτων (κανόνας 13/12)')
        return ('αβέβαιο', None, None, None, None, None, 'χωρίς διαστάσεις')
    typ = core[0] if core else 'table'
    shape = 'set' if is_set else ('folding' if re.search(r'πτυσσ', t) else ('round' if ds[0][3] or re.search(r'στρογγυλ', t) else 'rect'))
    w, d, h, rnd = ds[0]
    if is_set:
        tab = [x for x in ds if x[2] and 70 <= x[2] <= 78] or [x for x in ds if x[2] and 36 <= x[2] <= 52]
        if not tab: return ('εκτός', None, None, None, None, None, 'σετ χωρίς διαστάσεις τραπεζιού/καθισμάτων (κανόνας 13/12)')
        w, d, h, rnd = max(tab, key=lambda x: x[0] * x[1]); typ = 'table'   # το τραπέζι = η μεγαλύτερη επιφάνεια σε ύψος τραπεζιού
    if h is None and not is_set and rnd:   # 21/12: «Φ60/H74cm», «Φ60cm H.70cm», «Φ153/Η74» — ύψος γραμμένο στον τίτλο
        m = re.search(r'(?<![a-zα-ω])(?:h|η|υ)\.?\s*:?\s*' + NUMRX + r'\s*(?:cm|εκ)', t)
        if m: h = f(m.group(1))
    if h is None and not is_set and dims_labeled(info): w, d, h, rnd = dims_labeled(info)[0]   # founder 16/12: ύψος μόνο αν η περιγραφή το γράφει ρητά (Πλάτος/Βάθος/Ύψος)
    if h is None and not is_set and dims_desc(info): w, d, h, rnd = dims_desc(info)[0]   # 21/12 (R5)
    if h is None: return ('αβέβαιο', None, None, None, None, None, 'χωρίς ύψος')
    if h < 25 or w > 400: return ('εκτός', None, None, None, None, None, 'ύποπτη διάσταση (διπλωμένο/μέτρα)')   # founder 16/12: έξω
    if not rnd and d < 20 and typ not in ('table', 'console', 'storage'): return ('αβέβαιο', None, None, None, None, None, 'ύποπτη διάσταση (βάθος < 20)')   # 21/12: «Π:5εκ»
    if typ == 'swing' and re.search(r'βαση[σς]?\s*:|διαστασεισ\s*:?\s*βασησ|βαση υψοσ', info): return ('αβέβαιο', None, None, None, None, None, 'κούνια: φωλιά και βάση χωριστά')   # 21/12: ποιο αποτύπωμα;
    key = None
    if typ == 'table':
        if re.search(r'βοηθητικ', t) and h < 68: key = 'voithitiko-trapezaki-plaino'   # founder 16/12: «βοηθητικό» στον τίτλο
        elif re.search(r'επεκτειν', t):
            key = 'trapezi-fagitoy-epekteinomeno'
            cm_ = re.search(NUMRX + r'\s*(?:\+\s*\d+(?:[.,]\d+)?\s*=\s*|/\s*)' + NUMRX, t)   # «160+60=220» · «160/200» → κλειστό 160 (16/12)
            if cm_ and f(cm_.group(1)) < f(cm_.group(2)) and abs(f(cm_.group(2)) - w) < 1: w = max(f(cm_.group(1)), d); d = min(f(cm_.group(1)), d)
        elif h >= 90: key = 'trapezi-mpar-psilo'
        elif h > 55 and d <= 45 and w >= 80 and not re.search(r'κρεμαστ', t): key = 'konsola'   # στενό: κονσόλα ή ντουλάπι (κρίνει το build_typoi)
        elif h <= 55: key = 'voithitiko-trapezaki-plaino' if w <= 50 else 'trapezaki-salonioy'
        elif w <= 70: key = 'trapezi-fagitoy-2-theseon-bistro'
        elif w <= 132: key = 'trapezi-fagitoy-4-theseon'
        elif w <= 171: key = 'trapezi-fagitoy-6-theseon'
        else: key = 'trapezi-fagitoy-8-theseon'
    elif typ == 'console': key = 'konsola'   # κονσόλα = οργάνωση/έκθεση, όχι ντουλάπα (Log 374)
    elif typ == 'chair': key = 'polythrona-skinotheti' if re.search(r'σκηνοθ', t) else 'karekla-fagitoy'
    elif typ == 'armchair':
        key = 'kremasti-polythrona-me-vasi' if re.search(r'κρεμαστ', t) else ('polythrona-skinotheti' if re.search(r'σκηνοθ', t) else 'karekla-fagitoy' if re.search(r'τραπεζαρι', t) else 'polythrona-chalarosis')   # πολυθρόνα τραπεζαρίας = καρέκλα φαγητού (16/12)
        if key == 'polythrona-chalarosis' and w >= 130: key = 'xaplostra-lounge-seiras'   # «Πολυθρόνα Dec 148×57×89» = σεζλόνγκ (founder 16/12)
    elif typ == 'stool': key = 'skampo-mpar' if (h >= 70 or re.search(r'μπαρ|bar', t)) else 'skampo'
    elif typ == 'pouf' and pouf_pos:   # founder 21/12: «Πολυθρόνα Πούφ» κ.λπ. κατά τη θέση του σώματος
        key = 'xaplostra-lounge-seiras' if (w >= 120 or re.search(r'διθεσι', t)) else ('polythrona-chalarosis' if w >= 90 else 'poyf')
    elif typ == 'pouf': key = 'poyf'
    elif typ == 'lounger': key = 'xaplostra-lounge-seiras'
    elif typ == 'sofa' and (d >= 110 or re.search(r'σχημα\s*l\b|l-shape', t)) and not re.search(r'υποποδι', t):
        key = 'goniaki-synthesi'   # καναπές με βάθος ≥110 = σχήμα Γ (founder 15/12, «Καναπές 5 θέσεων 231×173»)
    elif typ == 'sofa' and re.search(r'γωνιακ', info) and not re.search(r'γωνιακ|διθεσ|τριθεσ|\d\s*θεσ', t):   # founder 16/12: ο τίτλος αποφασίζει
        return ('αβέβαιο', None, None, None, None, None, 'καναπές: η περιγραφή λέει γωνιακός')
    elif typ == 'sofa': key = ('module-gonias-kanapes' if w < 120 else 'goniaki-synthesi') if re.search(r'γωνιακ', t) else ('trithesios-kanapes' if re.search(r'τριθεσ|[3-9]\s*θεσ', t) else 'dithesios-kanapes')
    elif typ == 'swing': key = 'kremasti-polythrona-me-vasi'   # κουτί «Κούνια» (founder 15/12)
    elif typ == 'bench':
        key = 'pagkaki-ptyssomeno' if re.search(r'πτυσσ', t) else ('pagkos-choris-plati' if re.search(r'χωρισ πλατη|σκαμπ', t) else 'pagkaki-me-plati-compact')
    elif typ == 'storage':   # Log 374: ο τίτλος αποφασίζει (κονσόλα/ραφιέρα = οργάνωση), το ύψος μόνο χαμηλή/ψηλή ντουλάπα
        if re.search(r'μπαουλ|κουτι', t) or h < 70: key = 'mpaoylo-kathisma'
        elif re.search(r'ραφιερ', t) and not re.search(r'ντουλαπ', t): key = 'konsola'
        else: key = 'mpaoylo-ntoylapi-psilo' if h >= 120 else 'ntoylapi-chamilo'
    if key == 'xaplostra-lounge-seiras' and ((pouf_pos and h > w) or (h > 140 and not re.search(r'οροφ|τεντ|στεγ|κουνι', t))):   # founder 21/12: «315(H)», Duojoy «Ύψος 160» > μήκος → έλεγχος, όχι κατάλογος
        return ('αβέβαιο', None, None, None, None, None, 'ύποπτο ύψος ξαπλώστρας')
    return ('βέβαιο', key, shape, w, d, h, typ)
