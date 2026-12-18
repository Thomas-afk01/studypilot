# Payroll italiano — glossario operativo

Note di studio per chi entra in un team payroll e deve capire i termini che sente ogni giorno.

## Busta paga e cedolino

- **Cedolino (busta paga)**: documento mensile che elenca competenze (quanto spetta) e
  trattenute (quanto si toglie). La somma delle competenze meno le trattenute dà il netto.
- **Voci fisse**: presenti ogni mese (paga base, scatti, superminimo, indennità).
- **Voci variabili**: cambiano di mese in mese (straordinari, trasferte, premi, buoni pasto,
  ferie godute, permessi, malattia).
- **Conguaglio**: rettifica calcolata dopo per allineare quanto pagato a quanto dovuto
  (es. conguaglio IRPEF a fine anno o dopo un aumento).
- **Codice voce**: identificativo usato dal software paghe per ogni tipo di competenza o
  trattenuta; è il campo su cui il team payroll lavora di più.

## Dalla RAL al netto

1. **RAL (Retribuzione Annua Lorda)**: stipendio lordo annuo previsto dal contratto.
2. **Contributi previdenziali (INPS / IVS)**: la quota a carico del dipendente è circa il
   **9,19%** della retribuzione imponibile; la quota a carico dell'azienda è circa il
   **23,81%**. Sull'imponibile contributivo incidono anche le voci accessorie.
3. **Imponibile fiscale**: lordo meno contributi a carico del dipendente.
4. **IRPEF**: imposta sul reddito delle persone fisiche, calcolata a scaglioni. Nel 2026:
   **23%** fino a 28.000 €, **33%** da 28.000 a 50.000 €, **43%** oltre 50.000 €.
5. **Detrazioni**: riducono l'IRPEF dovuta (lavoro dipendente, carichi di famiglia).
6. **Addizionali regionali e comunali**: si aggiungono all'IRPEF, calcolate sul reddito
   complessivo.
7. **Netto**: imponibile fiscale − IRPEF netta − addizionali + eventuali rimborsi.

## Contributi, TFR e adempimenti

- **DM10**: denuncia mensile dei contributi previdenziali e delle retribuzioni imponibili.
- **F24**: modello di versamento unico per imposte, contributi e altre somme dovute all'Erario
  o agli enti previdenziali.
- **TFR (Trattamento di Fine Rapporto)**: accantonamento annuale dovuto al lavoratore in caso
  di cessazione del rapporto; matura sulla retribuzione utile e viene rivalutato.
- **CU (Certificazione Unica)**: riassunto fiscale annuale dei redditi corrisposti; viene
  consegnata dal datore di lavoro entro il **16 marzo**.
- **LUL (Libro Unico del Lavoro)**: registro obbligatorio con tutte le scritture relative ai
  dipendenti (ore, presenze, retribuzioni), tenuto in formato elettronico.
- **INAIL**: assicurazione obbligatoria contro gli infortuni e le malattie professionali.

## Assenze, presenze e richieste

- **Ferie**: giorni di riposo retribuito maturati durante l'anno.
- **Permessi (ROL)**: permessi retribuiti e riduzioni orario di lavoro, maturati e usufruiti
  in ore.
- **Malattia**: assenza per malattia con certificato; il datore di lavoro riceve la
  comunicazione e applica la retribuzione prevista dal CCNL e le indennità INPS.
- **Ponte**: giorno di ferie o permesso posto tra due giorni festivi o davanti al weekend.
- **Trasferta**: giorni di lavoro fuori dalla sede abituale; genera rimborsi spese o indennità.

## Dati che arrivano al team payroll

- **Timbrature e presenze**: ore lavorate, straordinari, notturni, festivi, weekend.
- **Anagrafiche**: codice fiscale, IBAN, residenza, contratto, data assunzione/cessazione.
- **Richieste**: ferie, permessi, malattia, contatti con l'INPS, certificati.
- **Voci di periodo**: premi, aumenti, trasferte, buoni pasto, rimborsi.

## Errori che costano

- **Chiusura mensile in ritardo** perché mancano dati o ci sono anomalie scoperte tardi.
- **Timbrature incomplete o duplicate** (entrata senza uscita, turni sovrapposti, orari
  scritti in formato sbagliato).
- **Richieste senza date** (ferie "dal 3 al..." senza fine) che costringono a un giro di
  email per ogni voce.
- **Voci errate o applicate due volte** (es. bonus che compare in due cedolini).
- **IBAN o codice fiscale sbagliati** che generano pagamenti rifiutati o comunicazioni scartate.
- **Scadenze mancate** (CU di marzo, F24, DM10) per input che arrivano tardi.

## Cosa automatizzare per primo in un team payroll

1. Validazione dei dati di input (timbrature, anagrafiche) **prima** della chiusura.
2. Smistamento della inbox delle richieste con categoria, priorità e date estratte.
3. Report automatico delle anomalie con evidenza per gravità e foglio Excel pronto per la
   revisione umana.
4. Cruscotto delle richieste con SLA, tempo per stato e colli di bottiglia.
