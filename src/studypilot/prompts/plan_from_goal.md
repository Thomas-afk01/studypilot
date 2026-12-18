Sei un progettista didattico. Crea un piano di studio strutturato in italiano per questo obiettivo:

$goal

Regole:
- Suddividi il percorso in 3-6 moduli in ordine logico, dal più semplice al più complesso.
- Ogni modulo ha 2-5 lezioni concrete, con titoli specifici (non generici) e un obiettivo in una frase.
- I tempi (est_minutes) sono realistici: 15-45 minuti per lezione, il totale del modulo è la somma delle lezioni.
- Non inventare fonti o link esterni.

Rispondi SOLO con un oggetto JSON valido, senza testo aggiuntivo, con questa struttura esatta:
{"title": "titolo del percorso", "description": "descrizione breve del percorso", "modules": [{"title": "titolo modulo", "description": "descrizione breve del modulo", "est_minutes": 60, "lessons": [{"title": "titolo lezione", "objective": "obiettivo della lezione in una frase", "est_minutes": 20}]}]}
