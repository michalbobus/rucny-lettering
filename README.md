# Ručný lettering a vektorové fonty

Desktopová aplikácia na slovenský komiksový lettering. Kliknite medzi písmená a píšte priamo vo výslednom rukopise. Písmená menia tvar, sklon aj rozstupy podľa susedných znakov. Rovnaký text si môžete vyskúšať vo viacerých štýloch.

![Tá istá veta v troch rukopisoch](ukazky/rukopisy.png)

Profily vychádzajú zo sérií *Výprava za vtákom času* a *Majstri chmeľu* a z denníka *Carnet de Voyage*. Mená označujú predlohy. Pri francúzskych albumoch sa autorstvo letteringu nepodarilo overiť.

## Originál a slovenská sadzba

Vľavo je pôvodný lettering, vpravo slovenská sadzba v rovnakej mierke. Prvé dve ukážky sú z francúzskych komiksov, tretia z anglicky písaného cestovného denníka.

**Výprava za vtákom času** · *L’Ami Javin* (Dargaud, 1998), s. 10

![Hranatá bublina s pozvaním pre Bragona vo francúzštine a slovenčine](ukazky/loisel-fr-sk.png)

**Majstri chmeľu** · *Charles, 1854* (Glénat, 1992), s. 10

![Oválna bublina s poznámkou o drevorubačovi a plavcovi vo francúzštine a slovenčine](ukazky/valles-fr-sk.png)

**Craig Thompson** · *Carnet de Voyage* (Top Shelf Productions, 2004), s. 9

![Prvá veta denníkového zápisu v anglickom origináli a v slovenskej sadzbe V7](ukazky/thompson-en-sk.png)

## Spustenie

Použite Python 3.11 alebo 3.12 s Tkinterom. V priečinku projektu spustite

```sh
python -m pip install -r requirements.txt
python app.py
```

Vo Windows môžete po inštalácii použiť aj **Spustit.cmd**. Aplikácia pracuje lokálne. Zdrojové komiksy nie sú súčasťou repozitára.

### Odkaz v ponuke Štart vo Windows

Ak chcete vlastnú ikonu na paneli úloh aj v ponuke Štart, po inštalácii závislostí spustite v PowerShelli z hlavného priečinka tieto príkazy. Zostavenie spúšťača vyžaduje kompilátor .NET Framework 4 v systéme Windows.

```powershell
Push-Location Aplikacia\Start
.\Ikona.ps1
Pop-Location
python Aplikacia\registracia.py
```

Skript vytvorí odkaz v priečinku projektu aj v ponuke Štart aktuálneho používateľa. Pripnite položku **Ručný lettering** zo zoznamu aplikácií. Po presune projektu skontrolujte cieľ starého odkazu. Ak smeruje do iného priečinka, skript ho z bezpečnostných dôvodov neprepíše.

## Horné karty

Medzi ručným letteringom a vektorovými fontmi prepínajte cez **Ctrl+1** a **Ctrl+2**. V karte fontov otvorte vlastný hárok písmen, upravte obrysy, diakritiku a rozstupy. Hrúbku, šírku a sklon porovnajte so základnou kresbou, uložte si profil a exportujte TTF. [Návod na editor fontov](Aplikacia/FONTY.md)

Repozitár obsahuje prenosné profily, modely rukopisov a ukážky. Lokálne albumy, herné textúry, vygenerované fonty, verzie projektov a osobné nastavenia sa do Gitu nepridávajú. Na prácu bez albumov použite tlačidlo **Vyskúšať na bublinách**. Voliteľný lokálny súbor `pismo.json` v priečinku autora má prednosť pred verejným `profil.json`.

## Vyskúšajte si sadzbu

1. Vyberte profil a album. Kliknite do ukážky alebo stlačte **Ctrl+A** v texte a napíšte vlastnú vetu.
2. Zvoľte **Vyskúšať na bublinách** alebo otvorte vlastný obrázok či CBZ cez **Otvoriť v editore**.
3. Potiahnutím označte priestor pre text. **F2** zobrazí originál, **Ctrl+E** exportuje stranu. Tlačidlo **Vrstva PNG** uloží iba písmo na priehľadnom pozadí.

![Skúšobný dialóg s dvoma štýlmi sadzby](ukazky/dialog.png)

Na dávkový export troch ukážok použite `python app.py batch ukazky/davka.json Export`. V [ukážkovom JSON](ukazky/davka.json) môžete zmeniť text, veľkosť aj variant rukopisu (`seed`).
