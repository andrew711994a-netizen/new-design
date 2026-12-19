#!/usr/bin/env bash
# Χρήση: pdf_find.sh ΑΡΧΕΙΟ.pdf "λέξη|φράση" [γραμμές_γύρω=1]
# Δείχνει μόνο τις γραμμές του PDF που ταιριάζουν (και σελίδα), αντί για όλο το έγγραφο.
set -euo pipefail
f="$1"; pat="$2"; ctx="${3:-1}"
pages=$(pdfinfo "$f" 2>/dev/null | awk '/^Pages:/{print $2}')
for ((p=1; p<=${pages:-1}; p++)); do
  pdftotext -layout -f "$p" -l "$p" "$f" - | grep -inE -C "$ctx" -- "$pat" | sed "s/^/σ.$p: /" || true
done
