#!/usr/bin/env python3
"""Μετατρέπει απλό κείμενο σε HTML σώμα email του γραφείου + υπογραφή.
Ο Claude γράφει ΜΟΝΟ το κείμενο· η υπογραφή μπαίνει από αρχείο (δεν ξαναγράφεται = λιγότερα tokens).

Χρήση:  build_html.py ΚΕΙΜΕΝΟ.txt [--seasonal] > email.html
        echo "κείμενο" | build_html.py - [--seasonal]
Κανόνες κειμένου:
  - κενή γραμμή = νέα παράγραφος
  - διαδοχικές γραμμές = <br /> μέσα στην ίδια παράγραφο
  - γραμμές που ξεκινούν με "- " = λίστα με κουκκίδες
  - γραμμές που ξεκινούν με "1. ", "2. " = αριθμημένη επικεφαλίδα
"""
import html, re, sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = "font-family:Aptos,Calibri,Helvetica,sans-serif; font-size:12pt; color:#000000"
P = f'<p style="margin:0 0 12pt 0; {FONT}">'
LIST = f'style="margin-top:0; margin-bottom:12pt; {FONT}"'

def block(b):
    lines = [l.rstrip() for l in b.split("\n") if l.strip()]
    if all(l.lstrip().startswith("- ") for l in lines):
        return f"<ul {LIST}>" + "".join(f"<li>{html.escape(l.lstrip()[2:])}</li>" for l in lines) + "</ul>"
    m = re.match(r"^(\d+)\.\s+(.*)$", lines[0]) if len(lines) == 1 else None
    if m:
        return f'<ol start="{m.group(1)}" {LIST}><li>{html.escape(m.group(2))}</li></ol>'
    return P + "<br />".join(html.escape(l) for l in lines) + "</p>"

def main(a):
    if not a:
        print(__doc__); return 1
    src = sys.stdin.read() if a[0] == "-" else Path(a[0]).read_text(encoding="utf-8")
    seasonal = "--seasonal" in a
    body = "".join(block(b) for b in re.split(r"\n\s*\n", src.strip()) if b.strip())
    sig_file = ASSETS / "signature.html"
    if not sig_file.exists():
        sys.stderr.write("Λείπει το assets/signature.html (δεν μπαίνει στο repo). "
                         "Αντέγραψε την υπογραφή από ένα απεσταλμένο email του γραφείου, "
                         "με {{SEASONAL}} στη θέση της ευχής. Πρότυπο: signature.example.html\n")
        sig_file = ASSETS / "signature.example.html"
    sig = sig_file.read_text(encoding="utf-8").strip()
    sig = sig.replace("{{SEASONAL}}", (ASSETS / "seasonal.html").read_text(encoding="utf-8").strip() if seasonal else "")
    sys.stdout.write(body + sig + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
