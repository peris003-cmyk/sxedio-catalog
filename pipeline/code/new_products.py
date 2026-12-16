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
LBL = {'w': r'(?:πλατοσ|μηκοσ)', 'd': r'βαθοσ', 'h': r'υψοσ', 'o': r'διαμετροσ'}
def dims_labeled(info):
    """Ετικέτες στην περιγραφή: «Πλάτος : 58 cm Βάθος : 58cm Ύψος : 89cm» · «Διάμετρος : 76cm Ύψος : 75cm»."""
    if re.search(r'συσκευασ', info): info = re.split(r'συσκευασ', info)[0]   # ποτέ διαστάσεις κούτας
    g = {k: [f(x) for x in re.findall(rx + r'\s*(?:\(\w+\))?\s*[:：]?\s*' + NUMRX + r'\s*(?:cm|εκ)', info)] for k, rx in LBL.items()}
    if len(g['h']) != 1: return []
    h = g['h'][0]
    if len(g['o']) == 1 and not g['w'] and not g['d']: return [(g['o'][0], g['o'][0], h, True)]
    fp = g['w'] + g['d']
    if len(fp) == 2 and not g['o']: return [(max(fp), min(fp), h, False)]
    return []
ACCESSORY = re.compile(r'^(?:vidaxl\s+)?(?:καλυμμ|καλυμα|ανταλλακτ|θηκ|πλατη για|πανι\b|καραβοπαν|υφασμα\w*\s+(?:για|ανταλλακτ)|κουκουλ|βαση για|μαξιλαρ\w*\s+(?:για|καθισματ|πλατ|καναπ|παλετ|καρεκλ|ξαπλωστρ|πολυθρον|σεζλ|παγκ))')   # ίδιο και στο buildCatalog.py για τα υπάρχοντα
TYPES = [  # (όνομα, regex τίτλου)
    ('set', r'\bσετ\b|\bset\b|σαλονι κηπου|\d\s*(?:τεμ|τμχ|tmx)|\bμε\s+\d\s*(?:πολυθρον|καρεκλ)|καρεκλ\w*\s+(?:κηπου\s+)?με\s+τραπεζι'),
    ('table', r'τραπεζ'), ('console', r'κονσολ'), ('chair', r'καρεκλ'), ('armchair', r'πολυθρον'),
    ('stool', r'σκαμπ'), ('pouf', r'πουφ'), ('lounger', r'ξαπλωστρ|σεζλον?γκ|ανακλιντρ'),
    ('sofa', r'καναπ|διθεσι|τριθεσι'), ('bench', r'παγκακ|παγκοσ|\bπαγκ'), ('swing', r'κουνι'),
    ('storage', r'μπαουλ|κουτι αποθηκ|κιβωτ\w* αποθηκ|ντουλαπ|ραφιερ'),
]
NOTOURS = re.compile(r'μαξιλαρ|καλυμμ|καλυμα|ομπρελ|τεντ|περγκολ|κιοσκ|γλαστρ|ζαρντιν|φωτιστ|λαμπ|χαλι|ψησταρ|σπιρτ|ανταλλακτ|βαση ομπρελ|θερμαστ|πισιν|σκιαστ|δοχει|φυτ')
LOUNGE_SET = re.compile(r'καναπ|σαλονι|καθιστικ|ξαπλ|σεζλ|γωνιακ|lounge|sofa|διθεσι|τριθεσι|τραπεζακι|υποποδι|παγκ')
def set_table(t, size, info):
    """Σετ τραπεζαρίας (founder 15/12): το τραπέζι από τίτλο, αλλιώς από `size` μόνο αν μοιάζει τραπέζι. None = αβέβαιο."""
    tb = [x for x in dims(t) if x[2] and 68 <= x[2] <= 78 and x[0] >= 55]
    if tb: return max(tb, key=lambda x: x[0] * x[1])
    if [x for x in dims(t) if x[2] and x[2] < 60]: return 'low'
    sz = [x for x in dims(norm(size)) if x[2] and 68 <= x[2] <= 78 and (x[0] >= 75 or (abs(x[0] - x[1]) <= 2 and x[0] >= 55))]
    return sz[0] if sz else None
def cheap_plastic(name, price):
    """Φθηνή πλαστική καρέκλα (founder 16/12): πλαστικό ή σκέτο ABS, χωρίς άλλο υλικό, < €20 το κομμάτι. Ισχύει για νέα ΚΑΙ υπάρχοντα."""
    t = norm(name)
    if not re.search(r'καρεκλ|πολυθρον|σκαμπ', t) or re.search(r'μεταλλ|ατσαλ|αλουμιν|alu|ρατταν|rattan|ξυλ|σχοιν', t): return False
    if not (re.search(r'πλαστικ', t) or re.search(r'\babs\b', t)): return False
    m = re.search(r'(\d{1,2})\s*(?:τεμ|τμχ)', t); n = int(m.group(1)) if m else 1
    return bool(price) and price / max(n, 1) < 20
def classify(name, size='', category='', info=''):
    t, c, info = norm(name), norm(category), norm(info)
    if not (OUT.search(c) or OUT.search(t)): return ('εκτός', None, None, None, None, None, 'όχι εξωτερικός χώρος')
    if re.search(r'παραλι|ακτινασ|θαλασσ|camping|κατασκην|φουσκωτ', t):   # founder 16/12
        return ('εκτός', None, None, None, None, None, 'παραλίας / camping')
    if ACCESSORY.match(t):   # 16/12 · αξεσουάρ επίπλου (κάλυμμα, ανταλλακτικό πανί, καραβόπανο…) — Log 371
        return ('δεν ταιριάζει', None, None, None, None, None, 'αξεσουάρ επίπλου')
    if INDOOR.search(t) and not OUT.search(t): return ('εκτός', None, None, None, None, None, 'εσωτερικού')
    if NOTOURS.search(t) and not re.search(r'τραπεζ|καρεκλ|πολυθρον|καναπ|ξαπλωστρ|παγκ|μπαουλ', t):
        return ('δεν ταιριάζει', None, None, None, None, None, 'αξεσουάρ/σκίαση/φυτά')
    if re.search(r'κρεμαστ\w*\s+(?:φωλι|πολυθρον|καρεκλ|αιωρ)', t): t = t + ' πολυθρονα κρεμαστη'; t = re.sub(r'διθεσι\w*|καναπ\w*|καρεκλ\w*', '', t)   # κρεμαστή καρέκλα = κούνια (founder 16/12)
    if re.search(r'sectional|μεσαιοσ καναπ|μισοσ καναπ|γωνιακοσ καναπ\w* (?:κηπου )?(?:με|απο)|τμημα καναπ|module', t + ' ' + c):
        return ('εκτός', None, None, None, None, None, 'κομμάτι modular καναπέ')
    # πακέτο καρεκλών/πολυθρονών: ο τίτλος ΞΕΚΙΝΑ με Καρέκλες/Πολυθρόνες και δεν λέει σετ/με τραπέζι/bistro = καθίσματα (founder 15/12)
    if re.search(r'^(?:vidaxl\s+)?(?:\w+\s+){0,2}(?:καρεκλ|πολυθρον)', t) and not re.search(r'\bσετ\b|με\s+τραπεζι|bistro|μπιστρο', t) and re.search(r'\d\s*(?:τεμ|τμχ)', t):
        t = re.sub(r'\d\s*(?:τεμ\w*|τμχ)\.?', ' ', t); t = re.sub(r'τραπεζαρι\w*', 'φαγητου', t)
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
    if hits[0] != 'set' and 'table' in hits and re.search(r'(?:καρεκλ|πολυθρον)\w*\s+(?:\w+\s+)?τραπεζαρι', t) and not re.search(r'τραπεζι(?!\w)|τραπεζια|τραπεζακι', t):
        hits = [h for h in hits if h != 'table']
    is_set = hits[0] == 'set'
    core = [h for h in hits if h != 'set']
    if is_set:   # κανόνες σετ (founder 15/12): μόνο τραπεζαρίες, με τυπικές καρέκλες όπου δεν ξέρουμε τα καθίσματα
        if re.search(r'μπυρ', t): return ('εκτός', None, None, None, None, None, 'σετ μπύρας')
        if LOUNGE_SET.search(t) or 'sofa' in c or re.search(r'καναπ|γωνιακ|τραπεζακι|σεζλ|ξαπλ|υποποδι|παγκ|σαλον', info):
            return ('εκτός', None, None, None, None, None, 'σετ καθιστικού (αργότερα)')
        if not re.search(r'τραπεζ|bistro|μπιστρο|dining', t + ' ' + c): return ('αβέβαιο', None, None, None, None, None, 'σετ: δεν φαίνεται τραπέζι')
        if info and not re.search(r'καρεκλ|πολυθρον', t + ' ' + info): return ('αβέβαιο', None, None, None, None, None, 'σετ: η περιγραφή δεν αναφέρει καρέκλες')
        tb = set_table(t, size, info)
        if tb == 'low': return ('εκτός', None, None, None, None, None, 'σετ καθιστικού (χαμηλό τραπέζι)')
        if not tb: return ('αβέβαιο', None, None, None, None, None, 'σετ: χωρίς διάσταση τραπεζιού')
        w, d, h, rnd = tb
        sm = re.search(r'(\d{1,2})\s*(?:θεσε|ατομ)', t); nm = re.search(r'(\d{1,2})\s*(?:τεμ|τμχ)', t)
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
    if not ds and not is_set: ds = dims(norm(size))   # μονό κομμάτι: το `size` συμφωνεί με τον τίτλο στο 97,8% (VidaXL, 15/12)
    if not ds and not is_set: ds = dims_hlabel(t) or dims_labeled(info)   # δεύτερη ευκαιρία (15/12)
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
    if h is None and not is_set and dims_labeled(info): w, d, h, rnd = dims_labeled(info)[0]   # founder 16/12: ύψος μόνο αν η περιγραφή το γράφει ρητά (Πλάτος/Βάθος/Ύψος)
    if h is None: return ('αβέβαιο', None, None, None, None, None, 'χωρίς ύψος')
    if h < 25 or w > 400: return ('εκτός', None, None, None, None, None, 'ύποπτη διάσταση (διπλωμένο/μέτρα)')   # founder 16/12: έξω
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
    return ('βέβαιο', key, shape, w, d, h, typ)
