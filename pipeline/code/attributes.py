# sxedio · χρώμα + υλικό ανά προϊόν (v2, 20/12/2026) — ΜΟΝΟ κανόνες, χωρίς AI (founder 7/12 + 20/12).
# Χρήση: python3 attributes.py <catalog.json> <descriptions.json> <feed_attrs.json> <έξοδος attributes.json> [unmapped.json]
# Σειρά πηγών ανά προϊόν (πρώτη που έχει τιμή): 1) στήλη feed (`colour` / `custom`) · 2) τίτλος · 3) περιγραφή ΜΟΝΟ με ετικέτα
# («Χρώμα:», «Υλικό:», «κατασκευασμένο από …»). Αν δεν ξέρουμε, μένει κενό — δεν μαντεύουμε.
# Έξοδος: { "έμπορος|κωδικός": {"c":[χρώματα], "cs":πηγή, "m":[υλικά], "ms":πηγή} }   πηγή = feed | title | description | ""
import json, re, sys, unicodedata, html
from collections import Counter, defaultdict

def norm(s):
    s = unicodedata.normalize('NFD', html.unescape(s or '').lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('ς', 'σ')

COL = [  # ρητά χρώματα· το είδος ξύλου (teak, δρυς) ΔΕΝ είναι χρώμα
 ('λευκό',  r'λευκ|\bwhite\b|ασπρ|\bblanc\b'),
 ('μαύρο',  r'μαυρ|\bblack\b|\bnoir\b'),
 ('γκρι',   r'γκρι|γκρη|ανθρακ|\bgrey\b|\bgray\b|anthracite|\bgris\b|τσιμεντ[οη]χρ'),
 ('μπεζ',   r'μπεζ|\bbeige\b|\bcream\b|\bκρεμ[ηα]?\b|\bivory\b|\bsand\b|αμμου|εκρου|\becru\b|\btaupe\b|ταυπε|champagne|σαμπανι'),
 ('καφέ',   r'καφε\b|καφε |\bbrown\b|\bwenge\b|βεγκε|καρυδι|\bwalnut\b|\bμοκα\b|\bmocha\b|κανελ|σοκολατ|\bchocolate\b|σκουρο ξυλο'),
 ('φυσικό', r'φυσικ[οηα]\b|\bnatural\b|\bnaturel\b'),
 ('πράσινο',r'πρασιν|\bgreen\b|\bvert\b|ελιασ\b|χακι|\bkhaki\b|\bolive\b|\bμεντα\b'),
 ('μπλε',   r'μπλε|\bblue\b|\bnavy\b|\bbleu\b|τυρκουαζ|\bturquoise\b|γαλαζ|\bpetrol\b'),
 ('κόκκινο',r'κρασι\b|κρασιου|κοκκιν|\bred\b|\brouge\b|μπορντο|\bbordeaux\b|\bburgundy\b|τερακοτα|\bterracotta\b|κεραμιδι'),
 ('κίτρινο',r'κιτριν|\byellow\b|\bjaune\b|μουσταρδ|\bmustard\b'),
 ('χρυσό',  r'\bχρυσ[οηα]\b|\bgold\b|\bor\b'),
 ('πορτοκαλί',r'πορτοκαλ|\borange\b'),
 ('ροζ',    r'\bροζ\b|\bροζε\b|\bpink\b|\brose\b|\bfuchsia\b|φουξια'),
 ('μοβ',    r'\bμοβ\b|\bpurple\b|\bviolet\b|βιολετ|\bλιλα\b|\blilac\b|\bmauve\b'),
 ('ασημί',  r'ασημι|\bsilver\b|\bargent\b'),
 ('χάλκινο',r'χαλκιν|\bcopper\b|\bbronze\b|μπρουτζ'),
 ('πολύχρωμο', r'πολυχρωμ|\bmulti|\bmixed\b|\bassorted\b'),
]
COL[10] = ('χρυσό', r'\bχρυσ[οηα]\b|\bgold\b')   # το «or» των γαλλικών μπερδεύεται με το αγγλικό «or»
MAT = [
 ('ρατάν',   r'ρατ[αά]ν|\brattan\b|\bwicker\b|ψαθιν|ψαθα\b|πλεκτ|\brotin\b|πολυρατ|poly ?rattan'),
 ('ξύλο',    r'ξυλ|\bteak\b|\bτικ\b|τεακ|ακακι|\bacacia\b|ευκαλυπτ|\beucalyptus\b|μπαμπου|\bbamboo\b|πευκ|\bpine\b|\bδρυο?σ?\b|\boak\b|μασιφ|solid wood|\bfsc\b|καρυδι|\bwalnut\b|φλαμουρ|ελατο\b|ελατου|\bcedar\b|κεδρ|\bmdf\b|\bplywood\b|κοντραπλακ|μοριοσανιδ|ινοσανιδ|\bwood\b'),
 ('μέταλλο', r'μεταλλ|ατσαλ|αλουμιν|σιδερ|σιδηρ|\binox\b|\bsteel\b|\balumin|\biron\b|\bmetal\b|\bζινκ|γαλβαν|χαλυβ|ορειχαλκ|συρμα'),
 ('πλαστικό',r'πλαστικ|\bpolypropylene\b|\bpolyethylene\b|πολυπροπυλ|πολυαιθυλ|\bpp\b|\bpe\b|\bhdpe\b|ρητιν|\bresin\b|\bpvc\b|\bpolyresin\b|\babs\b|\bplastic\b|πολυεστερ|\bpolyester\b|ακρυλικ'),
 ('ύφασμα',  r'υφασμ|\btextil|ταπετσαρ|βαμβακ|\bcotton\b|\bolefin\b|ολεφιν|τεξτιλιν|βελουδ|\bvelvet\b|\blinen\b|καραβοπαν|\bcanvas\b|\bfabric\b'),
 ('δέρμα',   r'δερμα|δερματιν|\bleather\b'),
 ('γυαλί',   r'\bγυαλι\b|γυαλιν|\bγυαλ[ιί]ου\b|\bglass\b|tempered|ψημενο γυαλ'),
 ('πέτρα/κεραμικό', r'τσιμεντ|πετρινο|πετρα\b|πετρασ|μαρμαρ|\bmarble\b|κεραμικ|\bceramic\b|\bconcrete\b|ορυκτ|\bterrazzo\b|τερατσο|\bstone\b|polystone|\bgrc\b'),
]
CUSH = r'(μαξιλαρ|καλυμμα|κουβερτ)'
def mats(t): return [m for m, rx in MAT if re.search(rx, t)]
def cols_in(t, maxn=2, cushion_filter=True):
    hits = []
    for c, rx in COL:
        for m in re.finditer(rx, t):
            if cushion_filter:
                after = t[m.end():m.end() + 30]; before = t[max(0, m.start() - 40):m.start()]
                if re.match(r'\W*(\w+\W+){0,1}' + CUSH, after): continue                 # «μπλε μαξιλάρια»
                if re.search(CUSH + r'\w*\s+σε\s+(\w+\s+){0,2}$', before): continue      # «μαξιλάρια σε μπλε»
            hits.append((m.start(), c)); break
    hits.sort(); out = []
    for _, c in hits:
        if c not in out: out.append(c)
    if len(out) > 1 and 'φυσικό' in out: out.remove('φυσικό')
    return out[:maxn]
def label(d, lab, n=60):
    m = re.search(lab + r'\s*:\s*([^\n/|;]{1,%d})' % n, norm(d)); return m.group(1) if m else ''

def feed_colour(v):
    t = norm(v)
    if not t or re.fullmatch(r'μονοχρωμ\w*|new|0+', t): return []
    return cols_in(t, 2, cushion_filter=False)
def feed_material(custom, unmapped, merchant):
    """custom = «EAN,Υλικό» (VidaXL) ή «new,Υλικό,€» (esmarket): κρατάμε τα κομμάτια που δεν είναι αριθμοί/βάρη/«new»."""
    out = []
    for tok in re.split(r'[,;]', html.unescape(custom or '')):
        t = norm(tok).strip()
        if not t or re.fullmatch(r'[\d.\s]+', t) or re.fullmatch(r'new|used|[\d.,]+\s*(kg|gr?)?', t) or '&gt;' in tok or '>' in tok: continue
        got = mats(t)
        if got: out += [g for g in got if g not in out]
        else: unmapped[merchant][tok.strip()[:40]] += 1
    return out

def run(cat, desc, fa):
    out, unmapped = {}, defaultdict(Counter)
    for k, items in cat.items():
        if not isinstance(items, list): continue
        for p in items:
            m_, id_ = p[1], p[0]; key = f'{m_}|{id_}'; tt = norm(p[2]); d = desc.get(key, ''); fc, fx = (fa.get(key) or ['', ''])[:2]
            c = feed_colour(fc); cs = 'feed' if c else ''
            if not c: c = cols_in(tt); cs = 'title' if c else ''
            if not c: c = cols_in(label(d, r'χρωμα'), 1, False); cs = 'description' if c else ''
            m = feed_material(fx, unmapped, m_); ms = 'feed' if m else ''
            if not m: m = mats(tt); ms = 'title' if m else ''
            if not m: m = mats(label(d, r'(υλικο|σκελετοσ|υλικο σκελετου|υλικο επιφανειασ|κατασκευη)')); ms = 'description' if m else ''
            if not m:
                nd = norm(d)[:700]
                for rx in (r'κατασκευ\w+\s+(?:απο|με)\s+([^.,;]{3,60})', r'(?:^|[.!]\s+)απο\s+([^.,;]{3,50})', r'(?:σκελετοσ|επιφανεια|βαση)\s+απο\s+([^.,;]{3,50})', r'(?:διαθετει|εχει)\s+σκελετο\s+απο\s+([^.,;]{3,50})'):
                    g = re.search(rx, nd)
                    if g:
                        m = mats(g.group(1))
                        if m: ms = 'description'; break
            out[key] = {'c': c, 'cs': cs, 'm': m, 'ms': ms}
    return out, unmapped

def report(out):
    by = defaultdict(lambda: Counter())
    for k, v in out.items():
        b = by[k.split('|')[0]]; b['n'] += 1
        if v['c']: b['c_' + v['cs']] += 1
        if v['m']: b['m_' + v['ms']] += 1
    L = ['#### Χρώμα και υλικό ανά έμπορο (attributes.py)', '', '| Έμπορος | Προϊόντα | Χρώμα (feed/τίτλος/περιγρ.) | Χρώμα % | Υλικό (feed/τίτλος/περιγρ.) | Υλικό % |', '| --- | --- | --- | --- | --- | --- |']
    for m, b in sorted(by.items(), key=lambda x: -x[1]['n']):
        c = b['c_feed'] + b['c_title'] + b['c_description']; mm = b['m_feed'] + b['m_title'] + b['m_description']
        L.append(f"| {m} | {b['n']} | {b['c_feed']}/{b['c_title']}/{b['c_description']} | {100 * c // b['n']}% | {b['m_feed']}/{b['m_title']}/{b['m_description']} | {100 * mm // b['n']}% |")
    return L

if __name__ == '__main__':
    cat = json.load(open(sys.argv[1], encoding='utf-8')); desc = json.load(open(sys.argv[2], encoding='utf-8'))
    try: fa = json.load(open(sys.argv[3], encoding='utf-8'))
    except Exception: fa = {}
    out, unmapped = run(cat, desc, fa)
    json.dump(out, open(sys.argv[4], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    if len(sys.argv) > 5:   # τιμές feed που δεν αντιστοιχίστηκαν → να συμπληρωθούν οι κανόνες
        json.dump({m: dict(c.most_common(40)) for m, c in unmapped.items()}, open(sys.argv[5], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(report(out)))
