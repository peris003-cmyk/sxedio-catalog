# Έλεγχοι πριν τη δημοσίευση. Αποτυχία → exit 1 → μένει ο χθεσινός κατάλογος.
# Χρήση: python3 check_publish.py <νέος_φάκελος_code> <φάκελος_δημοσίευσης>
import json, os, sys
NEW, PUB = sys.argv[1], sys.argv[2]
BOX_DROP = float(os.environ.get('SXEDIO_BOX_DROP', '0.15'))
FORCE = os.environ.get('SXEDIO_GATE') == '0'
err = []
new = json.load(open(os.path.join(NEW, 'catalog.json'), encoding='utf-8'))
for f in ('sizes.json', 'ranges.json'): json.load(open(os.path.join(NEW, f), encoding='utf-8'))
n = 0
for k, v in new.items():
    for x in v:
        n += 1
        if not (x[4] and x[5] and x[4] > 0 and x[5] > 0): err.append(f'χωρίς διαστάσεις: {x[1]} {x[0]}')
        if not (x[7] and x[7] > 0): err.append(f'χωρίς τιμή: {x[1]} {x[0]}')
        if not str(x[8]).startswith('http') or not str(x[9]).startswith('http'): err.append(f'χωρίς link/φωτό: {x[1]} {x[0]}')
if n < 1000: err.append(f'πολύ λίγα προϊόντα: {n}')
old_p = os.path.join(PUB, 'catalog.json')
drops = []
if os.path.exists(old_p):
    old = json.load(open(old_p, encoding='utf-8'))
    for k, v in old.items():
        a, b = len(v), len(new.get(k, []))
        if a >= 10 and (a - b) / a > BOX_DROP: drops.append(f'{k}: {a} → {b}')
L = [f'Έλεγχοι: {n} προϊόντα σε {len(new)} κουτιά']
if drops: L.append('Κουτιά με πτώση > {:.0%}: '.format(BOX_DROP) + ' · '.join(drops) + (' (ΑΠΟΔΕΚΤΟ: εκκίνηση)' if FORCE else ''))
if err: L.append(f'Σφάλματα ({len(err)}): ' + ' · '.join(err[:10]))
print('\n'.join(L))
open(os.path.join(NEW, 'checks.md'), 'w', encoding='utf-8').write('\n\n'.join(L) + '\n')
sys.exit(1 if err or (drops and not FORCE) else 0)
