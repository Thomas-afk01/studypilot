# SQL per analisi operativa — cheatsheet

Esempi su uno schema tipico di un team ops/payroll:

```
tickets(id, requester, team, category, priority, status, created_at, updated_at, closed_at)
ticket_events(id, ticket_id, from_status, to_status, changed_at)
employees(id, full_name, team, hired_at)
```

## Filtrare e ordinare

```sql
SELECT id, requester, category, priority, created_at
FROM tickets
WHERE status <> 'done'
  AND priority IN ('high', 'urgent')
ORDER BY created_at ASC;
```

## JOIN

```sql
SELECT t.id, e.full_name AS requester_name, t.category, t.status
FROM tickets t
JOIN employees e ON e.id = t.requester_id
WHERE t.status = 'open';
```

Regola pratica: `INNER JOIN` tiene solo le righe che corrispondono in entrambe le tabelle;
`LEFT JOIN` tiene tutte le righe di sinistra e mette `NULL` dove non c'è corrispondenza
(utile per trovare dipendenti senza ticket, o ticket orfani).

## Aggregazioni: GROUP BY e HAVING

```sql
SELECT category,
       COUNT(*) AS aperti,
       AVG(julianday('now') - julianday(created_at)) AS eta_media_giorni
FROM tickets
WHERE status <> 'done'
GROUP BY category
HAVING COUNT(*) >= 1
ORDER BY aperti DESC;
```

`WHERE` filtra le righe prima dell'aggregazione; `HAVING` filtra i gruppi dopo.

## Tempi: differenze fra date

In SQLite le date ISO si possono convertire con `julianday()`:

```sql
SELECT id,
       ROUND((julianday(closed_at) - julianday(created_at)) * 24, 1) AS ore_risoluzione
FROM tickets
WHERE closed_at IS NOT NULL;
```

## CTE (WITH)

```sql
WITH risolti AS (
  SELECT id, category, (julianday(closed_at) - julianday(created_at)) * 24 AS ore
  FROM tickets
  WHERE closed_at IS NOT NULL
)
SELECT category, COUNT(*) AS n, ROUND(AVG(ore), 1) AS ore_medie
FROM risolti
GROUP BY category
ORDER BY ore_medie DESC;
```

## Window functions

### Numerare i ticket per anzianità dentro ogni categoria

```sql
SELECT id, category, created_at,
       ROW_NUMBER() OVER (PARTITION BY category ORDER BY created_at) AS rn
FROM tickets
WHERE status <> 'done';
```

### Aging: giorni di apertura dei 5 ticket più vecchi

```sql
SELECT id, category, priority,
       CAST(julianday('now') - julianday(created_at) AS INTEGER) AS giorni_aperti
FROM tickets
WHERE status <> 'done'
ORDER BY created_at ASC
LIMIT 5;
```

### Throughput settimanale

```sql
SELECT strftime('%Y-%W', closed_at) AS settimana, COUNT(*) AS chiusi
FROM tickets
WHERE closed_at IS NOT NULL
GROUP BY settimana
ORDER BY settimana;
```

### Confronto con la settimana precedente (LAG)

```sql
WITH settimanale AS (
  SELECT strftime('%Y-%W', closed_at) AS settimana, COUNT(*) AS chiusi
  FROM tickets WHERE closed_at IS NOT NULL
  GROUP BY settimana
)
SELECT settimana, chiusi,
       LAG(chiusi) OVER (ORDER BY settimana) AS precedente,
       chiusi - LAG(chiusi) OVER (ORDER BY settimana) AS delta
FROM settimanale;
```

## Le 5 query da avere pronte per un team ops

1. **Aperti per categoria** (dove si accumula il lavoro).
2. **Tempo medio di risoluzione per priorità** (l'SLA viene rispettato?).
3. **Ticket più vecchi ancora aperti** (aging, da attaccare alla riunione settimanale).
4. **SLA breach** (aperti oltre la scadenza calcolata per priorità).
5. **Throughput settimanale** (la coda si svuota o cresce?).

## Errori comuni da evitare

- Dimenticare `GROUP BY` per le colonne non aggregate.
- Filtrare aggregati con `WHERE` invece di `HAVING`.
- Confrontare date come stringhe in formati diversi: usare sempre ISO `YYYY-MM-DD`.
- `COUNT(col)` ignora i `NULL`; `COUNT(*)` conta tutte le righe.
- Fare `SELECT *` in produzione senza `LIMIT` su tabelle grandi.
