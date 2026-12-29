# Behandlingshistorik — pos_kassaregister_se

Varje version som tillhandahålls dokumenteras här med bedömningen om
ändringen rör en reglerad funktion. Se `versionspolicy.md`.

| Version | Datum | Ändring | Reglerad | Deklaration |
|---|---|---|---|---|
| 18.0.1.0.0 | 2026-10-29 | Första version: registreringsenhet, journalminne med SHA-256-kedja, DB-skydd | Ja | — |
| 18.0.1.1.0 | 2026-10-29 | Sessionsgrind, övningsläge, kontrollenhetskontroll | Ja | — |
| 18.0.1.2.0 | 2026-10-30 | Dagrapporter X och Z, egen Z-serie per enhet | Ja | — |
| 18.0.1.3.0 | 2026-11-01 | Kvittoutskrift (fält a–m), kopia-spärr, spärrar mot otillåtna funktioner | Ja | — |
| 18.0.1.4.0 | 2026-11-02 | Journalminnets händelser: parkering, kassalåda, växelkassa, prisförfrågan, clear, klocka | Ja | — |
| 18.0.1.5.0 | 2026-11-02 | XML-export enligt SKVFS 2021:16 med XSD-validering, exportwizard | Ja | *väntar* |
| 18.0.1.6.1 | 2026-12-17 | Journalminnet kunde inte skrivas: två lagrade fält flushades med UPDATE mot en append-only-tabell | Nej | — |
| 18.0.1.6.2 | 2026-12-17 | GreenGate-integrationens signaturfält nekades av write-spärren | Nej | — |
| 18.0.1.7.0 | 2026-12-18 | Kvittots sidfot: modellbeteckning Odoo POS SE, programversion 18.0.1.6.0 (deklarerad) | Ja | *väntar* |
| 18.0.1.8.0 | 2026-12-18 | Kvittots sidfot: en rad — Odoo POS SE (programversionsraden borttagen) | Ja | *väntar* |
| 18.0.1.8.1 | 2026-12-18 | Journalminnet kunde inte skrivas av en inloggad användare (saknade sudo) | Nej | — |
| 18.0.1.8.2 | 2026-12-18 | ACL: POS-manager saknade create på kvitton, journalminne och dagrapporter | Nej | — |
| 18.0.1.8.3 | 2026-12-18 | Kontrollkoden och kopie-räknaren skrevs utan sudo — AccessError för inloggad användare | Nej | — |
| 18.0.1.8.4 | 2026-12-22 | Radspärren blockerade Odoos kostnadsberäkning efter betalning | Nej | — |
| 18.0.1.9.0 | 2026-12-23 | Kvittovy, Kvitton-meny och utskriftsknapp på ordern saknades helt | Nej | — |
| 18.0.1.10.0 | 2026-12-23 | Kvittots sidfot: programversionen återinförd som sparat fält på kvittot | Ja | *väntar* |
| 18.0.1.11.0 | 2026-12-28 | Kvittots sidfot: programversionsraden borttagen igen — versionen sparas på kvittot men står inte i sidfoten | Ja | *väntar* |
| 18.0.1.12.0 | 2026-12-29 | Betalningsmedlets namn kopieras in på svenska på kvittot | Ja | *väntar* |
| 18.0.1.13.0 | 2026-12-29 | Kassans skärmkvitto: modellbeteckning i foten, "Powered by Odoo" borttagen | Ja | *väntar* |

---

## Detaljer per version

### 18.0.1.13.0 — 2026-12-29

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §).

**Vad som ändrades.** Point of Sale-klientens skärmkvitto (Odoos
standardmall `point_of_sale.OrderReceipt`) fick två rättelser:

1. **Modellbeteckningen** läggs sist på kvittot (`Odoo POS SE`, 4 kap. 6 §
   SKVFS 2021:17). Den läses från registreringsenheten via
   `pos.config.registration_unit_id`.
2. **"Powered by Odoo"** togs bort. Det är ingen kvittouppgift.

För att klienten ska kunna läsa modellbeteckningen:

- `pos.registration.unit` ärver nu `pos.load.mixin` och har
  `_load_pos_data_fields` (id, name, model_designation, serial_number) och
  `_load_pos_data_domain` (bara den egna konfigurationens enhet).
- `pos.session._load_pos_data_models` lägger till `pos.registration.unit`.
- `pos_order.js` lägger `modelDesignation` i `export_for_printing()`.

**Varför.** Skärmkvittot är det kvittot kassören ser och skriver ut. Utan
modellbeteckning saknar det en obligatorisk uppgift, och en
leverantörslogotyp ("Powered by Odoo") hör inte på ett kassakvitto.

**Verifiering.** Mallen och JS:en är inlästa i klientens asset-bundle.
Visuell verifiering görs i kassan (kräver att en ny session öppnas).

**Kvarstår.** Skärmkvittot är fortfarande Odoos standardmall i övrigt — den
saknar kontrollkod, kontrollenhetens tillverkningsnummer och
betalnings-/momsdetaljer i den form 7 kap. 1 § kräver. Det fullständiga
kassakvittot är QWeb-rapporten `pos_kassaregister_se.report_pos_receipt`
(server-side PDF). Att ersätta skärmkvittot med det fullständiga kvittot är
en större ändring som bör göras när kassaterminalen är vald (se
`prd54-avvikelser.md` avsnitt 3.5).

### 18.0.1.12.0 — 2026-12-29

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §).

**Vad som ändrades.** `_create_lines()` kopierar betalningsmedlets namn med
`with_context(lang='sv_SE')` i stället för i användarens språk:

```python
'name': payment.payment_method_id.with_context(lang='sv_SE').name,
```

**Varför.** Kvittot är en svensk rättslig handling. Namnet som kopieras in i
`pos.receipt.payment.line.name` kan aldrig ändras efteråt (6 kap. 1 §) — en
användare med engelskt gränssnitt skulle därför låsa in "Cash" i ett svenskt
kvitto för alltid. Fältet är dessutom `translate=False` på kvittoraden, så
namnet fryses vid framställningen oavsett vilket språk kvittot läses i.

Detta var orsaken till att kvittona visade "Cash" i stället för "Kontant":
de tre betalningsmetoderna i databasen var egenskapade utan xmlid, så
Odoo-kärnans översättning av `point_of_sale.cash_payment_method_furniture`
nådde dem aldrig. Deras namn har nu svensk text (Kontant, Kort, Kundkonto).

**Verifiering.** `test_kvittoutskrift.test_payment_name_is_taken_in_swedish` —
kvittot får "Kontant" även när det framställs i ett engelskt kontext.

**Kvarstår.** Redan framställda kvitton (t.ex. löpnr 17) behåller "Cash" —
de är rättsliga handlingar och får inte ändras. Nya kvitton får svensk text.

### 18.0.1.11.0 — 2026-12-28

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §).

**Vad som ändrades.** Programversionsraden togs bort ur kvittots sidfot igen.
Sidfoten är åter modellbeteckningen `Odoo POS SE` (plus `Kopia av kvitto N`
på kopior). Fältet `pos.receipt.program_version` finns KVAR — versionen
stämplas och sparas på kvittot, den visas bara inte på papperet.

**Varför.** Beskedet är att programversionen inte ska stå på själva kvittot.
Versionsnumret hör inte till de obligatoriska uppgifterna a–m i 7 kap. 1 §;
det ska kunna läsas i klartext genom en funktion i kassaregistret (4 kap. 4 §),
vilket det gör i XML-exporten (`VersionsnummerForKassaregistret`).

**Fältet behålls med flit.** Att ta bort `program_version` vore fel: det
dokumenterar vilken version som var i drift när kvittot framställdes och
behövs för spårbarheten (4 kap. 3 §). Det syns i kvittots formulär under
Kontrollenhet, inte i utskriften.

**Verifiering.** `test_kvittoutskrift.test_receipt_template_hides_program_version`
— `Programversion` och versionsnumret förekommer inte i den renderade mallen.
`test_receipt_stamps_program_version` och
`test_receipt_keeps_its_program_version` gäller oförändrat för fältet.

**Kvarstår.** PRD-krav 2.28 är formulerat som att versionsnumret skrivs i
kvittots sidfot. Det uppfylls inte längre — kravet bör omformuleras till att
versionen sparas på kvittot och redovisas i exportens systemblock.

### 18.0.1.10.0 — 2026-12-23

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §) och programvarans
versionsbeteckning (4 kap. 3 §).

**Vad som ändrades.** Programversionen skrivs åter ut i kvittots sidfot,
men nu som ett **sparat fält** på `pos.receipt` (`program_version`) som
stämplas när kvittot framställs. Sidfoten är åter tre rader: modellbeteckning,
`Programversion <version>`, och för kopior `Kopia av kvitto <löpnummer>`.

Den delade hjälparen `pos_module_version.module_version(env)` läser
modulens installerade version och används av både kvittot och XML-exporten
(`pos.journal.export._version()`), som tidigare hade en egen fallback-sträng.

**Varför sparat fält i stället för malltext.** Ett kvitto är en rättslig
handling. Läses versionen ur modulen vid utskrift ändrar en uppgradering
innebörden i ett redan framställt kvitto — ett kvitto från mars skulle plötsligt
påstå en version som inte var i drift då. Med `program_version` sparat visar
varje kvitto den version som var i drift när det framställdes (4 kap. 3 §:
versionsbeteckningen ska ändras vid varje förändring av programvaran).

**Fältet är skrivskyddat.** Det sätts vid `create()` och kan inte ändras
efteråt — `write()`-spärren på `pos.receipt` tillåter alltjämt bara
`copy_count` och `control_code`.

**Verifiering.** `test_kvittoutskrift`:
- `test_receipt_stamps_program_version` — versionen stämplas och motsvarar
  modulens installerade version.
- `test_receipt_keeps_its_program_version` — fältet är sparat, ändring nekas.
- `test_receipt_template_renders_program_version` — raden syns i sidfoten.

**Kvarstår.** Kvitton framställda under 18.0.1.8.0–18.0.1.9.0 saknar
`program_version` (fältet fanns inte). Raden döljs för dem (`t-if`), i stället
för att visa ett påhittat värde.


### 18.0.1.9.0 — 2026-12-23

**Reglerad:** Nej — felrättning. Inga reglerade funktioner ändras.

**Vad som ändrades.** Tre saker som saknades helt:

- `views/pos_receipt_views.xml` — list- och formvy för `pos.receipt` samt
  en aktion (`action_pos_receipt`).
- Menyn **Kvitton** under Settings → Technical → Cash Register.
- `views/pos_order_views.xml` — knappen **Skriv ut kvitto** i orderns
  header (synlig när ordern är `paid`/`done`) och fliken **Kvitton** med
  orderns kvitton (`receipt_ids`).

**Varför det spelar roll.** `action_print_receipt` fanns som metod men
ingen knapp pekade på den, och `pos.receipt` hade varken vy eller meny.
Odoo 18 har ingen utskriftsknapp för kvitton i backend — alltså gick det
inte att skriva ut en kopia (6 kap. 3 §) från användargränssnittet.

**Verifiering.** Knappen och Kvitton-fliken finns i orderns formvy; menyn
ligger under Settings → Technical → Cash Register → Kvitton.


### 18.0.1.8.4 — 2026-12-22

**Reglerad:** Nej — felrättning. Inga reglerade funktioner ändras.

**Vad som ändrades.** Radspärren i `pos.order.line.write()` tillåter nu
`total_cost` och `is_total_cost_computed` även när försäljningen är
registrerad.

**Varför det spelar roll.** Odoo:s `_compute_total_cost_in_real_time`
skriver de två fälten på orderraden **efter** att ordern blivit `paid`.
Spärren stoppade det och hela försäljningen föll med
*"En rad i en registrerad försäljning kan inte ändras"* — kassören kunde
inte slutföra köpet.

Fälten är beräknade ur produktens kostnad. De ingår inte i den registrerade
försäljningen, syns inte på kvittot och sparas inte i journalminnet.

**Verifiering.** En försäljning kan slutföras; en ändring av `price_unit`
på en registrerad rad nekas fortfarande.


### 18.0.1.8.3 — 2026-12-18

**Reglerad:** Nej — felrättning. Inga reglerade funktioner ändras.

**Vad som ändrades.** Två `write()`-anrop i `pos_receipt.py` görs nu med
`sudo()`: `control_code` (i `_sign_with_control_unit`) och `copy_count`
(i `_produce` vid kopia). `perm_write` på `pos.receipt` är 0 — kvittot är
en legal record, och ORM:ets `write()`-override tillåter bara de två
fälten.

**Varför det spelar roll.** En inloggad användare fick `AccessError:
Du har inte rättigheter att ändra Kassakvitto (pos.receipt)` mitt i
försäljningen — kontrollkoden skrivs på kvittot efter att det skapats.
Försäljningen kunde inte slutföras.

**Verifiering.** En inloggad användare kan slutföra en försäljning; kvittot
får kontrollkod och kopian räknas upp.


### 18.0.1.8.2 — 2026-12-18

**Reglerad:** Nej — felrättning. Inga reglerade funktioner ändras; bara
behörigheter.

**Vad som ändrades.** `point_of_sale.group_pos_manager` fick `perm_create`
(=1) på `pos.journal.entry`, `pos.receipt`, `pos.receipt.line`,
`pos.receipt.tax.line`, `pos.receipt.payment.line`, `pos.report.z`,
`pos.report.z.line`, `pos.report.x` och `pos.report.x.line`. `perm_unlink`
är fortfarande 0 (legal record).

**Varför det spelar roll.** Modulen var skriven för att köras som SUPERUSER
(`odoo shell`) — bara `pos.registration.unit` och export-wizarden hade
create-rätt. En **inloggad** användare fick:

```
Du har inte rättigheter att skapa Kassakvitto (pos.receipt)
— Ingen grupp tillåter denna åtgärd för närvarande.
```

Vid varje försäljning skapas kvitto + rader + journalrad + (vid Z) rapport —
allt nekades. Ingen kunde sälja i webbplatsen.

**Verifiering.** En inloggad användare kan slutföra en försäljning;
`create` på `pos.journal.entry` direkt nekas fortfarande (append-only).


### 18.0.1.8.1 — 2026-12-18

**Reglerad:** Nej — felrättning. Journalminnets innehåll, händelsetyper och
hash-kedjan är oförändrade.

**Vad som ändrades.** `_log_event()` skapar journalraden med `self.sudo().create(vals)`
i stället för `self.create(vals)`.

**Varför det spelar roll.** Ingen grupp har `perm_create` på
`pos.journal.entry` — tabellen är append-only (UPDATE/DELETE återkallade) och
ORM:ets `write`/`unlink` nekar ändringar. En **inloggad användare** fick
därför:

```
Du har inte rättigheter att skapa Cash Register Journal memory Entry
(pos.journal.entry) — Ingen grupp tillåter denna åtgärd för närvarande.
```

Följden: ingen kunde öppna en session eller slutföra en försäljning i
webbplatsen. Felet syntes inte vid utveckling eftersom `odoo shell` kör som
SUPERUSER (`__system__`), som kringgår ACL.

**Verifiering.** En inloggad användare kan öppna session och slutföra en
försäljning; journalraden skrivs och hash-kedjan håller.


### 18.0.1.8.0 — 2026-12-18

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §).

**Vad som ändrades.** Programversionsraden (`Programversion 18.0.1.6.0`)
togs bort från kvittots sidfot. Sidfoten har nu **en rad**:
modellbeteckningen `Odoo POS SE`.

**Varför.** Modellbeteckningen är den uppgift som ska stå där (4 kap. 6 §).
Programversionen hör inte till de obligatoriska uppgifterna a–m på ett
kassakvitto — den ska kunna läsas i klartext genom en funktion i
kassaregistret (4 kap. 4 §), vilket den gör: versionsnumret finns i
XML-exporten (`VersionsnummerForKassaregistret`) och i modulens
versionsinformation.

**Verifiering.** Kvittot visar `Odoo POS SE` i sidfoten och inget
programversionsnummer.


### 18.0.1.7.0 — 2026-12-18

**Reglerad:** Ja — kvittots innehåll (7 kap. 1 §).

**Vad som ändrades.** Två uppgifter i kvittots sidfot:

1. **Modellbeteckningen** ändrades från `ODOO18-SE` till **`Odoo POS SE`**.
   Beteckningen måste innehålla "SE" (4 kap. 6 §) — det gör den.
2. **Programversionen** ändrades från den hårdkodade `18.0.1.1.0` till
   **`18.0.1.6.0`** — den version som är deklarerad till Skatteverket.

**Varför det spelar roll.** Den hårdkodade strängen påstod en version som
var fem släpp gammal, medan modulen var 18.0.1.6.2 och deklarationen gällde
18.0.1.6.0. Ett versionsnummer ska vara en unik beteckning av programvarans
version och ändras vid varje förändring (4 kap. 3 §). En kontrollant som
jämför kvittot med deklarationen fick fel svar.

**Verifiering.** Kvittot visar `Odoo POS SE` och `Programversion 18.0.1.6.0`.


### 18.0.1.6.2 — 2026-12-17

**Reglerad:** Nej — felrättning. Spärren mot ändring av registrerad
försäljning är oförändrad; tre tekniska integrationsfält vitlistas.

**Vad som ändrades.** `write()` på `pos.order` blockerar alla fält utom en
vitlista när ordern är `paid`/`done` (6 kap. 1 § SKVFS 2021:17).
`pos_greengate_online` skriver `green_gate_signature`, `unit_id` och
`greengate_receipt_id` på ordern **efter** att den blivit `paid`
(`action_pos_order_paid` → `_greengate_register_receipt` →
`_sync_order_fields`). Kassaregistret ligger före GreenGate i MRO:n, så
spärren slog till:

```
A completed sale cannot be modified (6 kap. 1 § SKVFS 2021:17).
Blocked fields: greengate_receipt_id
```

Följden: en GreenGate-kassa kunde inte slutföra en försäljning. Fälten är
nu vitlistade.

**Varför det spelar roll.** De tre fälten är tekniska integrationsfält, inte
del av den registrerade försäljningsposten. Kassaregistrets egen kontrollkod
lagras på `pos.receipt`, inte på ordern — spärrens syfte är att skydda
belopp, rader och kvittonummer.

**Verifiering.** En GreenGate-försäljning kan slutföras; `write()` på
`amount_total` nekas fortfarande.


### 18.0.1.6.1 — 2026-12-17

**Reglerad:** Nej — felrättning. Journalminnets innehåll, händelsetyper,
hash-kedjan och kvittoutskriften är oförändrade.

**Vad som ändrades.** Två fält på `pos.journal.entry` var lagrade
(`store=True`): `currency_id` (related) och `display_name` (computed).
Tabellen är append-only — `init()`/`hooks.py` återkallar UPDATE och DELETE
från applikationsrollen (4 kap. 10 § SKVFS 2021:17). Odoo flushar lagrade
fält med en UPDATE direkt efter `create()`, och databasen nekade:

```
permission denied for table pos_journal_entry
```

Följden: **ingen journalrad kunde skrivas och ingen kassasession kunde
öppnas** — registret var i praktiken oanvändbart. Fälten är nu icke-lagrade
(`store=False`) och läses on demand.

**Varför det spelar roll.** Det var en självmotsägelse i konstruktionen:
append-only-skyddet och de lagrade fälten kunde inte gälla samtidigt.
Skyddet är kravet; fälten behöver inte lagras.

**Verifiering.** Session kan öppnas och journalrad skrivs. Hela sviten
(`test_kvittoutskrift`, `test_otillatna_funktioner`, `test_journal_entry`,
`test_journalminne_handelser`, `test_dagrapporter`, `test_xml_export`,
`test_registration_unit`, `blackbox`) ska köras om — se `testprotokoll.md`.


### 18.0.1.4.0 — 2026-11-02

**Reglerad:** Ja — journalminnets innehåll utökas med elva händelsetyper.

**Vad som ändrades.** De händelser som inte producerar någon order kan bara
fångas där de inträffar. Nu loggas de:

- `ParkeraRegistreradArtikel`, `OppnaParkering`, `RaderaParkeradArtikel`,
  `AndraParkeradArtikel` (4 kap. 5 §)
- `OppnaKassaladaVidNollforsaljning` (4 kap. 4 §)
- `ForandraVaxelkassa` vid start, ändring och stängning (4 kap. 6 §)
- `StallaPrisforfragan`, `AnvandaClear` (4 kap. 9 §)
- `StallaOmKlockan` med gammal tid, ny tid och differens (4 kap. 10 §)

**Varför det spelar roll.** Öppnings- och stängningsväxelkassan är
obligatoriska siffror i Z-dagrapporten. Utan dem blir rapporten ofullständig
och en kontrollant kan inte stämma av kassan.

**Verifiering.** 12 nya tester. Kedjan verifieras hålla efter samtliga nya
händelsetyper.

### 18.0.1.5.0 — 2026-11-02

**Reglerad:** Ja — ny exportfunktion enligt SKVFS 2021:16.

**Vad som ändrades.** Journalminnet kan exporteras till XML i det format
Skatteverket föreskriver. Elementnamnen är hämtade ordagrant ur
Skatteverkets schema — de är normerande, och ett felstavat namn ger en fil
som avvisas.

**Varför det spelar roll.** Utan exporten kan en kontrollant inte läsa in
registreringarna i sitt eget kontrollprogram. Exporten är ett krav, inte en
bekvämlighet.

**Ett fynd under arbetet.** Kontrollenhetens tillverkningsnummer måste vara
exakt 17 tecken enligt schemat. Värdet valideras nu vid inmatning, så felet
upptäcks när det görs — inte vid export.

**Verifiering.** 22 nya tester, inklusive validering mot Skatteverkets XSD.
En fil som inte validerar levereras aldrig.

---

## Öppna punkter

| Punkt | Status |
|---|---|
| Inskickning av deklaration för 18.0.1.5.0 | **Väntar — deadline 2026-12-18** |
| Manuell genomgång av 54 krav mot körande modul | Pågår |
| Blackbox-modul mot kontrollserver (9.1–9.4) | Ej påbörjad, separat deklaration |
