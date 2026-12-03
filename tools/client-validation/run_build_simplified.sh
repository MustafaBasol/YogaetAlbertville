#!/usr/bin/env bash
# Usage: run_build_simplified.sh <pages.json> <data.json> <dossier_sortie_temp>
set -euo pipefail
cd "$(dirname "$0")"
P=$1; D=$2; O=$3
SH=../../docs/client-validation/screenshots
N=Yoga-et-Vie-Albertville-Validation-Simplifiee
mkdir -p "$O"; rm -f "$O/pages_toc_s.json"
for pass in 1 2 3; do
  python3 build_simplified.py "$P" "$D" "$SH" "$O" "$O/pages_toc_s.json"
  (cd "$O" && soffice --headless --convert-to pdf $N.docx >/dev/null 2>&1)
  python3 toc_pass.py "$O/$N.pdf" "$O/_headings_simplified.json" "$O/pages_toc_s.json"
done
python3 build_simplified.py "$P" "$D" "$SH" "$O" "$O/pages_toc_s.json"
(cd "$O" && soffice --headless --convert-to pdf $N.docx >/dev/null 2>&1)
pdfinfo "$O/$N.pdf" | grep Pages
