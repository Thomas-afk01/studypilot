# Process analysis per operations

Appunti sui concetti che tornano in ogni team operations: come si guarda un processo
prima di automatizzarlo.

## Lead time, cycle time, coda e WIP

- **Lead time**: tempo totale dal momento in cui il cliente (o il dipendente) fa la richiesta
  al momento in cui riceve la risposta.
- **Cycle time**: tempo in cui il lavoro è effettivamente in lavorazione, senza attese.
- **Coda (queue)**: lavoro in attesa di essere preso in carico.
- **WIP (work in progress)**: lavoro aperto contemporaneamente.
- **Regola di Little**: `WIP = throughput × tempo di attraversamento`. A parità di
  throughput, più WIP significa tempi di attraversamento più lunghi.

## Collo di bottiglia, SLA e throughput

- **Collo di bottiglia**: lo stadio con capacità inferiore alla domanda. È lì che si accumula
  la coda; spostare lavoro altrove non serve.
- **Throughput**: quanti elementi vengono completati per unità di tempo (es. ticket chiusi a
  settimana).
- **SLA (Service Level Agreement)**: tempo massimo concordato per rispondere o chiudere una
  richiesta; in un team interno si differenzia per priorità (es. urgente 1 giorno lavorativo,
  alta 2, normale 5, bassa 10).
- **Aging**: da quanti giorni un elemento è aperto; serve a intercettare i casi dimenticati.

## Come si analizza un processo (passi pratici)

1. **Osserva prima di proporre**: affiancati con chi fa il lavoro per 1-2 giorni e prendi
   nota di ogni passaggio, attesa e passaggio di mano.
2. **Mappa l'as-is**: disegna il flusso con tempi e canali (email, chat, telefono, gestionale).
3. **Raccogli numeri**: volume richieste, tempo di risposta, tasso di errore, rilavorazioni.
4. **Trova il vincolo**: individua lo stadio che limita il resto (collo di bottiglia).
5. **Elimina prima di automatizzare**: se un passaggio è inutile, toglierlo costa meno che
   scrivere codice per farlo più in fretta.
6. **Automatizza il minimo**: formula di foglio → script → tool interno, in quest'ordine.
7. **Misura il prima e il dopo**: ore risparmiate a settimana, tempo di risposta, errori
   evitati.

## Sprechi tipici (Lean, applicati a un ufficio)

- **Attese**: richieste ferme in una inbox o in attesa di un'informazione.
- **Rilavorazioni**: richieste incomplete da rimandare indietro; voci da correggere.
- **Passaggi di mano**: ogni volta che un ticket cambia persona si perde contesto.
- **Inventario**: file e dati che stanno lì senza essere usati.
- **Movimenti inutili**: copiare dati da un sistema all'altro a mano.
- **Over-processing**: report più complessi di quanto serva, controlli doppi.
- **Talento sprecato**: far fare a persone preparate copia-incolla ripetitivi.

## Process mining in pratica (senza software costoso)

- Esporta gli eventi con timestamp (creato, preso in carico, in attesa, chiuso).
- Calcola il tempo medio per stato: dove si ferma il lavoro?
- Calcola la distribuzione dei tempi di risoluzione: la coda è fatta di casi normali o di
  pochi casi dimenticati?
- Guarda il throughput per settimana e confrontalo con il WIP: la coda cresce?
- Chiediti: il collo di bottiglia è una persona, un'informazione che manca o una regola
  poco chiara?

## Metriche minime di un team ops

- Richieste aperte / chiuse per settimana.
- Tempo medio e mediano di prima risposta e di risoluzione.
- Percentuale di SLA rispettati.
- Ticket in aging oltre soglia.
- Percentuale di richieste che richiedono una rilavorazione.

## Come impostare un caso di miglioramento

Framework in 5 passi: **Discovery → Priorità → Soluzione minima → Misura → Itera**.
Parla sempre di baseline e di risultato atteso in numeri; dichiara cosa non farai e perché;
preferisci la soluzione più semplice che regge il volume.
