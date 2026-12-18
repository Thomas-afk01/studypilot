# Operations & Payroll Automation — piano di studio 14 giorni

Percorso per progettare automazioni e strumenti interni per team payroll e operations:
dominio, SQL, fogli di calcolo, AI con controllo e metodo di analisi dei processi.

## 1. Contesto: operations e payroll automation

### Dove si perde tempo in un team payroll

Osserva i processi di un team payroll e individua i passaggi manuali: raccolta presenze,
richieste ferie e malattia, voci variabili, controlli pre-chiusura. Scrivi per ognuno chi lo
fa, quanto costa e che errore genera. (25 min)

- Il lavoro unisce analisi del problema (product management) ed esecuzione (sviluppo di
  strumenti interni).
- L'utente interno è il team payroll: i tool aumentano efficienza e qualità dell'output.

### I dati che arrivano al team payroll

Elenca le fonti di dati del team (timbrature, anagrafiche, richieste, voci di periodo) e per
ciascuna chi la produce e in che formato arriva. (20 min)

- Timbrature, anagrafiche, richieste ferie/malattia e voci di periodo sono gli input
  principali.
- Ogni input arriva in un formato diverso: CSV, Excel, email, PDF.

### Come scegliere cosa automatizzare

Applica la matrice impatto × sforzo a 5 candidati del team payroll e scegli il primo da
affrontare. (30 min)

- Parti da processi ad alto volume, bassa complessità e errore frequente.
- Preferisci la soluzione più semplice che regge il volume: formula, no-code, script, app.
- Misura sempre un prima e un dopo (ore risparmiate, errori evitati, tempo di risposta).

## 2. Payroll italiano essenziale

### Cedolino e voci della busta paga

Cosa contiene un cedolino: retribuzione lorda, voci fisse e variabili, conguagli, trattenute.
Impara a leggere un cedolino reale e a riconoscere ogni voce. (25 min)

- **RAL**: retribuzione annua lorda.
- **Cedolino**: documento mensile con competenze e trattenute.
- **Conguaglio**: rettifica fra quanto pagato e quanto dovuto.

### Lordo, netto, IRPEF, contributi e detrazioni

Dalla RAL al netto: contributi previdenziali a carico del dipendente, IRPEF per scaglioni,
addizionali regionali e comunali, detrazioni. Numeri 2026: IRPEF 23% fino a 28.000 €, 33% da
28.000 a 50.000 €, 43% oltre; IVS dipendente ~9,19%, azienda ~23,81%. (30 min)

- Contributi **INPS/IVS**: 9,19% a carico del dipendente, 23,81% a carico dell'azienda.
- **Detrazioni**: riducono l'IRPEF dovuta.
- **Addizionali**: regionali e comunali, calcolate sul reddito complessivo.

### TFR, CU, F24, LUL e calendario adempimenti

Sigle da conoscere e saper collegare al calendario: **TFR** (accantonamento liquidazione),
**CU** (Certificazione Unica, entro il 16 marzo), **F24** (versamenti fiscali e
contributivi), **DM10** (denuncia contributiva mensile), **LUL** (Libro Unico del Lavoro).
(25 min)

- Collega ogni sigla a chi la produce, chi la riceve e entro quando.
- Chiedi al team payroll: quali di queste scadenze sono più a rischio errore?

### Errori tipici del team payroll

Ritardi nella chiusura mensile, voci errate, conguagli sbagliati, anomalie di timbratura
scoperte tardi, richieste ferie senza date complete. Per ogni errore chiediti: si può
prevenire con un controllo automatico? (20 min)

- Elenca 5 errori ricorrenti e per ciascuno il controllo che li previene.
- Collega l'elenco ai tre progetti del tuo portfolio.

## 3. SQL per analisi operativa

### SELECT, WHERE e JOIN

Recuperare e incrociare dati da più tabelle. Esercizio: tabella ticket e tabella dipendenti,
trova i ticket per dipendente. (30 min)

### GROUP BY, HAVING e aggregazioni

Contare, sommare, fare medie per categoria e stato; filtrare i gruppi con HAVING. Esercizio:
numero di ticket aperti per categoria nel database demo di `ops-request-tracker`. (25 min)

### CTE, date diff e window functions

`WITH`, differenze fra date, `ROW_NUMBER()`, `LAG()`. Esercizio: aging dei ticket aperti e
throughput settimanale con una window function. (40 min)

### Query utili su un team ops

Scrivi e salva 5 query pronte: ticket per categoria, tempo medio di risoluzione, ticket più
vecchi, SLA breach, throughput per settimana. (30 min)

## 4. Google Sheets, Apps Script e no-code

### Formule chiave: FILTER, QUERY, XLOOKUP

`FILTER` per estrarre sottoinsiemi, `QUERY` per interrogare come SQL, `XLOOKUP` per
collegare tabelle. Esercizio: ricostruisci il riepilogo ore di `payroll-timesheet-auditor`
in un foglio. (30 min)

### Pivot, IMPORTRANGE e data validation

Tabelle pivot per i riepiloghi, `IMPORTRANGE` per unire fonti diverse, validazione dati per
prevenire input sbagliati. (20 min)

### Apps Script e trigger

Leggere e scrivere su un foglio da Apps Script, usare `onEdit` e trigger temporizzati,
chiamare un webhook. Esercizio: email di richiesta ferie → riga su Sheets + notifica. (30 min)

### Workflow no-code con n8n

Concetti di trigger, azione e webhook; guarda n8n in locale. Disegna due workflow: richiesta
ferie → Sheets → notifica Slack; nuovo ticket → messaggio. (25 min)

## 5. Process analysis per operations

### Mappa del processo e cycle time

Disegna il flusso as-is "richiesta → chiusura" con tempi e attese. Distingui lead time e
cycle time, coda e WIP. (25 min)

### Collo di bottiglia, SLA e throughput

Identifica dove si accumula il lavoro; definisci SLA per priorità; misura il throughput
settimanale. Esercizio: usa `/api/metrics` di `ops-request-tracker`. (25 min)

### Lean e process mining in pratica

Automatizzare non basta: prima elimina gli sprechi. Concetti di value stream mapping,
rilavorazione, automazione vs eliminazione. (20 min)

## 6. AI per l'operatività

### LLM API e structured output

Chiamare un'API OpenAI-compatible, chiedere JSON strutturato, validarlo e gestire gli errori
(come in `hr-mail-triage-agent`). Esercizio: collega il triage a un endpoint locale Ollama.
(35 min)

### Agenti con fallback deterministico

Quando usare un LLM e quando regole deterministiche: confidence, revisione umana, retry e
fallback. Ripassa la pipeline di `hr-mail-triage-agent`. (25 min)

### Privacy e dati HR

Non inviare dati personali a provider cloud senza necessità; modalità offline; log di
revisione; cosa può vedere il provider. (20 min)

### Quando NON usare l'AI

Casi in cui una formula di foglio o una regola è migliore: costi, determinismo, audit,
velocità. Prepara 3 esempi concreti da mostrare a un team. (15 min)

## 7. Progetto finale e metodo di lavoro

### Un caso pratico in 120 minuti

Framework: Discovery → Priorità → Soluzione minima → Misura → Itera. Applicati a un caso: il
team Payroll perde 10 ore a settimana in richieste via email, cosa fai nei primi 30/60/90
giorni? (120 min)

### Presentare i propri strumenti in 60 secondi

Per ognuno dei tuoi strumenti: problema, soluzione, scelta tecnica chiave, numero di impatto.
Registrati e riascoltati. (30 min)

### Raccontare il lavoro con struttura e numeri

Prepara 3 storie STAR con numeri: automazione di una pipeline dati, apprendimento rapido di
uno stack, uso pragmatico dell'AI. Poi annota le domande da fare a un team che adotterebbe i
tuoi tool. (30 min)
