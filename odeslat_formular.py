import os
import random
import time
import unicodedata
from datetime import datetime
from playwright.sync_api import sync_playwright

URL = "https://www.sb-stavby.cz/poptavka"

DOSTUPNE_SLUZBY = [
    "Rekonstrukce bytů",
    "Obklady koupelen / Rekonstrukce jádra",
    "Bourací práce",
    "Dokončovací práce (sádrokartony, podlahy)",
    "Betonáž a lité podlahy",
    "Stěrky a omítky",
    "Výkopové práce",
    "Jiné / Konzultace",
]

JMENA_MUZI = [
    ("Jan", "Novák"),
    ("Petr", "Svoboda"),
    ("Lukáš", "Dvořák"),
    ("Tomáš", "Černý"),
    ("Martin", "Procházka"),
    ("Jakub", "Kučera"),
    ("Ondřej", "Veselý"),
    ("Marek", "Horák"),
]

JMENA_ZENY = [
    ("Lucie", "Nováková"),
    ("Petra", "Svobodová"),
    ("Eva", "Dvořáková"),
    ("Tereza", "Černá"),
    ("Kateřina", "Procházková"),
    ("Veronika", "Kučerová"),
    ("Michaela", "Veselá"),
    ("Anna", "Horáková"),
]

MESTA = [
    "Hradec Králové",
    "Pardubice",
    "Jaroměř",
    "Náchod",
    "Dvůr Králové nad Labem",
    "Trutnov",
    "Jičín",
    "Rychnov nad Kněžnou",
    "Praha",
]

POPISY_PROJEKTU = [
    "Dobrý den, poptávám kompletní rekonstrukci bytového jádra a koupelny v panelovém domě.",
    "Zdravím, potřebovali bychom provést bourací práce příček, nové rozvody a sádrokartonové podhledy.",
    "Dobrý den, máme zájem o realizaci litých podlah a strojních omítek v novostavbě rodinného domu.",
    "Poptávám pokládku velkoformátových obkladů a dlažby v koupelně a na chodbě, celkem cca 45 m2.",
    "Dobrý den, hledáme firmu na výkopové práce pro přípojky a následnou betonáž základové desky.",
    "Zdravím, rádi bychom se domluvili na konzultaci a nacenění celkové rekonstrukce bytu 3+1.",
]


def odstranit_diakritiku(text: str) -> str:
    normalizovany = unicodedata.normalize("NFKD", text)
    return "".join(znak for znak in normalizovany if not unicodedata.combining(znak)).lower()


def generuj_nahodna_data() -> dict:
    if random.choice([True, False]):
        jmeno, prijmeni = random.choice(JMENA_MUZI)
    else:
        jmeno, prijmeni = random.choice(JMENA_ZENY)

    cele_jmeno = f"{jmeno} {prijmeni}"
    email_zaklad = f"{odstranit_diakritiku(jmeno)}.{odstranit_diakritiku(prijmeni)}{random.randint(10, 999)}"
    domena = random.choice(["example.cz", "test-poptavka.cz", "email-test.cz"])

    predvolba = random.choice(["602", "603", "604", "605", "721", "724", "731", "737", "775", "777"])
    telefon = f"+420 {predvolba} {random.randint(100, 999)} {random.randint(100, 999)}"

    vybrane_sluzby = random.sample(DOSTUPNE_SLUZBY, k=random.randint(1, 3))
    zakladni_popis = random.choice(POPISY_PROJEKTU)
    plocha = random.randint(25, 140)
    popis = f"{zakladni_popis} Orientační plocha je {plocha} m2. (Test ID #{random.randint(1000, 9999)})"

    return {
        "sluzby": vybrane_sluzby,
        "popis": popis,
        "jmeno": cele_jmeno,
        "email": f"{email_zaklad}@{domena}",
        "telefon": telefon,
        "mesto": random.choice(MESTA),
    }


def vyplnit_pole_podle_textu(form, text_popisku: str, hodnota: str):
    pole = form.get_by_label(text_popisku)
    if pole.count() > 0:
        pole.first.fill(hodnota)
    else:
        kontejner = form.locator("div", has=form.get_by_text(text_popisku, exact=False)).last
        kontejner.locator("input:visible").first.fill(hodnota)


def odeslat_jednu_poptavku():
    # Při automatickém spuštění počká náhodně 0 až 45 minut; při ručním testu jede hned
    if os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch":
        cekani_sekund = random.uniform(0, 2700)
        print(f"Čekám {cekani_sekund / 60:.1f} minut před odesláním...")
        time.sleep(cekani_sekund)

    data = generuj_nahodna_data()
    aktualni_cas = datetime.now().strftime("%H:%M:%S")
    print(f"[{aktualni_cas}] Odesílám poptávku: {data['jmeno']} ({data['email']}) | {data['mesto']}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            page.goto(URL, wait_until="networkidle")
            form = page.locator("#multiStepForm")

            # --- KROK 1: Služby ---
            for sluzba in data["sluzby"]:
                form.locator("label").get_by_text(sluzba, exact=True).click()

            form.locator('button:visible:has-text("Pokračovat")').click()

            # --- KROK 2: Specifikace projektu ---
            selecty = form.locator("select:visible")

            pocet_terminu = selecty.nth(0).locator("option").count()
            if pocet_terminu > 1:
                selecty.nth(0).select_option(index=random.randint(1, pocet_terminu - 1))

            pocet_rozpoctu = selecty.nth(1).locator("option").count()
            if pocet_rozpoctu > 1:
                selecty.nth(1).select_option(index=random.randint(0, pocet_rozpoctu - 1))

            form.locator("textarea:visible").fill(data["popis"])
            form.locator('button:visible:has-text("Pokračovat")').click()

            # --- KROK 3: Kontaktní údaje ---
            vyplnit_pole_podle_textu(form, "Jméno a příjmení", data["jmeno"])
            vyplnit_pole_podle_textu(form, "E-mail", data["email"])
            vyplnit_pole_podle_textu(form, "Telefon", data["telefon"])
            form.get_by_placeholder("Např. Hradec Králové").fill(data["mesto"])

            form.locator('input[type="checkbox"]:visible').check()
            form.get_by_role("button", name="Odeslat nezávaznou poptávku").click()

            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1500)
            print(f"Odesláno úspěšně. Výsledná URL: {page.url}")
        finally:
            browser.close()


if __name__ == "__main__":
    odeslat_jednu_poptavku()
