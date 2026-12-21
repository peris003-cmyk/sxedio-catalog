#!/usr/bin/env bash
# Ανανέωση καταλόγου sxedio: feed → γνωστά προϊόντα → τύποι → σετ → κατάλογος → έλεγχοι → δημοσίευση.
# Χρήση: pipeline/run.sh <feed αρχείο>   (από τη ρίζα του repo)
set -euo pipefail
FEED="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"; cp -r "$ROOT/pipeline/." "$WORK/"
SXEDIO_NEWDIR="$ROOT/pipeline/new" python3 "$WORK/code/refresh_catalog.py" "$FEED" "$WORK/code/catalog_base.json" "$WORK/out"
cp "$WORK/out/catalog_base.json" "$WORK/code/catalog_base.json"
python3 "$WORK/update_descriptions.py" merge "$WORK"                 # φρέσκες περιγραφές πριν τους κανόνες
( cd "$WORK/docs" && python3 build_typoi.py "$WORK" >/dev/null && python3 set_seats_extract.py | tail -1 )
( cd "$WORK/code" && python3 buildCatalog.py catalog_base.json | tail -3 )
( cd "$WORK/code" && python3 variants.py catalog.json groups.json )   # Log 375 · παραλλαγές χρώματος → μία κάρτα
python3 "$WORK/check_publish.py" "$WORK/code" "$ROOT"          # αποτυχία → σταματά εδώ, τίποτα δε δημοσιεύεται
python3 "$WORK/update_descriptions.py" site "$WORK" "$WORK/code"     # περιγραφές για το καλάθι (μόνο προϊόντα μακέτας)
cp "$WORK/code/"{catalog.json,sizes.json,ranges.json,descriptions.json,groups.json} "$ROOT/"
# v35 · χρώμα + υλικό (feed → τίτλος → ετικέτα περιγραφής). Αν αποτύχει, ΔΕΝ μπλοκάρει τη δημοσίευση του καταλόγου
python3 "$WORK/code/attributes.py" "$WORK/code/catalog.json" "$WORK/code/descriptions.json" "$WORK/out/feed_attrs.json" "$ROOT/attributes.json" "$WORK/out/attributes_unmapped.json" > "$WORK/out/attributes_report.md" || { echo "attributes.py απέτυχε — κρατιέται το προηγούμενο attributes.json"; : > "$WORK/out/attributes_report.md"; }
cp "$WORK/out/meta.json" "$ROOT/meta.json"
cp "$WORK/out/logistics.json" "$ROOT/logistics.json"
cp "$WORK/out/extras.json" "$ROOT/extras.json"       # v36 · βάρος + συσκευασία (founder 21/12) — δεν τα διαβάζει ακόμα η εφαρμογή   # v33.3 · παράδοση + μεταφορικά για τη λίστα αγορών
cat "$WORK/out/report.md" "$WORK/code/checks.md" "$WORK/out/attributes_report.md" > "$ROOT/report.md"
cp "$WORK/out/attributes_unmapped.json" "$ROOT/pipeline/new/attributes_unmapped.json" 2>/dev/null || true
cp "$WORK/docs/"product_descriptions{,_clean}.json "$ROOT/pipeline/docs/"
cp "$WORK/code/catalog_base.json" "$ROOT/pipeline/code/catalog_base.json"   # η «χθεσινή» βάση για την επόμενη φορά
echo "ΔΗΜΟΣΙΕΥΤΗΚΕ"
