#!/usr/bin/env python3
"""
Z karet ve složce karty/ sestaví čtyři PDF do složky out/.

  python build.py              všechno
  python build.py M.1          jen karty s tímto kódem (náhledy PNG, PDF se nemění)
  python build.py --znovu      překreslí i karty, které se nezměnily
  python build.py --kontrola   jen kontrola překladů a čísel, nic nekreslí

Potřebuje Javu 11+ a Python 3.9+:  pip install -r requirements.txt
"""
import hashlib, os, re, shutil, subprocess, sys, urllib.request
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

# --- Nastavení ---------------------------------------------------------------
JAZYKY = ("cs", "en")
# část: (název PDF, šířka a výška karty v mm, sloupce, řádky na A4, A4 na šířku)
CASTI = {
    "1_rychle": ("CLS_1_rychle", 105, 148.5, 2, 2, False),
    "2_detail": ("CLS_2_detail", 148.5, 210, 2, 1, True),
}
OKRAJ_MM = 5
PATICKA_MM = 4
PISMO_MIN = 7.5       # pt, menší písmo se ohlásí
PISMO_MAX = 12        # pt, větší už nezvětšovat
PISMO_V_KARTE, DPI = 14, 300   # stejné jako ve styl.puml
ZDROJ = "TCCC 05/2026"

ZDE = Path(__file__).resolve().parent
OUT = ZDE / "out"
NAHLEDY = ZDE / ".nahledy"   # obrázky karet, lze kdykoli smazat
JAR = ZDE / "plantuml.jar"
JAR_URL = "https://github.com/plantuml/plantuml/releases/download/v1.2026.9/plantuml-1.2026.9.jar"
JAR_SHA256 = "aa4a1d06f8911c4b842beff4828dd955be431692b631a312d04c0e9fab9581de"


def karty(jazyk, cast):
    return sorted((ZDE / "karty" / jazyk / cast).glob("*.puml"))


def kod(soubor):
    m = re.search(r'\$karta\("([^"]+)"', soubor.read_text(encoding="utf-8"))
    if not m:
        sys.exit(f"CHYBA: v {soubor} chybí řádek $karta(...)")
    return m.group(1)


def cisla(soubor):
    text = soubor.read_text(encoding="utf-8")
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    return Counter(re.findall(r"\d+(?:\.\d+)?", text))


def kontrola():
    """Stejné karty, stejná stavba a stejná čísla v obou jazycích."""
    chyby = []
    for cast in CASTI:
        cs, en = ({f.name: f for f in karty(j, cast)} for j in JAZYKY)
        for n in sorted(cs.keys() ^ en.keys()):
            chyby.append(f"{cast}/{n}: chybí {'anglická' if n in cs else 'česká'} verze")
        for n in sorted(cs.keys() & en.keys()):
            a, b = cisla(cs[n]), cisla(en[n])
            if a != b:
                chyby.append(f"{cast}/{n}: různá čísla, navíc CZ {dict(a - b)}, navíc EN {dict(b - a)}")
            stavba = [re.findall(r"^\$(\w+)\(", f[n].read_text(encoding="utf-8"), re.M) for f in (cs, en)]
            if stavba[0] != stavba[1]:
                chyby.append(f"{cast}/{n}: jiné pořadí nebo počet řádků v CZ a EN")
    for j in JAZYKY:
        for cast in CASTI:
            for f in karty(j, cast):
                for o in re.findall(r'\$obrazek\("([^"]+)"', f.read_text(encoding="utf-8")):
                    if not (ZDE / "obrazky" / f"{o}.png").exists():
                        chyby.append(f"{j}/{cast}/{f.name}: chybí obrázek {o}.png")
    for ch in chyby:
        print("  !", ch)
    print("Kontrola CZ/EN: " + (f"{len(chyby)} problémů" if chyby else "v pořádku"))
    return not chyby


def priprav_plantuml():
    if not shutil.which("java"):
        sys.exit("CHYBA: chybí Java, stáhněte ji z https://adoptium.net")
    if not JAR.exists():
        print("Stahuji plantuml.jar (asi 30 MB) …")
        urllib.request.urlretrieve(JAR_URL, JAR)
    if hashlib.sha256(JAR.read_bytes()).hexdigest() != JAR_SHA256:
        sys.exit("CHYBA: plantuml.jar má jiný kontrolní součet. Smažte ho a spusťte build znovu.")


def je_aktualni(soubor, png):
    """Karta se nemusí kreslit znovu, když se od posledně nic nezměnilo."""
    if not png.exists():
        return False
    zdroje = [soubor, soubor.parent.parent / "jazyk.puml", ZDE / "styl.puml"]
    zdroje += [ZDE / "obrazky" / f"{o}.png"
               for o in re.findall(r'\$obrazek\("([^"]+)"', soubor.read_text(encoding="utf-8"))]
    return all(z.stat().st_mtime < png.stat().st_mtime for z in zdroje)


def nakresli(ukol):
    soubory, cil = ukol
    cil.mkdir(parents=True, exist_ok=True)
    v = subprocess.run(
        ["java", "-Djava.awt.headless=true", "-DPLANTUML_LIMIT_SIZE=16384", "-jar", str(JAR),
         "-charset", "UTF-8", "-tpng", "-o", str(cil), *map(str, soubory)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "" if v.returncode == 0 else f"CHYBA v {cil.parent.name}/{cil.name}:\n{v.stdout}{v.stderr}"


def sestav_pdf(jazyk, cast, prvni):
    from PIL import Image
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    nazev, sirka, vyska, sloupce, radky, nasirku = CASTI[cast]
    W, H = landscape(A4) if nasirku else A4
    w, h, okraj, pata = sirka * mm, vyska * mm, OKRAJ_MM * mm, PATICKA_MM * mm
    vystup = OUT / f"{nazev}_{jazyk}.pdf"
    c = canvas.Canvas(str(vystup), pagesize=(W, H))
    c.setTitle(f"{nazev} {jazyk.upper()} - {ZDROJ}")
    soubory, na_list = karty(jazyk, cast), sloupce * radky
    for i, f in enumerate(soubory):
        x = i % sloupce * w
        y = H - (i % na_list // sloupce + 1) * h
        with Image.open(NAHLEDY / jazyk / cast / f"{f.stem}.png") as o:
            pw, ph = o.size
        px_pt = PISMO_V_KARTE * DPI / 96
        m = min((w - 2 * okraj) / pw, (h - 2 * okraj - pata) / ph, PISMO_MAX / px_pt)
        c.drawImage(str(NAHLEDY / jazyk / cast / f"{f.stem}.png"),
                    x + (w - pw * m) / 2, y + h - okraj - ph * m, pw * m, ph * m)
        c.setFillGray(0.4)
        c.setFont("Helvetica", 6.5)
        c.drawString(x + okraj + 2 * mm, y + okraj, f"CLS  |  {ZDROJ}")
        c.drawRightString(x + w - okraj - 2 * mm, y + okraj, f"{kod(f)}  |  {prvni + i}")
        if m * px_pt < PISMO_MIN:
            print(f"  ! {jazyk}/{cast}/{f.name}: malé písmo {m * px_pt:.1f} pt, zkraťte text", flush=True)
        if i % na_list == na_list - 1 or i == len(soubory) - 1:
            c.setStrokeGray(0.7)
            c.setDash(3, 3)
            for s in range(1, sloupce):
                c.line(s * w, 0, s * w, H)
            for r in range(1, radky):
                c.line(0, H - r * h, W, H - r * h)
            c.showPage()
    c.save()
    return f"  {vystup.name}: {len(soubory)} karet"


def main():
    volba = sys.argv[1] if len(sys.argv) > 1 else None
    v_poradku = kontrola()
    if volba == "--kontrola":
        sys.exit(0 if v_poradku else 1)
    priprav_plantuml()
    znovu = volba == "--znovu"
    volba = None if znovu else volba
    ukoly, nalezeno = [], 0
    for j in JAZYKY:
        for cast in CASTI:
            cil = NAHLEDY / j / cast
            vyber = [f for f in karty(j, cast) if not volba or kod(f) == volba]
            nalezeno += len(vyber)
            vyber = [f for f in vyber if znovu or not je_aktualni(f, cil / f"{f.stem}.png")]
            ukoly += [(vyber[i:i + 12], cil) for i in range(0, len(vyber), 12)]
    if not nalezeno:
        sys.exit(f"CHYBA: karta s kódem {volba} neexistuje")
    print(f"Kreslím {sum(len(u[0]) for u in ukoly)} z {nalezeno} karet …")
    with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as p:
        chyby = [ch for ch in p.map(nakresli, ukoly) if ch]
    if chyby:
        sys.exit("\n".join(chyby))
    if volba:
        print(f"Náhledy jsou v {NAHLEDY}")
        return
    OUT.mkdir(exist_ok=True)
    ukoly = []
    for j in JAZYKY:
        prvni = 1          # číslování části 2 navazuje na část 1
        for cast in CASTI:
            ukoly.append((j, cast, prvni))
            prvni += len(karty(j, cast))
    with ProcessPoolExecutor(max(1, min(4, os.cpu_count() or 1))) as p:
        for zprava in p.map(sestav_pdf, *zip(*ukoly)):
            print(zprava)
    print(f"Hotovo: {OUT}")


if __name__ == "__main__":
    main()
