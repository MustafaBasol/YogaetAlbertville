#!/usr/bin/env bash
# Usage: run_build.sh <pages.json> <data.json> <dossier_sortie_temp>
set -euo pipefail
cd "$(dirname "$0")"
P=$1; D=$2; O=$3
SH=../../docs/client-validation/screenshots
rm -f "$O/pages_toc.json"
for pass in 1 2 3; do
  python3 build_docx.py "$P" "$D" "$SH" "$O" "$O/pages_toc.json"
  (cd "$O" && soffice --headless --convert-to pdf Yoga-et-Vie-Albertville-Validation-des-contenus.docx >/dev/null 2>&1)
  python3 toc_pass.py "$O/Yoga-et-Vie-Albertville-Validation-des-contenus.pdf" "$O/_headings.json" "$O/pages_toc.json"
done
python3 build_docx.py "$P" "$D" "$SH" "$O" "$O/pages_toc.json"
(cd "$O" && soffice --headless --convert-to pdf Yoga-et-Vie-Albertville-Validation-des-contenus.docx >/dev/null 2>&1)
