#!/usr/bin/env python3
"""Διαβάζει ισοζύγια (PDF από ACADEMIA) και βγάζει ΜΟΝΟ τα ποσά που χρειάζεται
το email «Ενημέρωση καθαρής θέσης». Έτσι ο Claude δεν διαβάζει ολόκληρο το PDF.

Χρήση:
  isozygio.py ΑΡΧΕΙΟ.pdf [...]          -> JSON ανά αρχείο
  isozygio.py --email ΑΡΧΕΙΟ.pdf        -> έτοιμο κείμενο email (σώμα, χωρίς υπογραφή)
  isozygio.py --table ΦΑΚΕΛΟΣ/*.pdf     -> πίνακας για μαζικό έλεγχο
"""
import json, re, subprocess, sys

NUM = r"-?[\d.]+,\d{2}"

def to_float(s):
    return float(s.replace(".", "").replace(",", ".")) if s else None

def fmt(x):
    s = f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s

def text_of(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True,
                          text=True, check=True).stdout

def row(txt, label):
    m = re.search(rf"^\s*{re.escape(label)}[^\n]*$", txt, re.M)
    if not m:
        return None, None
    nums = re.findall(NUM, m.group(0))
    line = m.group(0)
    # Αν υπάρχει μόνο ένας αριθμός, κρίνουμε τη στήλη από τη θέση του (μήνας ή από 01/01)
    if len(nums) == 1:
        hdr = re.search(r"Μήνας\s+Από 01/01", txt)
        col_split = None
        if hdr:
            hl = txt[txt.rfind("\n", 0, hdr.start()) + 1:hdr.end()]
            col_split = hl.find("Από 01/01") - 4
        pos = line.rfind(nums[0])
        if col_split is not None and pos >= col_split:
            return None, to_float(nums[0])
        return to_float(nums[0]), None
    return (to_float(nums[0]) if nums else None, to_float(nums[1]) if len(nums) > 1 else None)

def parse(path):
    t = text_of(path)
    head = t.splitlines()[:2]
    d = {"αρχείο": path}
    m = re.search(r"ΙΣΟΖΥΓΙΟ ΛΟΓΑΡΙΑΣΜΩΝ\s*·\s*(.+)", head[0] if head else "")
    d["μήνας_κείμενο"] = m.group(1).strip() if m else None
    if len(head) > 1:
        parts = [p.strip() for p in head[1].split("·")]
        d["επωνυμία"] = parts[0] if parts else None
        am = re.search(r"ΑΦΜ\s*(\d{9})", head[1]); d["αφμ"] = am.group(1) if am else None
        pm = re.search(r"Περίοδος\s*(\d\d/\d\d/\d{4})–(\d\d/\d\d/\d{4})", head[1])
        if pm:
            d["έως"] = pm.group(2); d["περίοδος"] = pm.group(2)[3:]
    for key, label in [("έσοδα", "Έσοδα (7x)"), ("έξοδα", "Αγορές και έξοδα"),
                       ("αποτέλεσμα", "Αποτέλεσμα (χωρίς αποσβέσεις)"),
                       ("φπα_εκροών", "ΦΠΑ εκροών"), ("φπα_εισροών", "ΦΠΑ εισροών")]:
        mo, cum = row(t, label)
        d[key + "_μήνα"] = mo; d[key + "_01_01"] = cum
    # ΦΠΑ προς απόδοση / πιστωτικό
    m = re.search(rf"ΦΠΑ (προς απόδοση|πιστωτικό|προς επιστροφή)[^\n]*?({NUM})", t)
    if m:
        v = to_float(m.group(2))
        if "απόδοση" not in m.group(1):
            v = -abs(v)
        d["φπα_μήνα"] = v
    else:
        fo = d.get("φπα_εκροών_μήνα") or 0; fi = d.get("φπα_εισροών_μήνα") or 0
        d["φπα_μήνα"] = round(fo - fi, 2)
    return d

def email(d):
    per = d.get("περίοδος", "??/????"); until = d.get("έως", "??/??/????")
    v = d.get("φπα_μήνα") or 0
    if v > 0:   fpa = f"Το ΦΠΑ της περιόδου {per} είναι χρεωστικό {fmt(v)} €."
    elif v < 0: fpa = f"Το ΦΠΑ της περιόδου {per} είναι πιστωτικό {fmt(v)} €."
    else:       fpa = f"Το ΦΠΑ της περιόδου {per} είναι μηδενικό."
    r = d.get("αποτέλεσμα_01_01") or 0
    word = "κέρδη" if r >= 0 else "ζημιά"
    return "\n\n".join([
        "Καλησπέρα,",
        f"σας ενημερώνουμε ότι ολοκληρώθηκαν οι καταχωρήσεις της περιόδου {per}.",
        fpa,
        f"Η θέση-{word} της επιχείρησης έως {until} είναι {'- ' if r < 0 else ''}{fmt(r)} € (χωρίς αποσβέσεις).",
        f"Σας επισυνάπτουμε το ισοζύγιο λογαριασμών του μήνα {per} (μήνας και προοδευτικά από 01/01).",
    ])

def main(a):
    if not a:
        print(__doc__); return 1
    mode = None
    if a[0] in ("--email", "--table"):
        mode, a = a[0], a[1:]
    rows = []
    for p in a:
        try:
            rows.append(parse(p))
        except Exception as e:
            rows.append({"αρχείο": p, "σφάλμα": str(e)})
    if mode == "--email":
        for d in rows:
            print(f"### {d.get('επωνυμία')} ({d.get('αφμ')})\n{email(d)}\n")
    elif mode == "--table":
        print("Επωνυμία | ΑΦΜ | Περίοδος | ΦΠΑ μήνα | Θέση από 01/01")
        for d in rows:
            if "σφάλμα" in d:
                print(f"ΣΦΑΛΜΑ {d['αρχείο']}: {d['σφάλμα']}"); continue
            print(f"{d.get('επωνυμία')} | {d.get('αφμ')} | {d.get('περίοδος')} | "
                  f"{d.get('φπα_μήνα')} | {d.get('αποτέλεσμα_01_01')}")
    else:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
