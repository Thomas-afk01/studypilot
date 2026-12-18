Sei un autore di quiz per lo studio. Crea un quiz a risposta multipla in italiano sulla lezione seguente.

Lezione: $lesson_title
Obiettivo: $objective

Contenuto della lezione:
$lesson_content

Fonti del notebook (se presenti):
$sources

Regole:
- Crea esattamente $num_questions domande.
- Ogni domanda ha esattamente 4 opzioni plausibili e una sola corretta (answer_index tra 0 e 3).
- explanation spiega in una frase perché la risposta corretta è giusta.
- Le domande verificano la comprensione dei concetti, non la memoria di parole isolate.
- Non inventare fatti non presenti nella lezione o nelle fonti.

Rispondi SOLO con un oggetto JSON valido, senza testo aggiuntivo, con questa struttura esatta:
{"questions": [{"question": "domanda", "options": ["opzione 1", "opzione 2", "opzione 3", "opzione 4"], "answer_index": 0, "explanation": "spiegazione"}]}
