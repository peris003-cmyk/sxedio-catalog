# Καθαρισμός περιγραφών εμπόρου από το Linkwise feed (v29.11, 14/12/2026).
import re, html
def clean_feed(t):
    """Πρώτο επίπεδο (ίδιο με feed_descriptions_check.py): HTML → κείμενο."""
    t = re.sub(r"(?i)<\s*br\s*/?>|</p>|</li>|</div>|</h\d>", "\n", t or "")
    t = re.sub(r"(?i)<li[^>]*>", "\n- ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"[ \t\xa0]+", " ", t); t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()
def clean_show(t, limit=2500):
    """Για το καλάθι: χωρίς CSS, χωρίς διπλή κωδικοποίηση, Ποιότητα/Διαστάσεις σε δική τους γραμμή, ≤limit."""
    t = re.sub(r"#html-body[^{}]*\{[^{}]*\}", "", t or "")
    for _ in range(2):
        u = html.unescape(t)
        if u == t: break
        t = u
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s*(Ποιότητα|Διαστάσεις)\s*:\s*", r"\n\1: ", t)
    t = re.sub(r"[ \t\xa0]+", " ", t); t = re.sub(r" *\n *", "\n", t); t = re.sub(r"\n{2,}", "\n", t).strip()
    if len(t) > limit:
        cut = t[:limit]; j = max(cut.rfind(". "), cut.rfind(".\n"), cut.rfind("! "))
        t = (cut[:j + 1] if j > limit * 0.6 else cut.rsplit(" ", 1)[0]) + " …"
    return t
def clean_rules(t):
    """Για τους κανόνες (build_typoi, set_seats): χωρίς CSS, στενά κενά → κενό. Ίδιο με το product_descriptions_clean.json."""
    t = re.sub(r"#html-body[^{}]*\{[^{}]*\}", "", t or "")
    return re.sub(r"[   ]", " ", t).strip()
