#!/usr/bin/env python3
# Βήμα 2 του docs/typoi_kai_xriseis_proxeiro.md: ΑΝΤΙΓΡΑΦΟ καταλόγου με νέα πεδία + ουρά ελέγχου.
# Είσοδοι (μόνο ανάγνωση): code/catalog_base.json · code/attributes.json · docs/product_descriptions_clean.json
#                          docs/typoi/overrides.json (αποφάσεις founder, προαιρετικό)
# Έξοδοι (docs/typoi/):    catalog_typoi.json · ouras_elegxou.csv · synopsi.md · overrides.json (πρότυπο, αν λείπει)
# ΔΕΝ αλλάζει τον κατάλογο ή τον κώδικα. Οι τύποι είναι ΠΡΟΤΑΣΕΙΣ του πρόχειρου, όχι αποφάσεις.
import json, re, csv, html, os, sys, unicodedata, collections, datetime

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'typoi')
os.makedirs(OUT, exist_ok=True)

def norm(s):
    s = unicodedata.normalize('NFD', (s or '').lower())
    return ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn').replace('ς', 'σ')

def clean_desc(s):
    for _ in range(3):  # διπλή αποκωδικοποίηση (υπόλειμμα &lt;p&gt; στο 28%)
        n = html.unescape(s)
        if n == s: break
        s = n
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'[ \t\xa0]+', ' ', s).strip()

def sentences(s):
    return [x.strip() for x in re.split(r'(?<=[.!;])\s+|\n+', s) if len(x.strip()) > 3]

def fixx(s):  # ελληνικό χ ανάμεσα σε αριθμούς → x
    return re.sub(r'(?<=\d)\s*[χΧ]\s*(?=\d)', 'x', s)

# ---------- είσοδοι ----------
cat = json.load(open(os.path.join(ROOT, 'code/catalog_base.json'), encoding='utf-8'))  # v29.6: η βάση ΠΡΙΝ τους τύπους
attrs = json.load(open(os.path.join(ROOT, 'code/attributes.json'), encoding='utf-8'))
descs = json.load(open(os.path.join(ROOT, 'docs/product_descriptions_clean.json'), encoding='utf-8'))
ov_path = os.path.join(OUT, 'overrides.json')
if not os.path.exists(ov_path):
    json.dump({'_format': 'products: {"έμπορος|id": {"type": "…", "exclude": true|false, "persons": N, "note": "…"}} — ό,τι υπάρχει εδώ ΔΕΝ ξαναμπαίνει στην ουρά ελέγχου',
               'products': {}}, open(ov_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
_ov = json.load(open(ov_path, encoding='utf-8'))
overrides = _ov.get('products', {})
series_ov = _ov.get('series', [])

# ---------- κωδικοί λόγων ελέγχου: (προτεραιότητα, περιγραφή) ----------
# 1 = αβέβαιος τύπος / πρόταση αποκλεισμού · 2 = ύποπτο λάθος δεδομένων που επηρεάζει το «χωράει» ·
# 3 = πληροφορία που λείπει (άγνωστο Ν κ.λπ.) · 4 = περιμένει ΑΠΟΦΑΣΗ του founder (βλ. katigoriopoiisi_symperasmata.md §5)
R = {
 'excluded_decided':      (1, 'Εκτός — ΑΠΟΦΑΣΗ founder 12/12 (La Redoute εσωτερικού)· επιβεβαίωση'),
 'excl_proposed_catering':(1, 'Πρόταση εκτός: catering/βαλίτσα'),
 'excl_proposed_leather': (1, 'Πρόταση εκτός: δερμάτινο (τύπου εσωτερικού)'),
 'excl_proposed_arch':    (1, 'Πρόταση εκτός: αψίδα/πέργκολα/στέγαστρο'),
 'excl_proposed_frame':   (1, 'Πρόταση εκτός: σκελετός χωρίς κάθισμα'),
 'excl_proposed_bathroom':(1, 'Πρόταση εκτός: μπάνιου'),
 'indoor_words':          (1, 'Ύφασμα εσωτερικού στον τίτλο (βελούδο/chenille/μπουκλέ/λινό)'),
 'indoor_description':    (1, 'Η περιγραφή μιλά για σαλόνι/κρεβατοκάμαρα/γραφείο χωρίς λέξη εξωτερικού χώρου'),
 'type_moved_by_height':  (1, 'Ο τύπος άλλαξε από το ύψος (το ύψος δεν ταιριάζει στο σημερινό αρχέτυπο)'),
 'type_moved_by_title':   (1, 'Ο τύπος άλλαξε από λέξη του τίτλου'),
 'looks_lounge':          (1, 'Μοιάζει με χαλάρωσης/σκηνοθέτη/παραλίας μέσα σε καρέκλα φαγητού'),
 'looks_dining_chair':    (1, 'Μοιάζει με κανονική καρέκλα φαγητού μέσα σε πολυθρόνες χαλάρωσης'),
 'set_type_uncertain':    (1, 'Σετ χαμηλού τραπεζιού: δεν ξεχωρίζει καθιστικού/χαλάρωσης'),
 'type_not_in_draft':     (1, 'Τύπος που ΔΕΝ υπάρχει στο πρόχειρο — χρειάζεται απόφαση'),
 'real_console_check':    (1, 'Μέσα στην «κονσόλα»: δεν είναι κονσόλα (αποθήκευση/γλάστρες)'),
 'wall_flag_suspect':     (1, 'shape=wall αλλά δεν μοιάζει κρεμαστό'),
 'not_standard_bench':    (1, 'Παγκάκι που δεν είναι κλασικό (κρεμαστό/συρματοκιβώτιο/πικ-νικ)'),
 'stool_like_table':      (1, 'Υποπόδιο/σκαμπό με πλευρά >50 εκ. (μοιάζει χαμηλό τραπεζάκι)'),
 'no_photo':              (1, 'Χωρίς φωτογραφία'),
 'photo_unloadable':      (2, 'Η φωτογραφία δεν φορτώνει (ιδιωτικό blob ή ελληνικοί χαρακτήρες στο URL)'),
 'height_implausible':    (2, 'Ύψος μη πιθανό (π.χ. πήρε το ανοιχτό μήκος για ύψος)'),
 'extendable_no_open':    (2, 'Επεκτεινόμενο χωρίς ανοιχτό μήκος'),
 'stool_height_suspect':  (2, 'Σκαμπό bar με ύψος <60 εκ. (σειρά με ανάμεικτη σειρά διαστάσεων;)'),
 'persons_mismatch_base': (2, 'Ν καρεκλών (τίτλος/περιγραφή) ≠ set_seats της βάσης'),
 'bar_low_height':        (2, 'Αρχέτυπο μπαρ με ύψος <90 εκ.'),
 'persons_unknown':       (3, 'Σετ τραπεζαρίας: άγνωστος αριθμός καρεκλών'),
 'persons_low_conf':      (3, 'Σετ τραπεζαρίας: Ν από «τεμάχια − 1» ή από περιγραφή χωρίς σαφή αναφορά καρεκλών'),
 'base_unknown':          (3, 'Κρεμαστή: η περιγραφή δεν λέει αν έχει βάση'),
 'height_title_mismatch': (3, 'Ύψος βάσης ≠ 3ο νούμερο του τίτλου (ύποπτο, όχι αποδεδειγμένο λάθος)'),
 'adjustable_height':     (3, 'Ρυθμιζόμενο ύψος — η βάση κρατά ένα ύψος'),
 'set_has_bench':         (3, 'Σετ με παγκάκι — το Ν καρεκλών δεν ορίζεται'),
 'pack_of_chairs':        (3, 'Πακέτο πολλών καρεκλών (η τιμή είναι ανά πακέτο;)'),
 'pending_5_pouf_lounge': (4, 'Εκκρεμεί απόφαση #5 (ξαπλώστρα lounge = πουφ)'),
 'pending_4_daybed':      (4, 'Εκκρεμεί απόφαση #4 (ανάκλιντρα La Redoute → ξαπλώστρες)'),
 'pending_1_plastic':     (4, 'Εκκρεμεί απόφαση #1 (όριο τιμής για καθαρό πλαστικό)'),
 'pending_2_armrests':    (4, 'Εκκρεμεί απόφαση #2 (μπράτσα vs επιφάνεια τραπεζιού — δεν δηλώνεται «χωράνε κάτω»)'),
 'pending_6_chest':       (4, 'Εκκρεμεί απόφαση #6 (μπαούλα: μία υποκατηγορία)'),
 'pending_11_base':       (4, 'Εκκρεμεί απόφαση #11 (βάσεις τραπεζιών)'),
 'pending_12_planters':   (4, 'Εκκρεμεί απόφαση #12 (τραπέζια για γλάστρες)'),
 'pending_10_bar':        (4, 'Εκκρεμεί απόφαση #10 (πάγκου 90–99 vs μπαρ 100+)'),
}

# ---------- τύποι → ομάδα, χρήσεις (§3 του πρόχειρου· οι «ext» είναι δική μου επέκταση, προς έγκριση) ----------
GROUP = {
 'Τραπεζαρία': 'Τραπέζια', 'Τραπέζι για 2': 'Τραπέζια', 'Κρεμαστό μπαλκονιού': 'Τραπέζια', 'Bar/counter': 'Τραπέζια',
 'Τραπεζάκι καθιστικού': 'Τραπέζια', 'Βοηθητικό/πλαϊνό': 'Τραπέζια', 'Παιδικό': 'Τραπέζια',
 'Βάση τραπεζιού': 'Τραπέζια', 'Τραπέζι γλαστρών': 'Τραπέζια',
 'Καρέκλα φαγητού': 'Καθίσματα', 'Πολυθρόνα χαλάρωσης': 'Καθίσματα', 'Καρέκλα σκηνοθέτη': 'Καθίσματα', 'Κρεμαστή': 'Καθίσματα',
 'Σκαμπό': 'Καθίσματα', 'Σκαμπό bar': 'Καθίσματα', 'Υποπόδιο / πουφ': 'Καθίσματα', 'Σεζλόνγκ / ξαπλώστρα': 'Καθίσματα',
 'Καναπές': 'Καναπέδες και παγκάκια', 'Γωνιακός / module': 'Καναπέδες και παγκάκια', 'Παγκάκι': 'Καναπέδες και παγκάκια',
 'Μπαούλο': 'Αποθήκευση', 'Ντουλάπι χαμηλό': 'Αποθήκευση', 'Ντουλάπα ψηλή': 'Αποθήκευση', 'Κονσόλα': 'Τραπέζια',
 'Σετ τραπεζαρίας': 'Σετ', 'Σετ καθιστικού': 'Σετ', 'Σετ χαλάρωσης 2': 'Σετ', 'Σετ μπαρ': 'Σετ',
 'Γωνιακός καναπές': 'Καναπέδες και παγκάκια', 'Κούνια': 'Καναπέδες και παγκάκια', 'Σετ για 2 με τραπεζάκι': 'Καθίσματα', 'Τραπέζι': 'Τραπέζια', 'Τραπέζι μπαρ': 'Τραπέζια', 'Καρέκλα': 'Καθίσματα', 'Πολυθρόνα': 'Καθίσματα', 'Υποπόδιο': 'Καθίσματα', 'Πουφ καθίσματος': 'Καθίσματα', 'Πουφ-ξαπλώστρα': 'Καθίσματα',
 'Εκτός': 'Εκτός',
}
USES = {  # (χρήσεις, βάση)
 'Τραπεζαρία': (['Φαγητό'], '§3'), 'Τραπέζι για 2': (['Καφές / μικρό μπαλκόνι'], '§3'),
 'Κρεμαστό μπαλκονιού': (['Καφές / μικρό μπαλκόνι'], '§3'), 'Bar/counter': (['Ποτό / bar'], '§3'),
 'Τραπεζάκι καθιστικού': (['Καθιστικό'], '§3'), 'Βοηθητικό/πλαϊνό': (['Χαλάρωση'], '§3'), 'Παιδικό': (['Παιδιά'], '§3'),
 'Καρέκλα φαγητού': (['Φαγητό'], '§3'), 'Πολυθρόνα χαλάρωσης': (['Καθιστικό', 'Χαλάρωση'], '§3'),
 'Καρέκλα σκηνοθέτη': (['Καθιστικό', 'Χαλάρωση'], 'ext'), 'Κρεμαστή': (['Χαλάρωση'], '§3'),
 'Σκαμπό': ([], 'ext-άδειο'), 'Σκαμπό bar': (['Ποτό / bar'], '§3'), 'Υποπόδιο / πουφ': (['Χαλάρωση'], '§3'),
 'Σεζλόνγκ / ξαπλώστρα': (['Χαλάρωση'], '§3'), 'Καναπές': (['Καθιστικό'], '§3'), 'Γωνιακός / module': (['Καθιστικό'], '§3'),
 'Παγκάκι': ([], 'ext-άδειο'), 'Μπαούλο': (['Αποθήκευση'], '§3'), 'Ντουλάπι χαμηλό': (['Αποθήκευση'], '§3'),
 'Ντουλάπα ψηλή': (['Αποθήκευση'], '§3'), 'Κονσόλα': ([], 'ext-άδειο'),
 'Σετ τραπεζαρίας': (['Φαγητό'], '§3'), 'Σετ καθιστικού': (['Καθιστικό'], '§3'), 'Σετ χαλάρωσης 2': (['Καφές / μικρό μπαλκόνι', 'Χαλάρωση'], '§3'),
 'Σετ μπαρ': (['Ποτό / bar'], 'ext'),
 'Γωνιακός καναπές': (['Καθιστικό'], 'founder 13/12'), 'Κούνια': (['Χαλάρωση'], 'founder 13/12'),
 'Σετ για 2 με τραπεζάκι': (['Καφές / μικρό μπαλκόνι', 'Χαλάρωση'], 'founder 13/12'),
 'Τραπέζι': (['Φαγητό', 'Καφές / μικρό μπαλκόνι'], 'founder 13/12'), 'Τραπέζι μπαρ': (['Ποτό / bar'], 'founder 13/12'),
 'Καρέκλα': (['Φαγητό', 'Καφές / μικρό μπαλκόνι'], 'founder 13/12'), 'Πολυθρόνα': (['Φαγητό', 'Καφές / μικρό μπαλκόνι', 'Καθιστικό', 'Χαλάρωση'], 'founder 13/12'),
 'Υποπόδιο': (['Χαλάρωση'], 'founder 13/12'), 'Πουφ καθίσματος': (['Χαλάρωση'], 'founder 13/12'), 'Πουφ-ξαπλώστρα': (['Χαλάρωση'], 'founder 13/12'), 'Βάση τραπεζιού': ([], 'ext-άδειο'), 'Τραπέζι γλαστρών': ([], 'ext-άδειο'), 'Εκτός': ([], '—'),
}
NOT_IN_DRAFT = {'Σετ μπαρ', 'Βάση τραπεζιού', 'Τραπέζι γλαστρών'}

# ---------- regex (σε κανονικοποιημένο κείμενο: χωρίς τόνους, πεζά, σ) ----------
NUMW = {'δυο': 2, 'τρεις': 3, 'τρια': 3, 'τεσσερις': 4, 'τεσσερα': 4, 'πεντε': 5, 'εξι': 6, 'επτα': 7, 'εφτα': 7, 'οκτω': 8}
NUM = r'(\d{1,2}|' + '|'.join(NUMW) + r')'
SEAT = r'(?:πολυθρον\w*|καρεκλ\w*|καθισμα\w*)'
RX_CHAIRS = re.compile(NUM + r'\s*(?:x\s*)?' + SEAT)
RX_PERS = re.compile(NUM + r'\s*(?:ατομ\w*|θεσ\w*)')
RX_PIECES = re.compile(r'(\d{1,2})\s*(?:τεμ\w*|τμ[χx]|tmx|pcs|piece)')  # v29.6: και «Τμx»/«TMX» με λατινικό x
RX_SET = re.compile(r'καρεκλ\w*\s+(?:κηπου\s+)?με\s+τραπεζι|\bσετ\b|\bset\b|\d\s*(?:τεμ|τμχ)|\bμε\s+' + NUM + r'\s*(?:x\s*)?(?:πολυθρον|καρεκλ|σκαμπο)')
RX_CATER = re.compile(r'catering|κετερινγκ|βαλιτσ')
RX_LEATHER = re.compile(r'δερματιν|\bδερμα')
RX_ARCH = re.compile(r'αψιδα|περγκολα|κιοσκι|στεγαστρ')
RX_INDOOR_FAB = re.compile(r'βελουδ|chenille|μπουκλ|\bλινο')
RX_INDOOR_DESC = re.compile(r'σαλονι|κρεβατοκαμαρ|γραφει')
RX_OUTDOOR = re.compile(r'εξωτερικ|κηπο|βεραντ|μπαλκον|patio|outdoor|garden')
RX_LOUNGE = re.compile(r'σκηνοθετ|σεζλον?γκ|ξαπλωστρ|χαλαρωσ|lounge|παραλι|ανακλιν')
RX_FOLD = re.compile(r'πτυσσ|πτυσσομεν|αναδιπλ|folding|διπλωνει')
RX_STACK = re.compile(r'στοιβαζ|stackable|σταιβαζ')
RX_EXT = re.compile(r'επεκτειν|extend')
RX_ADJ = re.compile(r'ρυθμιζ|x\d{2,3}\s*/\s*\d{2,3}\b|\b\d{2,3}\s*/\s*\d{2,3}\s*(?:cm|εκ)')
RX_DIM = re.compile(r'(\d{1,3}(?:[.,]\d)?)\s*[x×*]\s*(\d{1,3}(?:[.,]\d)?)(?:\s*[x×*]\s*(\d{1,3}(?:[.,]\d)?))?')
RX_PLASTIC_X = re.compile(r'\babs\b|πολυπροπυλεν|polypropylene')
RX_PHOTO_BAD = re.compile(r'pimsalsifyprivate|vidaxlpim\.blob|[^\x00-\x7f]')

def first_sentence(desc_sents, rx):
    for s in desc_sents:
        if rx.search(norm(s)): return s[:240]
    return None

def to_n(tok):
    return int(tok) if tok.isdigit() else NUMW.get(tok)


# ---- ΚΑΘΙΣΜΑΤΑ: κανόνες founder 13/12 — ΜΟΝΟ από τον τίτλο, χωρίς ύψος (το ύψος είναι της πλάτης) ----
SEAT_SRC = {'karekla-fagitoy', 'karekla-polythrona-fagitoy', 'karekla-fagitoy-ptyssomeni', 'polythrona-chalarosis', 'polythrona-skinotheti'}
POUF_SRC = {'poyf', 'poyf-polythrona', 'xaplostra-lounge-seiras'}
DROP = {'looks_dining_chair', 'looks_lounge', 'type_moved_by_title', 'pending_5_pouf_lounge', 'stool_like_table'}
def seat_rules(rec, k, t):
    old = rec['type']
    if k in SEAT_SRC:
        rec['filters']['director'] = bool(re.search(r'σκηνοθ', t)) or None
        if re.search(r'σεζλον?γκ|ξαπλωστρ|ανακλιντρ', t): nt = 'Σεζλόνγκ / ξαπλώστρα'
        elif re.search(r'πολυθρον', t): nt = 'Πολυθρόνα'
        else: nt = 'Καρέκλα'
    elif k in POUF_SRC or (k == 'skampo' and old == 'Υποπόδιο / πουφ'):
        if re.search(r'υποποδι', t):  # founder 13/12: ο τύπος «Υποπόδιο» καταργείται — κανόνας μεγέθους
            a_, b_ = rec['footprint_cm']; h_ = rec['height_cm'] or 0
            if h_ <= 45 and b_ <= 50: nt = 'Σκαμπό'                       # μικρό και χαμηλό = πραγματικό υποπόδιο/σκαμπό
            else: nt = 'Βοηθητικό/πλαϊνό' if a_ <= 50 else 'Τραπεζάκι καθιστικού'  # ίδιος κανόνας με τα χαμηλά τραπέζια
        elif re.search(r'ξαπλ|lounge|daybed|κρεβατ|σεζλον?γκ|ανακλιν', t) or rec['footprint_cm'][0] >= POUF_LONG: nt = 'Σεζλόνγκ / ξαπλώστρα'  # founder 13/12: πουφ-ξαπλώστρες + όλες οι σεζλόνγκ = ένας τύπος
        else: nt = 'Πουφ καθίσματος'
    else:
        return
    rec['type'], rec['type_conf'] = nt, 'high'
    rec['group'] = GROUP[nt]; rec['uses'], rec['uses_basis'] = USES.get(nt, ([], '—'))
    rec['reasons'] = [c for c in rec['reasons'] if c not in DROP]
POUF_LONG = 120  # εκ.: πουφ με μήκος από εδώ και πάνω = για ξάπλωμα (προς έλεγχο)

# ---- ΤΡΑΠΕΖΙΑ: κανόνες founder 13/12 ----
TABLE_RENAME = {'Τραπεζαρία': 'Τραπέζι', 'Τραπέζι για 2': 'Τραπέζι', 'Bar/counter': 'Τραπέζι μπαρ'}
TABLE_OUT = {'Τραπέζι γλαστρών', 'Βάση τραπεζιού', 'Παιδικό'}
def table_rules(rec):
    if rec['group'] != 'Τραπέζια': return
    nt = TABLE_RENAME.get(rec['type'], rec['type'])
    out = nt in TABLE_OUT or 'excl_proposed_catering' in rec['reasons']
    if out: nt = 'Εκτός'; rec['excluded'] = 'decided'
    rec['type'] = nt; rec['group'] = GROUP[nt]; rec['uses'], rec['uses_basis'] = USES.get(nt, ([], '—'))
    drop = {'pending_10_bar', 'pending_11_base', 'pending_12_planters', 'type_not_in_draft'}
    if out: drop |= set(rec['reasons'])  # αποφασισμένα εκτός: δεν μπαίνουν στην ουρά
    rec['reasons'] = [c for c in rec['reasons'] if c not in drop]

# ---- ΚΑΝΑΠΕΔΕΣ / ΠΑΓΚΑΚΙΑ: κανόνες founder 13/12 ----
def sofa_rules(rec, k, t):
    if rec['type'] in ('Εκτός', 'Σεζλόνγκ / ξαπλώστρα'): return
    nt, out = rec['type'], False
    if k in ('module-gonias-kanapes', 'goniaki-synthesi'):
        if re.search(r'παγκακι', t): nt = 'Παγκάκι'; rec['filters']['corner'] = True
        elif k == 'module-gonias-kanapes': out = True          # μεμονωμένα γωνιακά κομμάτια modular: εκτός
        else: nt = 'Γωνιακός καναπές'
    elif rec['type'] == 'Παγκάκι':
        if re.search(r'αλυσιδ|περιστρ|κουνι', t): nt = 'Κούνια'
        elif 'excl_proposed_arch' in rec['reasons']: out = True  # αψίδα/στέγαστρο: εκτός
        elif 'not_standard_bench' in rec['reasons']: out = True  # founder 13/12: συρματοκιβώτια + πικνίκ = κήπου, όχι μπαλκονιού
    else:
        return
    if out: nt = 'Εκτός'; rec['excluded'] = 'decided'; rec['reasons'] = []
    rec['type'] = nt; rec['group'] = GROUP[nt]; rec['uses'], rec['uses_basis'] = USES.get(nt, ([], '—'))
    if nt == 'Κούνια': rec['reasons'] = [c for c in rec['reasons'] if c != 'not_standard_bench']

# ---- ΣΕΤ: κανόνες founder 13/12 ----
# Κάθε σετ μπαίνει στην ομάδα του ΚΥΡΙΟΥ κομματιού του (όχι χωριστή ομάδα «Σετ»).
# Αποτύπωση στη μακέτα: πραγματικά κομμάτια όπου υπάρχουν διαστάσεις, αλλιώς κάθε κάθισμα = 70×65 εκ.
# (p95 των πολυθρόνων του καταλόγου) — το λάθος πάει ΠΑΝΤΑ προς το «δεν χωράει».
SET_SEAT_CM = [70, 65]
SET_GROUP = {'Σετ τραπεζαρίας': 'Τραπέζια', 'Σετ για 2 με τραπεζάκι': 'Καθίσματα', 'Σετ καθιστικού': 'Καναπέδες και παγκάκια', 'Σετ μπαρ': 'Τραπέζια'}
def set_rules(rec, t):
    if not (rec['type'] or '').startswith('Σετ'): return
    if rec['type'] in ('Σετ χαλάρωσης 2', 'Σετ καθιστικού'):
        lounge = re.search(r'σαλονι|καθιστικ|καναπ|διθεσι|τριθεσι|γωνιακ', t)
        m = RX_PIECES.search(t)
        two = (m and int(m.group(1)) == 3) or re.search(r'με\s*(?:2|δυο)\s*(?:πολυθρον|καρεκλ|σεζλον?γκ)|καρεκλ\w*\s+(?:κηπου\s+)?με\s+τραπεζι', t)
        rec['type'] = 'Σετ για 2 με τραπεζάκι' if (two and not lounge) else 'Σετ καθιστικού'
        if rec['type'] == 'Σετ για 2 με τραπεζάκι': rec['persons'], rec['persons_source'], rec['persons_conf'] = 2, 'rule', 'high'
    rec['group'] = SET_GROUP.get(rec['type'], 'Σετ'); rec['uses'], rec['uses_basis'] = USES.get(rec['type'], ([], '—'))
    rec['is_set'] = True
    real = rec['footprint_scope'] in ('set_pieces_in_title', 'set_pieces_in_description')
    rec['fit_basis'] = 'real_pieces' if real else 'assumed_seat_70x65'
    rec['assumed_seat_cm'] = None if real else SET_SEAT_CM
    # αποφασισμένα: Ν από τίτλο/περιγραφή/«τεμάχια − 1»· άγνωστο = χωρίς «για Ν»· το set_seats της βάσης αντικαθίσταται
    rec['reasons'] = [c for c in rec['reasons'] if c not in ('persons_low_conf', 'persons_unknown', 'persons_mismatch_base', 'set_type_uncertain')]

# ---- ΠΛΑΣΤΙΚΟ: κανόνες founder 13/12 — μόνο η λέξη «πλαστικ…» στον τίτλο ----
PLASTIC_CHAIR_MAX = 15  # € — φθηνές πλαστικές καρέκλες/πολυθρόνες εκτός
PLASTIC_TABLE_TYPES = {'Τραπέζι', 'Τραπέζι μπαρ', 'Τραπεζάκι καθιστικού', 'Βοηθητικό/πλαϊνό', 'Κρεμαστό μπαλκονιού', 'Κονσόλα'}
def plastic_rules(rec):
    rec['reasons'] = [c for c in rec['reasons'] if c != 'pending_1_plastic']
    if not re.search(r'πλαστικ', norm(rec['name'])): return  # founder 13/12: ΜΟΝΟ η λέξη «πλαστικό» — όχι PP/πολυπροπυλένιο/ρητίνη/ABS
    # founder 13/12: «ό,τι είναι φθηνό πλαστικό» — καρέκλες ≤€15· τραπέζια με «πλαστικό» στον τίτλο: ΟΛΑ (η τιμή ανά αρχέτυπο έκοβε την ίδια σειρά στη μέση)
    out = (rec['type'] in ('Καρέκλα', 'Πολυθρόνα') and rec['price'] <= PLASTIC_CHAIR_MAX) or rec['type'] in PLASTIC_TABLE_TYPES
    if out:
        rec['type'] = 'Εκτός'; rec['group'] = 'Εκτός'; rec['excluded'] = 'decided'; rec['uses'] = []; rec['reasons'] = []
        rec['exclude_reason'] = 'πλαστικό'
# ---------- ταξινόμηση ----------
LOW_ARCH = {'trapezaki-salonioy', 'voithitiko-trapezaki-plaino'}
DINE_TABLE = {'trapezi-fagitoy-2-theseon-bistro', 'trapezi-fagitoy-4-theseon', 'trapezi-fagitoy-6-theseon',
              'trapezi-fagitoy-8-theseon', 'trapezi-fagitoy-epekteinomeno'}
TABLE_ARCH = DINE_TABLE | LOW_ARCH | {'trapezi-mpar-psilo'}
CHAIR_ARCH = {'karekla-fagitoy', 'karekla-polythrona-fagitoy', 'karekla-fagitoy-ptyssomeni'}
BENCH_ARCH = {'pagkos-choris-plati', 'pagkaki-me-plati-compact', 'pagkaki-me-plati-megalo', 'pagkaki-ptyssomeno', 'pagkaki-me-stegastro'}

def classify(k, r):
    pid, merch, name, shape, a, b, h, price, url, photo, brand, set_seats, open_cm = r
    t = norm(fixx(name))
    key = f'{merch}|{pid}'
    desc = clean_desc(descs.get(key, '')) if key in descs else ''
    dn = norm(desc)
    ds = sentences(desc)
    reasons, evidence, excl = [], [], []
    ev = lambda f, s: evidence.append({'field': f, 'text': s}) if s else None
    at = attrs.get(pid, [[], '', '', ''])
    mats = list(at[0])
    if RX_PLASTIC_X.search(t) and 'πλαστικό' not in mats: mats.append('πλαστικό')
    plastic_only = mats == ['πλαστικό']
    is_set = shape == 'set' or bool(RX_SET.search(t))
    adjustable = bool(RX_ADJ.search(t)) or bool(re.search(r'ρυθμιζομεν\w*\s*υψος', dn))
    ptype, tconf = None, 'high'
    filters = {'folding': bool(shape == 'folding' or RX_FOLD.search(t) or k in ('karekla-fagitoy-ptyssomeni', 'pagkaki-ptyssomeno')) or None,
               'extendable': bool(k == 'trapezi-fagitoy-epekteinomeno' or open_cm or RX_EXT.search(t)) or None,
               'stackable': bool(RX_STACK.search(t) or RX_STACK.search(dn)) or None,
               'armrests': None, 'back': None, 'base': None,
               'material': mats, 'color': at[1], 'tier': at[2]}
    if filters['stackable'] and not RX_STACK.search(t):
        ev('stackable', first_sentence(ds, RX_STACK))
    persons, psrc, pconf = None, 'none', None

    # ---- ΤΡΑΠΕΖΙΑ ----
    if k in TABLE_ARCH:
        if RX_CATER.search(t): excl.append('excl_proposed_catering')
        if is_set:
            if h is not None and h <= 55:
                if re.search(r'σεζλον?γκ|ξαπλωστρ', t): ptype = 'Σετ χαλάρωσης 2'
                elif re.search(r'καναπ|διθεσι|τριθεσι|καθιστικο|σαλονι|γωνιακ', t): ptype = 'Σετ καθιστικού'
                else:
                    m = RX_CHAIRS.search(t); n = to_n(m.group(1)) if m else None
                    ptype = 'Σετ χαλάρωσης 2' if (n is not None and n <= 2) else 'Σετ καθιστικού'
                    tconf = 'low'; reasons.append('set_type_uncertain')
            elif k == 'trapezi-mpar-psilo' or (h is not None and h >= 90):
                ptype, tconf = 'Σετ μπαρ', 'low'
            else:
                ptype = 'Σετ τραπεζαρίας'
                if h is None: tconf = 'medium'
        elif re.search(r'βαση\s*(?:για\s*)?τραπεζ|βασεισ\s*τραπεζ', t):
            ptype, tconf = 'Βάση τραπεζιού', 'low'; reasons.append('pending_11_base')
        elif shape == 'wall':
            ptype = 'Κρεμαστό μπαλκονιού'
            if re.search(r'σκηνοθετ', t): reasons.append('wall_flag_suspect'); tconf = 'low'
        elif re.search(r'παιδικ', t): ptype = 'Παιδικό'
        elif re.search(r'γλαστρ|φυτ', t) and h is not None and h >= 70 and k in LOW_ARCH | {'trapezi-mpar-psilo'}:
            ptype, tconf = 'Τραπέζι γλαστρών', 'low'; reasons.append('pending_12_planters')
        elif k == 'trapezi-fagitoy-epekteinomeno' and h is not None and h >= 90:
            ptype, tconf = 'Τραπεζαρία', 'medium'; reasons.append('height_implausible')  # το ανοιχτό μήκος διαβάστηκε ως ύψος
        elif h is not None and h >= 90:
            ptype = 'Bar/counter'
            if k != 'trapezi-mpar-psilo': reasons.append('type_moved_by_height'); tconf = 'medium'
            if h < 100: reasons.append('pending_10_bar')
        elif k == 'trapezi-mpar-psilo':
            ptype, tconf = ('Τραπεζαρία', 'low'); reasons += ['bar_low_height', 'type_moved_by_height']
        elif h is not None and h <= 55:
            ptype = 'Βοηθητικό/πλαϊνό' if a <= 50 else 'Τραπεζάκι καθιστικού'
            if k in DINE_TABLE: reasons.append('type_moved_by_height'); tconf = 'medium'
        else:
            if k in LOW_ARCH:  # ύψος 56–89 σε αρχέτυπο χαμηλού: γκρίζα ζώνη
                ptype = 'Βοηθητικό/πλαϊνό' if a <= 50 else 'Τραπεζάκι καθιστικού'; tconf = 'medium'
                if h is not None and h > 65: reasons.append('type_moved_by_height'); tconf = 'low'
            else:
                ptype = 'Τραπέζι για 2' if k == 'trapezi-fagitoy-2-theseon-bistro' else 'Τραπεζαρία'
                if h is not None and 55 < h < 65: tconf = 'medium'
        if filters['extendable'] and not open_cm and k == 'trapezi-fagitoy-epekteinomeno':
            reasons.append('extendable_no_open')
        if h is not None and h > 110 and ptype not in ('Bar/counter', 'Σετ μπαρ', 'Τραπέζι γλαστρών'):
            reasons.append('height_implausible')
        if plastic_only and not is_set: reasons.append('pending_1_plastic')

    # ---- ΚΑΘΙΣΜΑΤΑ ----
    elif k in CHAIR_ARCH:
        ptype = 'Καρέκλα φαγητού'
        if RX_CATER.search(t): excl.append('excl_proposed_catering')
        if RX_LEATHER.search(t): excl.append('excl_proposed_leather')
        if RX_LOUNGE.search(t):
            reasons.append('looks_lounge'); tconf = 'low'
            ptype = 'Καρέκλα σκηνοθέτη' if re.search(r'σκηνοθετ', t) and not re.search(r'σεζλον?γκ|ξαπλωστρ', t) else 'Πολυθρόνα χαλάρωσης'
        if re.search(r'χωρις\s*μπρατσ', t): filters['armrests'] = False
        elif re.search(r'μπρατσ', t): filters['armrests'] = True
        else:
            s = first_sentence(ds, re.compile(r'(?:με|χωρις|και)\s*μπρατσ|μπρατσ\w*\s*(?:και|ξυλιν|ρατ|απο)'))
            if s:
                filters['armrests'] = False if re.search(r'χωρις\s*μπρατσ', norm(s)) else True; ev('armrests', s)
        if filters['armrests']: reasons.append('pending_2_armrests')
        if plastic_only: reasons.append('pending_1_plastic')
        m = re.search(r'\bσετ\s*(\d{1,2})\b|(\d{1,2})\s*(?:τεμ|τμχ)|\bx\s*(\d)\b|(\d)\s*x\s*καρεκλ', t)
        if m and any(m.groups()): reasons.append('pack_of_chairs')
        persons, psrc, pconf = 1, 'type', 'high'
    elif k == 'polythrona-chalarosis':
        ptype = 'Πολυθρόνα χαλάρωσης'
        if re.search(r'καρεκλ', t) and not re.search(r'πολυθρον|lounge|σεζλον?γκ', t):
            tconf = 'medium'; reasons.append('looks_dining_chair')  # founder 13/12: οι περισσότερες είναι χαλάρωσης — ΔΕΝ μεταφέρονται
        if re.search(r'παραλι|πτυσσ', t): reasons.append('looks_lounge'); tconf = 'low'
        if RX_LEATHER.search(t): excl.append('excl_proposed_leather')
        persons, psrc, pconf = 1, 'type', 'high'
    elif k == 'polythrona-skinotheti':
        ptype = 'Καρέκλα σκηνοθέτη'
        if re.search(r'σκελετ', t): excl.append('excl_proposed_frame')
        if re.search(r'σεζλον?γκ|ξαπλωστρ', t): ptype, tconf = 'Σεζλόνγκ / ξαπλώστρα', 'low'; reasons.append('type_moved_by_title')
        persons, psrc, pconf = 1, 'type', 'high'
    elif k == 'kremasti-polythrona-me-vasi':
        ptype = 'Κρεμαστή'
        s = first_sentence(ds, re.compile(r'χωριστα|ξεχωριστα|πωλειται\s*χωρις|δεν\s*περιλαμβανει\w*\s*(?:την\s*)?βαση'))
        s2 = first_sentence(ds, re.compile(r'αλυσιδ|κριχ|αναρτησ|ταβανι|κρεμαστ\w*\s*απο'))
        s3 = first_sentence(ds, re.compile(r'βαση\s*(?:και|της|απο|μεταλλικ)|μεταλλικη\s*βαση|(?:με|εχει)\s*βαση'))
        if s: filters['base'] = 'sold_separately'; ev('base', s)
        elif s2: filters['base'] = 'hanging'; ev('base', s2)
        elif s3: filters['base'] = 'with_base'; ev('base', s3)
        else:
            reasons.append('base_unknown')
            if h and h >= 196: ev('base', f'Ύψος {h:.0f} εκ. ≥196 — πιθανώς με βάση (ένδειξη, όχι απόδειξη)')
        persons, psrc, pconf = 1, 'type', 'high'
    elif k == 'skampo':
        ptype = 'Σκαμπό'
        if re.search(r'υποποδι', t): ptype, tconf = 'Υποπόδιο / πουφ', 'medium'; reasons.append('type_moved_by_title')
        if h and (h >= 70 or (adjustable and h >= 60)):  # founder 13/12: «μπαρ» από 70 εκ. και πάνω (60–69 = πάγκου κουζίνας)
            ptype, tconf = 'Σκαμπό bar', 'medium'; reasons.append('type_moved_by_height')
        if a > 50 and ptype == 'Υποπόδιο / πουφ': reasons.append('stool_like_table'); tconf = 'low'
        if re.search(r'μπανι', t) or re.search(r'μπανιου', norm(url) + norm(photo)): excl.append('excl_proposed_bathroom')
        persons, psrc, pconf = 1, 'type', 'high'
    elif k == 'skampo-mpar':
        ptype = 'Σκαμπό bar'
        if h is not None and not (h >= 70 or (adjustable and h >= 60)): ptype, tconf = 'Σκαμπό', 'medium'  # founder 13/12
        persons, psrc, pconf = 1, 'type', 'high'
    elif k in ('poyf', 'poyf-polythrona', 'xaplostra-lounge-seiras'):
        ptype = 'Υποπόδιο / πουφ'
        if re.search(r'daybed|κρεβατ|ανακλιντρ', t): ptype, tconf = 'Σεζλόνγκ / ξαπλώστρα', 'low'; reasons.append('type_moved_by_title')
        if k == 'xaplostra-lounge-seiras':
            reasons.append('pending_5_pouf_lounge')
            if not re.search(r'πουφ', t): ptype, tconf = 'Σεζλόνγκ / ξαπλώστρα', 'low'
        if a > 50 and k == 'poyf-polythrona' and h and h < 50: reasons.append('stool_like_table'); tconf = 'low'
        persons, psrc, pconf = 1, 'type', 'high'

    # ---- ΚΑΝΑΠΕΔΕΣ / ΠΑΓΚΑΚΙΑ ----
    elif k in ('dithesios-kanapes', 'trithesios-kanapes'):
        ptype = 'Καναπές'; persons, psrc, pconf = (2 if k.startswith('di') else 3), 'archetype', 'medium'
        if re.search(r'ανακλιντρ|σεζλον?γκ|ξαπλωστρ', t):
            ptype, tconf, persons, psrc = 'Σεζλόνγκ / ξαπλώστρα', 'low', 1, 'title'; reasons.append('pending_4_daybed')
    elif k in ('goniaki-synthesi', 'module-gonias-kanapes'):
        ptype = 'Γωνιακός / module'
        if merch == 'La Redoute':  # ΑΠΟΦΑΣΗ founder 12/12: και οι 61 La Redoute γωνιακοί βγαίνουν (όχι κρίση ανά λέξη)
            ptype = 'Εκτός'; reasons.append('excluded_decided')
    elif k in BENCH_ARCH:
        ptype = 'Παγκάκι'
        filters['back'] = True if k.startswith('pagkaki-me-plati') else (False if k == 'pagkos-choris-plati' else None)
        if re.search(r'χωρις\s*πλατη', t): filters['back'] = False
        if k == 'pagkaki-me-stegastro' or RX_ARCH.search(t): excl.append('excl_proposed_arch')
        if re.search(r'αλυσιδ|περιστρεφομεν|κουνι|κρεμαστ', t): reasons.append('not_standard_bench'); tconf = 'low'
        if re.search(r'πικ.?νικ|picnic|gabion|συρματοκιβ|γκαμπιον', t): reasons.append('not_standard_bench'); tconf = 'low'
        if k == 'pagkaki-ptyssomeno' and re.search(r'πολυθρον|καρεκλ', t): reasons.append('type_moved_by_title'); tconf = 'low'
        if re.search(r'2\s*θεσι|διθεσι', t): persons, psrc, pconf = 2, 'title', 'medium'
        elif re.search(r'3\s*θεσι|τριθεσι', t): persons, psrc, pconf = 3, 'title', 'medium'

    # ---- ΑΠΟΘΗΚΕΥΣΗ ----
    elif k in ('mpaoylo-kathisma', 'mpaoylo-epifaneia'):
        ptype = 'Μπαούλο'; reasons.append('pending_6_chest')
        s = first_sentence(ds, re.compile(r'καθισμ|πακο\b|πάγκο|bench'))
        if s: filters['seat'] = True; ev('seat', s)
        if re.search(r'ντουλαπ', t): tconf = 'medium'
    elif k == 'mpaoylo-ntoylapi-psilo':
        ptype = 'Ντουλάπα ψηλή'
        if re.search(r'γλαστρ|φυτ', t): ptype, tconf = 'Τραπέζι γλαστρών', 'low'; reasons.append('pending_12_planters')
        elif h is not None and h < 100: ptype, tconf = 'Ντουλάπι χαμηλό', 'medium'; reasons.append('type_moved_by_height')
    elif k == 'konsola':
        if re.search(r'κονσολ', t) and b <= 40 and h is not None and 65 <= h <= 90: ptype = 'Κονσόλα'
        elif re.search(r'γλαστρ|φυτ', t): ptype, tconf = 'Τραπέζι γλαστρών', 'low'; reasons += ['real_console_check', 'pending_12_planters']
        else: ptype, tconf = 'Ντουλάπι χαμηλό', 'medium'; reasons.append('real_console_check')
    else:
        ptype, tconf = 'Εκτός', 'low'

    if ptype in NOT_IN_DRAFT and 'pending_11_base' not in reasons and 'pending_12_planters' not in reasons:
        reasons.append('type_not_in_draft')

    # ---- ΣΕΤ: αριθμός ατόμων (ΜΟΝΟ σετ τραπεζαρίας· τίτλος/περιγραφή/«τμχ», όχι AI) ----
    pieces_list = []
    scope = 'single'
    if ptype and ptype.startswith('Σετ'):
        scope = 'set_table_only_unconfirmed'
        gs = [g for g in RX_DIM.findall(fixx(name))]
        if len(gs) >= 2:
            scope = 'set_pieces_in_title'
            pieces_list = [['x'.join(x for x in g if x)] for g in gs]
        elif len(set(RX_DIM.findall(fixx(desc)))) >= 2 and desc:
            scope = 'set_pieces_in_description'
        if ptype == 'Σετ τραπεζαρίας':
            if re.search(r'παγκακ', t): reasons.append('set_has_bench')
            m = RX_CHAIRS.search(t)
            n = to_n(m.group(1)) if m else None
            if n and 1 <= n <= 12: persons, psrc, pconf = n, 'title', 'high'; ev('persons', f'Τίτλος: «{name[:140]}»')
            else:
                for s in ds:
                    sn = norm(s)
                    m = RX_CHAIRS.search(sn)
                    if m and to_n(m.group(1)) and 1 <= to_n(m.group(1)) <= 12:
                        persons, psrc = to_n(m.group(1)), 'description'
                        pconf = 'high' if re.search(r'περιλαμβ|περιεχ|\bσετ\b|συσκευασια|αποτελειται', sn) else 'medium'
                        ev('persons', s[:240]); break
            if persons is None:
                m = RX_PIECES.search(t)
                if m and 3 <= int(m.group(1)) <= 13 and not reasons.count('set_has_bench'):
                    persons, psrc, pconf = int(m.group(1)) - 1, 'pieces-1', 'low'; ev('persons', f'Τίτλος: «{name[:140]}» ({m.group(1)} τεμάχια − 1 τραπέζι)')
            if persons is None: reasons.append('persons_unknown')
            elif pconf in ('low', 'medium'): reasons.append('persons_low_conf')
            if persons is not None and pconf == 'high' and set_seats and int(set_seats) != persons:
                reasons.append('persons_mismatch_base')

    # ---- γενικοί έλεγχοι δεδομένων ----
    if not photo: reasons.append('no_photo')
    elif RX_PHOTO_BAD.search(photo): reasons.append('photo_unloadable')
    if ptype in ('Καναπές', 'Πολυθρόνα χαλάρωσης', 'Σεζλόνγκ / ξαπλώστρα', 'Υποπόδιο / πουφ', 'Γωνιακός / module') and RX_INDOOR_FAB.search(t):
        reasons.append('indoor_words')
    if desc and RX_INDOOR_DESC.search(dn) and not RX_OUTDOOR.search(dn) and ptype != 'Εκτός' and 'indoor_words' not in reasons:
        reasons.append('indoor_description'); ev('indoor', first_sentence(ds, RX_INDOOR_DESC))
    if adjustable and ptype not in ('Εκτός',): reasons.append('adjustable_height')
    if k != 'trapezi-fagitoy-epekteinomeno':  # ορισμός του ελέγχου: ύψος βάσης ≠ 3ο νούμερο του (πρώτου) τίτλου διαστάσεων
        g3 = [g for g in RX_DIM.findall(fixx(name)) if g[2]]
        if g3 and h is not None and abs(h - float(g3[0][2].replace(',', '.'))) > 0.6:
            reasons.append('height_title_mismatch')
    if filters['folding'] and not (shape == 'folding' or k in ('karekla-fagitoy-ptyssomeni', 'pagkaki-ptyssomeno')):
        ev('folding', first_sentence(ds, RX_FOLD))

    reasons += excl
    reasons = list(dict.fromkeys(reasons))
    # ταξινόμηση ύψους (μόνο τραπέζια/σκαμπό)
    hc = None
    if ptype in ('Τραπεζαρία', 'Τραπέζι για 2', 'Κρεμαστό μπαλκονιού', 'Bar/counter', 'Τραπεζάκι καθιστικού', 'Βοηθητικό/πλαϊνό', 'Παιδικό') and h:
        hc = 'χαμηλό ≤55' if h <= 55 else ('κανονικό 56–89' if h < 90 else ('πάγκου 90–99' if h < 100 else 'μπαρ ≥100'))
    elif ptype == 'Σκαμπό bar' and h:
        hc = 'μπαρ' if h >= 75 else 'ύποπτο <75'
    uses, ubasis = USES.get(ptype, ([], '—'))
    rec = {
        'key': key, 'merchant': merch, 'id': pid, 'name': name, 'price': price, 'url': url, 'photo': photo, 'brand': brand,
        'old_archetype': k, 'old_shape': shape, 'old_set_seats': int(set_seats) if set_seats else 0, 'open_cm': open_cm or 0,
        'footprint_cm': [a, b], 'height_cm': h,
        'group': GROUP.get(ptype, 'Εκτός'), 'type': ptype, 'type_conf': tconf, 'uses': uses, 'uses_basis': ubasis,
        'is_set': bool(ptype and ptype.startswith('Σετ')),
        'persons': persons, 'persons_source': psrc, 'persons_conf': pconf,
        'height_class': hc, 'adjustable_height': adjustable or None,
        'footprint_scope': scope, 'set_pieces': pieces_list or None,
        'filters': filters, 'has_description': bool(desc),
        'excluded': 'decided' if ptype == 'Εκτός' and 'excluded_decided' in reasons else ('proposed' if excl else None),
        'reasons': reasons, 'evidence': evidence,
    }
    seat_rules(rec, k, t)
    table_rules(rec)
    sofa_rules(rec, k, t)
    set_rules(rec, t)
    plastic_rules(rec)
    if rec['type'] in ('Ντουλάπα ψηλή', 'Ντουλάπι χαμηλό') and re.search(r'μπαουλ', t):  # founder 13/12: «μπαούλο» στον τίτλο = μπαούλο (π.χ. με καφασωτό 160 εκ.)
        rec['type'] = 'Μπαούλο'; rec['group'] = GROUP['Μπαούλο']; rec['uses'], rec['uses_basis'] = USES['Μπαούλο']
    if rec['merchant'] == 'Aithrio':  # Aithrio: Π×Υ×Β — το ύψος είναι το 2ο νούμερο, η βάση το έχει σωστά
        rec['reasons'] = [c for c in rec['reasons'] if c != 'height_title_mismatch']
    rec['priority'] = min([R[c][0] for c in rec['reasons']], default=None)
    for so in series_ov:  # αποφάσεις founder ανά σειρά
        if so.get('merchant') in (None, merch) and re.search(so['match'], name, re.I):
            if so.get('type'): rec['type'], rec['type_conf'] = so['type'], 'high'; rec['group'] = GROUP.get(so['type'], rec['group']); rec['uses'], rec['uses_basis'] = USES.get(so['type'], ([], '—'))
            if so.get('director'): rec['filters']['director'] = True
            rec['override'] = so; rec['priority'] = None
    if key in overrides:
        o = overrides[key]
        for f in ('type', 'persons', 'height_cm', 'footprint_cm'):
            if f in o: rec[f] = o[f]
        if o.get('type'): rec['group'] = GROUP.get(o['type'], rec['group']); rec['uses'], rec['uses_basis'] = USES.get(o['type'], ([], '—'))
        if 'exclude' in o: rec['excluded'] = 'founder' if o['exclude'] else None
        rec['override'] = o; rec['priority'] = None
    return rec

recs = [classify(k, r) for k, rows in cat.items() for r in rows]
json.dump({'meta': {'generated': datetime.datetime.now().isoformat(timespec='seconds'), 'source': 'code/catalog.json',
                     'note': 'ΑΝΤΙΓΡΑΦΟ με νέα πεδία — δεν έχει αλλάξει ο κατάλογος ή ο κώδικας. Οι τύποι είναι προτάσεις του πρόχειρου.',
                     'count': len(recs), 'reasons': {c: v[1] for c, v in R.items()}}, 'products': recs},
          open(os.path.join(OUT, 'catalog_typoi.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

# ---------- ουρά ελέγχου ----------
queue = sorted([r for r in recs if r['priority']], key=lambda r: (r['priority'], r['type'] or '', r['old_archetype'], r['price']))
with open(os.path.join(OUT, 'ouras_elegxou.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['προτεραιότητα', 'έμπορος|id', 'προϊόν', 'τιμή', 'σημερινό αρχέτυπο', 'προτεινόμενος τύπος', 'βεβαιότητα', 'άτομα', 'ύψος', 'αποτύπωμα',
                'λόγοι ελέγχου', 'απόδειξη', 'φωτογραφία', 'σελίδα καταστήματος', 'ΑΠΟΦΑΣΗ founder'])
    for r in queue:
        w.writerow([r['priority'], r['key'], r['name'], f"{r['price']:.2f}", r['old_archetype'], r['type'], r['type_conf'],
                    r['persons'] if r['persons'] is not None else '', r['height_cm'], f"{r['footprint_cm'][0]:.0f}×{r['footprint_cm'][1]:.0f}",
                    ' · '.join(R[c][1] for c in r['reasons']), ' | '.join(e['text'] for e in r['evidence'])[:400], r['photo'], r['url'], ''])

# ---------- σύνοψη ----------
cnt_type = collections.Counter((r['group'], r['type']) for r in recs)
cnt_reason = collections.Counter(c for r in recs for c in r['reasons'])
cross = collections.defaultdict(collections.Counter)
for r in recs: cross[r['old_archetype']][r['type']] += 1
L = [f'# Τύποι & χρήσεις — αντίγραφο καταλόγου (βήμα 2)', '',
     f'Παράγεται από `docs/build_typoi.py` · {datetime.date.today().isoformat()} · **{len(recs)} προϊόντα** από `code/catalog.json`. '
     'Ο κατάλογος και ο κώδικας ΔΕΝ άλλαξαν. Οι τύποι είναι **προτάσεις** του πρόχειρου (`docs/typoi_kai_xriseis_proxeiro.md`), όχι αποφάσεις.', '',
     '## Αρχεία', '', '| Αρχείο | Τι είναι |', '| --- | --- |',
     '| `docs/typoi/catalog_typoi.json` | Το αντίγραφο: ένα αντικείμενο ανά προϊόν με τα νέα πεδία |',
     '| `docs/typoi/ouras_elegxou.csv` | Ουρά ελέγχου, ταξινομημένη κατά προτεραιότητα· η τελευταία στήλη είναι για την απόφασή σου |',
     '| `docs/typoi/overrides.json` | Αποφάσεις του founder ανά `έμπορος|id` — ό,τι μπει εδώ δεν ξαναρωτιέται |', '',
     '## Νέα πεδία', '', '| Πεδίο | Τι κρατά |', '| --- | --- |',
     '| `group`, `type` | Ομάδα και τύπος (πρόταση) · `type_conf` = high/medium/low |',
     '| `uses`, `uses_basis` | Χρήσεις από τον πίνακα §3 (`§3`) ή δική μου επέκταση (`ext`) |',
     '| `persons`, `persons_source`, `persons_conf` | Πραγματικός αριθμός ατόμων: ΜΟΝΟ σετ τραπεζαρίας (καρέκλες από τίτλο/περιγραφή/τεμάχια), καθίσματα (1), καναπέδες (2/3). Σκέτα τραπέζια: κανένα |',
     '| `height_cm`, `height_class`, `adjustable_height` | Ύψος και κατηγορία ύψους (τραπέζια, σκαμπό bar) |',
     '| `footprint_cm`, `footprint_scope`, `set_pieces` | Αποτύπωμα· στα σετ: `set_pieces_in_title` (≥2 ομάδες διαστάσεων), `set_table_only_unconfirmed` (δεν επιβεβαιώνεται το σύνολο) |',
     '| `filters` | folding · extendable · stackable · armrests · back · base · υλικό · χρώμα · tier |',
     '| `evidence` | Πρόταση-απόδειξη από τίτλο/περιγραφή ανά πεδίο |',
     '| `excluded`, `reasons`, `priority` | `decided` = απόφαση founder, `proposed` = πρόταση· οι κωδικοί λόγων ελέγχου |', '',
     '## Προϊόντα ανά ομάδα και τύπο', '', '| Ομάδα | Τύπος | Προϊόντα |', '| --- | --- | --- |']
for (g, t), n in sorted(cnt_type.items(), key=lambda x: (x[0][0], -x[1])): L.append(f'| {g} | {t} | {n} |')
L += ['', '## Ουρά ελέγχου', '', f'**{len(queue)} προϊόντα** στην ουρά (από {len(recs)}). Προτεραιότητες: 1 = αβέβαιος τύπος ή πρόταση αποκλεισμού · 2 = ύποπτο λάθος που επηρεάζει το «χωράει» · 3 = πληροφορία που λείπει · 4 = περιμένει απόφαση.', '',
      '| Προτεραιότητα | Προϊόντα στην ουρά |', '| --- | --- |']
for p in (1, 2, 3, 4): L.append(f'| {p} | {sum(1 for r in queue if r["priority"] == p)} |')
L += ['', '#### Λόγοι ελέγχου', '', '| Κωδικός | Προτεραιότητα | Τι σημαίνει | Προϊόντα |', '| --- | --- | --- | --- |']
for c, n in sorted(cnt_reason.items(), key=lambda x: (R[x[0]][0], -x[1])): L.append(f'| `{c}` | {R[c][0]} | {R[c][1]} | {n} |')
L += ['', '## Από σημερινό αρχέτυπο σε προτεινόμενο τύπο', '', '| Σημερινό αρχέτυπο | Προτεινόμενοι τύποι (πλήθος) |', '| --- | --- |']
for k, c in sorted(cross.items(), key=lambda x: -sum(x[1].values())):
    L.append(f'| `{k}` ({sum(c.values())}) | ' + ' · '.join(f'{t} {n}' for t, n in c.most_common()) + ' |')
sets_d = [r for r in recs if r['type'] == 'Σετ τραπεζαρίας']
src = collections.Counter(r['persons_source'] for r in sets_d)
L += ['', '## Σετ τραπεζαρίας — από πού βγήκε το Ν', '', '| Πηγή | Σετ |', '| --- | --- |']
for s_, n in src.most_common(): L.append(f'| {s_} | {n} |')
L += [f'| **Σύνολο** | **{len(sets_d)}** |', '']
p1 = [r for r in sets_d if r['persons_source'] == 'pieces-1' and r['old_set_seats']]
agree = sum(1 for r in p1 if r['persons'] == r['old_set_seats'])
L += [f'Από τα {len(p1)} σετ με Ν από «τεμάχια − 1», τα {agree} συμφωνούν με το `set_seats` της βάσης και τα {len(p1) - agree} διαφωνούν (δεν μπαίνουν στο «διαφωνία βάσης» — η εκτίμηση είναι χαμηλής βεβαιότητας).', '']
chk = [('La Redoute γωνιακοί εκτός', sum(1 for r in recs if 'excluded_decided' in r['reasons']), 61),
       ('Πραγματικές κονσόλες', sum(1 for r in recs if r['type'] == 'Κονσόλα'), 4),
       ('Κονσόλα: όχι κονσόλα', cnt_reason['real_console_check'], 36),
       ('Επεκτεινόμενα χωρίς ανοιχτό', cnt_reason['extendable_no_open'], 7),
       ('Φωτό που δεν φορτώνουν', cnt_reason['photo_unloadable'], 7),
       ('Ύψος ≠ 3ο νούμερο τίτλου', cnt_reason['height_title_mismatch'], 91),
       ('Δερμάτινα Supergreens', cnt_reason['excl_proposed_leather'], 4),
       ('Μπαρ ύψους 90–99', cnt_reason['pending_10_bar'], 7),
       ('Ανάκλιντρα La Redoute', cnt_reason['pending_4_daybed'], 6),
       ('Πουφ «ξαπλώστρα lounge»', cnt_reason['pending_5_pouf_lounge'], 8)]
L += ['## Έλεγχος έναντι των ευρημάτων του STATUS', '', '| Έλεγχος | Εδώ | STATUS |', '| --- | --- | --- |']
L += [f'| {a} | {b} | {c} |' for a, b, c in chk] + ['']
open(os.path.join(OUT, 'synopsi.md'), 'w', encoding='utf-8').write('\n'.join(L))
print(len(recs), 'προϊόντα ·', len(queue), 'στην ουρά')
print(collections.Counter(r['priority'] for r in recs if r['priority']))
for c, n in sorted(cnt_reason.items(), key=lambda x: (R[x[0]][0], -x[1])): print(f'{c:24s} {R[c][0]} {n}')
