"""Dopisuje stan liczników do dane.csv i rysuje wykres-jasny.svg / wykres-ciemny.svg.

Uruchamia go co godzinę .github/workflows/statystyki.yml. Tylko biblioteka standardowa.
Odczyt przez /count/ nie zwiększa liczników (https://github.com/kerolloz/kounter).
"""
import csv, json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

KATALOG = os.path.dirname(os.path.abspath(__file__))
DANE = os.path.join(KATALOG, "dane.csv")
# Stan odznaki "Wyświetlenia profilu" w chwili uruchomienia wykresu; dalej liczy kounter.
ODWIEDZINY_START = 97
ODWIEDZINY = "amatorcode-profile-views"
# Nowa aplikacja: dopisz klucz jej licznika otwarć.
OTWARCIA = ["amatorcode-flatclown-app", "amatorcode-kalkugraf-otwarcia"]
STREFA = ZoneInfo("Europe/Warsaw")


def licznik(klucz):
    url = "https://kounter.kerolloz.dev/count/" + klucz
    for proba in range(3):
        try:
            zap = urllib.request.Request(url, headers={"User-Agent": "AmatorCode-statystyki"})
            with urllib.request.urlopen(zap, timeout=20) as odp:
                return int(json.load(odp)["count"])
        except Exception as blad:
            print(f"{klucz}: próba {proba + 1}: {blad}", file=sys.stderr)
            time.sleep(5 * proba)
    sys.exit("Licznik nie odpowiada - wykres bez zmian, kolejna próba za godzinę.")


def wczytaj():
    with open(DANE, encoding="utf-8") as f:
        return [(datetime.strptime(w["czas_utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc),
                 int(w["odwiedziny"]), int(w["otwarcia"])) for w in csv.DictReader(f)]


def podzialka(maks):
    """Równe, całkowite kroki osi Y (ok. 4-5 linii)."""
    baza = 1
    while True:
        for m in (1, 2, 5):
            if maks / (m * baza) <= 5:
                return m * baza
        baza *= 10


def liczba(n):
    return f"{n:,}".replace(",", " ")


def rysuj(dane, plik, tlo, tusz, tusz2, siatka, niebieski, pomaranczowy):
    W, H, L, P, G, D = 760, 380, 58, 120, 84, 44
    if len(dane) > 300:  # przy długiej historii wystarczy 300 punktów
        dane = [dane[round(i * (len(dane) - 1) / 299)] for i in range(300)]
    t0, t1 = dane[0][0], dane[-1][0]
    zakres = max((t1 - t0).total_seconds(), 1)
    krok = podzialka(max(max(d[1], d[2]) for d in dane) or 1)
    gora = krok * (max(max(d[1], d[2]) for d in dane) // krok + 1)
    X = lambda t: L + (t - t0).total_seconds() / zakres * (W - L - P)
    Y = lambda v: H - D - v / gora * (H - D - G)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
         f'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<title>Odwiedziny profilu: {dane[-1][1]}, otwarcia aplikacji: {dane[-1][2]}</title>',
         f'<rect width="{W}" height="{H}" rx="8" fill="{tlo}"/>',
         f'<text x="20" y="32" font-size="17" font-weight="600" fill="{tusz}">Odwiedziny i otwarcia aplikacji</text>']
    for x, kolor, nazwa in ((20, niebieski, "odwiedziny profilu"), (172, pomaranczowy, "otwarcia aplikacji")):
        o.append(f'<line x1="{x}" y1="54" x2="{x + 18}" y2="54" stroke="{kolor}" stroke-width="3" stroke-linecap="round"/>'
                 f'<text x="{x + 26}" y="58" font-size="13" fill="{tusz2}">{nazwa}</text>')
    o.append(f'<text x="{W - 20}" y="58" font-size="12" text-anchor="end" fill="{tusz2}">'
             f'stan: {t1.astimezone(STREFA):%d.%m.%Y, %H:%M}</text>')
    for v in range(0, gora + 1, krok):
        o.append(f'<line x1="{L}" y1="{Y(v):.1f}" x2="{W - P}" y2="{Y(v):.1f}" stroke="{siatka}"/>'
                 f'<text x="{L - 10}" y="{Y(v) + 4:.1f}" font-size="12" text-anchor="end" fill="{tusz2}">{liczba(v)}</text>')
    format_osi = "%d.%m %H:%M" if zakres < 4 * 86400 else "%d.%m" if zakres < 300 * 86400 else "%m.%Y"
    for i in range(5):
        t = t0 + timedelta(seconds=zakres * i / 4)
        o.append(f'<text x="{X(t):.1f}" y="{H - 18}" font-size="12" text-anchor="middle" fill="{tusz2}">'
                 f'{t.astimezone(STREFA):{format_osi}}</text>')
    konce = [Y(dane[-1][1]), Y(dane[-1][2])]
    etykiety = list(konce)
    if abs(konce[0] - konce[1]) < 18:  # nie nakładaj liczb na siebie
        srodek, znak = sum(konce) / 2, 1 if konce[0] <= konce[1] else -1
        etykiety = [srodek - 9 * znak, srodek + 9 * znak]
    for k, kolor in ((1, niebieski), (2, pomaranczowy)):
        punkty = " ".join(f"{X(d[0]):.1f},{Y(d[k]):.1f}" for d in dane)
        o.append(f'<polyline points="{punkty}" fill="none" stroke="{kolor}" stroke-width="2.5" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<circle cx="{X(t1):.1f}" cy="{konce[k - 1]:.1f}" r="5" fill="{kolor}" stroke="{tlo}" stroke-width="2"/>'
                 f'<text x="{W - P + 14}" y="{etykiety[k - 1] + 5:.1f}" font-size="15" font-weight="600" fill="{tusz}">'
                 f'{liczba(dane[-1][k])}</text>')
    o.append("</svg>\n")
    with open(os.path.join(KATALOG, plik), "w", encoding="utf-8") as f:
        f.write("\n".join(o))


def main():
    dane = wczytaj()
    if "--tylko-rysuj" not in sys.argv:
        teraz = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        # max(): liczniki tylko rosną, więc chwilowy błąd usługi nie cofnie linii
        odw = max(ODWIEDZINY_START + licznik(ODWIEDZINY), dane[-1][1])
        otw = max(sum(licznik(k) for k in OTWARCIA), dane[-1][2])
        if (odw, otw) == dane[-1][1:] and teraz - dane[-1][0] < timedelta(hours=24):
            print("Bez zmian.")
            return
        dane.append((teraz, odw, otw))
        with open(DANE, "a", encoding="utf-8") as f:
            f.write(f"{teraz:%Y-%m-%dT%H:%MZ},{odw},{otw}\n")
    rysuj(dane, "wykres-jasny.svg", "#ffffff", "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230")
    rysuj(dane, "wykres-ciemny.svg", "#191919", "#efefef", "#9c9c9c", "#303030", "#338ced", "#e76624")


if __name__ == "__main__":
    main()
