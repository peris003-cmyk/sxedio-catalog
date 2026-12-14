#!/usr/bin/env bash
# Λήψη feed με έλεγχο πληρότητας (feed-5, 14/12/2026).
# Αν το feed έχει < 80% των γραμμών αναφοράς, η Linkwise έδωσε μισό αρχείο: περιμένουμε 10′ και ξανά, έως 3 προσπάθειες.
# Μετά τις 3 συνεχίζουμε με ό,τι ήρθε — η πύλη ανά έμπορο (80%) κρατά τα χθεσινά όσων λείπουν.
# Χρήση: pipeline/fetch_feed.sh <έξοδος.csv>   (απαιτεί FEED_URL)
set -uo pipefail
OUT="$1"
REF=$(python3 -c "
import json
try: m = json.load(open('meta.json'))
except Exception: m = {}
# γραμμές αναφοράς = της τελευταίας ΠΛΗΡΟΥΣ ανανέωσης· ποτέ από μισό feed
print(int(m.get('feed_rows_ref') or (m.get('feed_rows', 0) if not m.get('held') else 1300000)))")
count() { python3 -c "
import csv, sys
csv.field_size_limit(1 << 30)
with open(sys.argv[1], encoding='utf-8-sig', newline='', errors='replace') as f: print(sum(1 for _ in csv.reader(f)) - 1)" "$1"; }
for TRY in 1 2 3; do
  if curl -fsSL --retry 3 --retry-delay 30 -o "$OUT" "$FEED_URL"; then
    ROWS=$(count "$OUT")
    echo "Προσπάθεια $TRY: $ROWS γραμμές (αναφορά $REF)"
    if [ $((ROWS * 100)) -ge $((REF * 80)) ]; then echo "FEED_REF=$REF" >> "${GITHUB_ENV:-/dev/null}"; exit 0; fi
    echo "::warning::Ελλιπές feed ($ROWS από ~$REF γραμμές)"
  else
    echo "::warning::Αποτυχία λήψης (προσπάθεια $TRY)"
  fi
  [ $TRY -lt 3 ] && sleep 600
done
echo "::warning::Μετά από 3 προσπάθειες συνεχίζουμε· η πύλη εμπόρου προστατεύει τον κατάλογο"
echo "FEED_REF=$REF" >> "${GITHUB_ENV:-/dev/null}"
test -s "$OUT"
