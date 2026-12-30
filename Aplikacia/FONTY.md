# Ručný lettering a vektorové fonty

Spustite **Ručný lettering.lnk** alebo **Spustit.cmd** v hlavnom priečinku. Hore prepínajte medzi kartami **Ručný lettering** (Ctrl+1) a **Vektorové fonty** (Ctrl+2). Obe si zachovajú rozpracované zmeny až do zatvorenia aplikácie. Ctrl+S na karte fontov uloží projekt. Dĺžne nájdete v sekcii **Dĺžne a vzorky rukopisu**.

Bez lokálneho projektu sa otvorí prázdny editor. Projekt MP2 Komiks a jeho obrazové podklady sú voliteľné a nezverejňujú sa. Zvoľte **Uložiť ako…** do vlastného priečinka, ak chcete pôvodný projekt ponechať bezo zmien. **Nový** otvorí prázdny projekt. Editor môžete spustiť aj z priečinka Aplikacia cez `python font_editor.py`.

## Uložené profily a MP2

V tretej karte zvoľte **MP2 · Odporúčaný**. Tento profil vychádza z 39 pôvodných riadkov na troch stranách hry. Obsahuje veľkosť 15,67 px na em, hrúbku +5, šírku 100 %, sklon +1°, rozstup −5, medzeru 327, riadkovanie 1028 a korekcie posunu jednotlivých znakov. Kontextové alternatívy sú v náhľade vypnuté. V externom programe sa veľkosť a prepínače OpenType nastavujú osobitne.

**Porovnať 3 strany** otvorí pripravené ukážky v pôvodnej mierke so zjemnením hrán pri vykreslení do textúry. Vľavo je originál a vpravo odporúčaný profil. Aktuálne vlastné úpravy porovnávajte v živom náhľade editora. Odporúčaný TTF je samostatný rez.

**Uložiť profil…** uloží pod vlastným názvom posuvníky, medzery, riadkovanie, kerning, korekcie posunu, veľkosť a výber variantov do súboru `Fonty/Profily/vlastne.json`. Kresby zostávajú v projekte. Profil aktivujete výberom zo zoznamu, opakovane tlačidlom **Použiť**. Prepísanie a odstránenie vyžaduje potvrdenie. Vstavaný profil sa nedá zmazať. **Obnoviť parametre** odstráni aj korekcie posunu a obnoví základné nastavenia.

## Hrúbka, porovnanie a export

V tretej karte sú vľavo základné tvary otvoreného projektu a vpravo aktuálny rez. Zadajte vlastný text alebo zvoľte jednu z troch scén MP2. Scéna zobrazí vľavo výrez pôvodnej textúry, vpravo sadzbu rovnakého textu v zodpovedajúcej bubline. Pri prepnutí na scénu sa nastaví 15,6 px na em. Návrat k vlastnému textu obnoví jeho veľkosť. Pri zväčšení 1× zodpovedá jeden pixel náhľadu jednému pixelu podkladu.

- **Hrúbka** od −40 do +40 mení celkovú hrúbku ťahu v jednotkách písma. Pri +20 sa obrys rozšíri na obe strany o 10 jednotiek. Pri zosilnení pribudne aj priestor na šírku, aby sa susedné písmená nedotýkali. Podľa potreby zmenšite rozstup. Pri veľmi tenkých ťahoch skontrolujte, či nezanikli detaily a pri výraznom zosilnení skontrolujte otvory písmen.
- **Šírka** od 70 do 130 % mení tvary písmen, ich posun a kerning. **Sklon** pridáva k pôvodnej kresbe −12 až +12 stupňov okolo účiaría. **Rozstup** mení posun všetkých písmen v jednotkách písma. Medzeru medzi slovami nastavíte samostatne.
- **Obnoviť parametre** vynuluje zmeny štyroch posuvníkov, medzery, riadkovania a kerningu. Ručné zásahy do bodov kriviek zostanú zachované. Ručne zmenené obrysy sú po ďalšom otvorení projektu súčasťou základu.
- **Uložiť ako…** vytvorí projekt s nastaviteľnými parametrami a pôvodnými krivkami. **Export TTF…** vytvorí jeden statický rez podľa pravej strany. Parametre posuvníkov sú v názve rodiny označené W, X, S a T. Veľkosť v pixeloch, zväčšenie, scéna a ukážkový text slúžia len na náhľad.

Pre zmenu hrúbky používa aplikácia lokálny skia-pathops 0.9.2. Test nastavení spustíte cez `python test_parametre.py` v priečinku Aplikacia.

## Max Payne 2

Porovnanie priamo v bublinách umožňuje prepínať medzi originálom a fontom v mierke 1 : 1.

- TTF · Hárok · Projekt
- Prvá strana · Druhá · Tretia
- Pôvodné dĺžne · Upravené dĺžne

Porovnania ukazujú pôvodnú stranu, označené miesto a pod ním originálny výrez, anglickú a slovenskú sadzbu. Horný pás vzoriek je v pôvodnej mierke, spodný zobrazuje zväčšený detail začiatku riadka. Slovenčina slúži na skúšku písma. Súbory hry ostávajú bez zmeny.

MP2 Komiks má 1000 jednotiek na em a výšku verzálok 650. Vznikol podľa 33 výrezov z 01_pismena.png. Q, Z a dvojbodka používajú výraznejšie vyhladenie. Číslice a chýbajúce znamienka sú nové návrhy. Pri A, R a E pochádza druhá kresba z prvého riadka 02_ukazky_textu.png. Alternatívy majú aj Á, Ä, Ŕ, Ř, É a Ě. Malé písmená sa zobrazujú ako veľké. Vzorka z roku 2005 nebola zdrojom obrysov.

Pri sadzbe skúste 16 px na em a riadkovanie okolo 16 až 17 px. V pôvodnej predlohe zväčšenej štyrikrát sú začiatky prvých troch riadkov na y = 47, 113, 177 px. Skutočná rasterizácia závisí od programu. Pre inštaláciu vo Windows otvorte TTF a vyberte Inštalovať. V aplikácii sa dá skúšať bez inštalácie.

## Vlastný projekt

1. V **Predlohe** otvorte obrázok. Zvoľte tmavé písmo na svetlom podklade, svetlé na tmavom alebo alfa kanál. Čím vyšší je prah, tým menej pixelov ostane. Vyberte **Nájsť výrezy**. Zadajte počet stĺpcov a riadkov pri pravidelnej mriežke, prípadne nuly pri voľnej sadzbe.
2. Skontrolujte rámčeky. Klik rozdelí výrez vertikálne, Shift + klik ho spojí s nasledujúcim, pravý klik odstráni. Ťahanie pridá vlastný výrez na koniec zoznamu. Pri zložitom pozadí zmažte návrhy rámčekov a označte znaky ručne. Popisy a vodiace čiary vynechajte alebo odstráňte prahovaním.
3. Napíšte poradie znakov. Medzera preskočí bunku. Opakované písmeno pridá ďalšiu kresbu. Pri interpunkcii, diakritike a malých písmenách nastavte spoločnú výšku verzálok a vzdialenosť účiaria od vrchu bunky v pixeloch. Nula prispôsobí každý výrez celej výške verzálok. **Pridať do písma** vytvorí nové varianty a zachová ručné úpravy.
4. V **Znakoch a diakritike** posúvajte myšou body a úchyty. Šírka určuje posun k ďalšiemu znaku. Os Y smeruje hore. Hodnoty potvrďte cez **Použiť hodnoty**. **Doplniť diakritiku** vytvorí slovenské a české verzálky z dostupných základov. Pred generovaním skontrolujte kotvy. Pri zloženom znaku sa upravuje len znamienko a jeho posun. Úprava základného tvaru sa prenesie do odvodených znakov. Pre skutočné malé písmená vrátane akcentovaných pridajte vlastné výrezy.
5. V **Sadzbe a exporte** nastavte názov, medzeru, riadkovanie a šírkové korekcie dvojíc. Záporná hodnota približuje písmená. Dvojice zadávajte podľa základnej mapy, pri MP2 veľkými písmenami. Náhľad reaguje na písanie. Enter zalomí riadok. Chýbajúce znaky sa hlásia dole. Vlastné varianty skúšajte pri opakovaných písmenách (OpenType calt). Pre ručný výber vypnite kontext a nastavte číslo alternatívy od 1 (salt). Pri vypnutých funkciách ostávajú základné kresby. Kerning je uložený v GPOS.
6. **Uložiť** uchová JSON a predlohy v rovnakom priečinku. Pri prenose vezmite celý priečinok. **Export TTF** zapíše samostatný inštalovateľný súbor. Výber zobrazený v náhľade sa doň nezapečie, kontext a varianty riadi cieľový program.

## Ručný lettering

Vyberte profil, režim, album od nuly, seed a písmeno. Craig používa Základ. **Ukázať vzorku** zobrazí kresbu, akcentovanú verziu a skúšobný riadok. **Pridať variant** vektorizuje aktuálny vykreslený znak a uloží aj jeho pôvod. Pre využitie rovnakého variantu zadajte rovnaký seed a rovnaké parametre. Plynulé zmeny ťahov a spoločné tvary dvojíc ostávajú v pôvodnom editore.

Pre korekciu vyberte profil, znak alebo variant, potom **Načítať hodnoty**. Profil albumu zdieľajú Ateliér, Pero a Rytmus. Konkrétnejšie nastavenie má prednosť. X smeruje vpravo, Y nadol, dĺžka a posuny sú v lokálnych jednotkách rukopisu (asi 30 na výšku verzálky). Uhol sa meria od vodorovnej osi nahor pred sklonom písma. **Vyskúšať** mení náhľad. **Uložiť nastavenie** zapisuje dlzne.json nezávisle od projektu fontu. Na obnovenie pôvodnej sadzby zakliknite **Pôvodné dĺžne**, uložte nastavenie a znova otvorte aplikáciu. Toto prepnutie je spoločné pre všetky profily.

## Technická kontrola

Python 3.12 x64, Tk, Pillow, NumPy, OpenCV, fontTools a lokálny uharfbuzz 0.57.0 v _lib. Sadzba náhľadu prechádza cez HarfBuzz a FreeType. Pri prenose na iný systém treba nainštalovať kompatibilný uharfbuzz. Knižnica načíta editor fontov až po stlačení tlačidla.

- `python test_fonty.py` preverí vzorový projekt, TTF, OpenType, načítanie PNG a uloženie skúšobného projektu v dočasnom priečinku. Vyžaduje Tk.
- `python kontrola_dlznov.py porovnanie.png` vytvorí hárok pre aktuálne nastavenia.
- `python maxpayne.py "cesta k pre_chatgpt"` znovu vytvorí vzorový projekt aj výstupy a prepíše ich. Vlastné úpravy si predtým uložte mimo vzorového priečinka.
