# CLS kartičky CZ / EN

![Ukázka rychlých a detailních karet](.github/nahled.png)

> **English:** Printable review cards for the TCCC Combat Lifesaver level, in Czech and English. Print the PDFs from [`out/`](out/). Each card is a short PlantUML file in `karty/en/`, and `python build.py` rebuilds everything. The cards do not replace training, unit SOP or a medic's orders. Unofficial, not endorsed by CoTCCC, JTS, DHA or the Czech Army.

Jedna sada úrovně Combat Lifesaver, dvě navazující části v každém jazyce. Hotová PDF jsou ve složce `out/`.

| PDF | Obsah | Tisk |
| --- | --- | --- |
| `CLS_1_rychle_cs.pdf`, `CLS_1_rychle_en.pdf` | 12 rychlých karet před akcí | A6, 4 na A4 |
| `CLS_2_detail_cs.pdf`, `CLS_2_detail_en.pdf` | 23 podrobných karet, číslování pokračuje | A5, 2 na A4 na šířku |

Tiskněte ve skutečné velikosti (100 %) a stříhejte po čárkované čáře.

## Jak upravit kartu

Každá karta je jeden krátký soubor, například `karty/cs/1_rychle/03_M.puml`. Pořadí karet určuje číslo na začátku názvu.

```
$karta("M", "Masivní krvácení")
$krok("Najdi krvácení.", "Krk, podpaží, třísla.")
$pozor("Vykrvácet lze za méně než 3 minuty.")
$detail("M.1 až M.4")
```

| Řádek | Co udělá |
| --- | --- |
| `$karta("kód", "název")` | hlavička, barva podle písmene. Třetí parametr `"X"` dá šedou |
| `$krok("tučně", "text")` | krok, čísluje se sám |
| `$bod("tučně", "text")` | řádek bez čísla |
| `$pismeno("M", "tučně", "text")` | barevné písmeno a text |
| `$kdy` `$pozor` `$chyby` `$tip` `$medik` | barevné bloky, uvnitř jen `("text")` |
| `$obrazek("název", "0.15")` | obrázek z `obrazky/` a jeho velikost |
| `$popisek("text")` `$detail("text")` | malý šedý text |

V textu: `\n` je nový řádek, `\n* ` odrážka, `**slovo**` tučně. Rovné uvozovky `"` uvnitř textu nepoužívejte, pište „takto“.

Stejnou změnu udělejte v souboru se stejným názvem v `karty/en/`. Barvy, písmo a šířka jsou ve `styl.puml`, nadpisy bloků (POZOR, TIP) v `karty/cs/jazyk.puml` a `karty/en/jazyk.puml`.

## Sestavení

Potřebujete Javu 11+ a Python 3.9+.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
```

- `build.py` kreslí jen karty, které se změnily. První sestavení trvá asi 1–2 minuty.
- `build.py M.1` udělá jen náhled jedné karty ve skryté složce `.nahledy/`.
- `build.py --kontrola` porovná CZ a EN: chybějící karty, pořadí bloků a čísla.
- `build.py --znovu` překreslí všechno.

## Zdroje a omezení

- Postupy: TCCC Guidelines 1. 5. 2026. Doplnění: kurz TCCC-CLS M1–M20. Kde se liší, platí Guidelines.
- Neoficiální materiál, neschválený CoTCCC, JTS, DHA ani AČR.
- Karty slouží k opakování. Před použitím je má projít instruktor nebo zdravotník.

## Techniky nad rámec zdrojů

Kurz tyto techniky ukazuje jen na videu, případně je nepopisuje vůbec. Na kartách je běžně užívaný postup, který má zkontrolovat instruktor:

- **M.3:** vedení obvazu u krku a podpaží
- **M.4:** turniket při konverzi povolovat pomalu a nechat ho volně na místě
- **A.2:** zavádění NPA kolmo k obličeji, otáčení, druhá nosní dírka
- **R.1:** zakrytí rány rukou a otření kůže před nalepením krytí
- **R.2:** cévy a nerv pod žebrem
- **R.3:** zalomení nebo ucpání katétru
- **W.1:** předmět v ráně ponechat a znehybnit
- **E.2:** rozpis polí karty DD 1380

## Licence

- **Vlastní texty a úprava karet** (`karty/`, README): [CC BY-SA 4.0](LICENSE). Smíte je šířit a upravovat, když uvedete zdroj a zachováte stejnou licenci.
- **Kód** (`build.py`, `styl.puml`): [MIT](LICENSE-CODE).
- Licence platí jen pro vlastní texty a kód. Materiál třetích stran nepokrývá.

> **English:** Original card text is CC BY-SA 4.0, code is MIT. Third-party material is not covered.
