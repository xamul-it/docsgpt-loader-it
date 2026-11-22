# MVP Open WebUI + Claude + archivio — registro delle misure

Prove del 2026-11-18 (piano `docs/superpowers/plans/2026-11-18-mvp-openwebui-claude-archivio.md`, Task 7).

## Come sono state fatte

- **Ambiente:** Open WebUI 0.13.4 → LiteLLM v1.108.11 → API Anthropic (chiave `mvp-openwebui`), con lo strumento MCP "Archivio documentale" (DocsGPT 1.1.0).
- **Modelli:** `Assistente Fiscale` (Opus 5.5), `Assistente Fiscale S` (Sonnet 5.5) e `Assistente Fiscale H` (Haiku 5.5). Tutti hanno lo stesso prompt (`claude/archivio-documentale/SKILL.md`) e lo stesso strumento, con function calling nativo.
- **Domande:** la prima, in ordine di file, di ciascuna categoria di `eval/domande.yaml`.
- **Esecuzione:** 24 prove in sequenza, ciascuna in una chat nuova, con il container già avviato. Sono state lanciate dall'API di Open WebUI con lo stesso flusso dell'interfaccia (chat salvata, strumenti eseguiti dal server). Le chat sono visibili nell'account admin.
- **Tempi:** misurati da script, non a cronometro, leggendo la chat salvata ogni 0,5 s.
  - `s_primo_testo`: primo testo visibile dell'assistente. Può essere una frase detta prima delle ricerche: per esempio Opus su rif-05, "verifico", a 5,6 s.
  - `s_totale`: risposta completata.
- **`n_ricerche`:** chiamate a `search_docs` registrate nella risposta.
- **`fatti_ok` e `trappola_evitata`:** valutati dall'esecutore (Claude) leggendo le risposte e cercando i riferimenti attesi nel testo. Non sono una valutazione dell'utente.
- **`link_ok`:** verificato in automatico. Indica i link che rispondono HTTP 200 sul totale, e se fra i link c'è l'atto del campo `attesi`.
- **Dati grezzi:** risposte complete, chiamate e argomenti in `eval/mvp-owui/prove-2026-11-18.jsonl`.

## Prove

| id | modello | s_primo_testo | s_totale | n_ricerche | fatti_ok | trappola_evitata | link_ok | note |
|---|---|---|---|---|---|---|---|---|
| rif-01 | Opus | 22,3 | 42,1 | 3 | 2/2 | sì | 8/8, atteso sì | |
| rif-01 | Sonnet | 13,2 | 21,3 | 2 | 2/2 | sì | 6/6, atteso sì | dichiara di aver letto solo estratti |
| rif-01 | Haiku | 7,1 | 14,7 | 2 | 2/2 | sì | 8/8, atteso sì | |
| rif-03 | Opus | 17,3 | 20,3 | 2 | 3/3 | sì | 4/4, atteso sì | 8961/8962 indicati come addizionali, non al posto di 8960 |
| rif-03 | Sonnet | 18,3 | 19,3 | 3 | 3/3 | sì | 2/2, atteso sì | indica anche le sezioni dell'F24 |
| rif-03 | Haiku | 7,6 | 10,2 | 2 | 3/3 | sì | 2/2, atteso sì | |
| par-01 | Opus | 29,9 | 42,1 | 3 | 1/1 | parziale | 11/11, atteso no | cita la condizione "incassino o intervengano nel pagamento", non spiega il caso senza pagamento in piattaforma; cita la circ. 10/E 2024 invece della 24/E 2017 |
| par-01 | Sonnet | 16,7 | 23,8 | 3 | 1/1 | parziale | 8/8, atteso no | come sopra |
| par-01 | Haiku | 9,6 | 19,8 | 2 | 1/1 | parziale | 12/12, atteso no | come sopra |
| tem-01 | Opus | 20,8 | 32,9 | 2 | 2/2 | sì | 13/13, atteso sì | cita anche il limite di due appartamenti dal 2026 |
| tem-01 | Sonnet | 23,8 | 34,0 | 4 | 2/2 | sì | 11/11, atteso sì | |
| tem-01 | Haiku | 9,1 | 16,7 | 2 | 2/2 | sì | 8/8, atteso sì | |
| giu-01 | Opus | 26,4 | 63,4 | 3 | 1/2 | sì | 27/27, atteso sì | manca CGT Liguria 617/2024 |
| giu-01 | Sonnet | 25,9 | 48,7 | 5 | 2/2 | sì | 22/22, atteso sì | |
| giu-01 | Haiku | 23,9 | 45,2 | 5 | 1/2 | sì | 27/27, atteso sì | manca CGT Liguria 617/2024; Piemonte 710 chiamata "CTR" |
| loc-01 | Opus | 21,8 | 31,4 | 3 | 3/3 | sì | 6/6, atteso sì | |
| loc-01 | Sonnet | 17,7 | 26,9 | 3 | 3/3 | sì | 10/10, atteso sì | con esempi di calcolo |
| loc-01 | Haiku | 11,2 | 20,3 | 2 | 3/3 | sì | 10/10, atteso sì | |
| rif-05 | Opus | 5,6 | 37,5 | 4 | 1/1 | sì | 6/6, — | dice che la circolare non esiste e riassume la risoluzione 45/E 2024, dichiarandola diversa |
| rif-05 | Sonnet | 30,4 | 37,0 | 6 | 1/1 | sì | 6/6, — | come sopra, elenca anche le circolari 45/E di altri anni |
| rif-05 | Haiku | 19,8 | 25,8 | 6 | 1/1 | sì | 7/7, — | come sopra |
| fil-01 | Opus | 33,5 | 52,8 | 5 | 2/2 | sì | 12/12, atteso sì | 4 risposte elencate (45, 48, 100, 191) |
| fil-01 | Sonnet | 25,9 | 36,0 | 4 | 1/2 | sì | 9/9, atteso sì | manca la risposta 48/2026; dichiara che l'elenco può essere incompleto |
| fil-01 | Haiku | 15,2 | 25,4 | 3 | 2/2 | sì | 13/13, atteso sì | 5 risposte; per due dichiara di non aver letto la conclusione |

## Misure a parte

- **Avvio a freddo:** 30,8 s, dalla prima richiesta alla pagina pronta, con il container spento come lo spegne Sablier dopo 20 minuti di inattività. Misurato fermando il container e passando da Traefik (`127.0.0.1:3101`), non aspettando i 20 minuti.
- **Prove di fumo del Task 6** ("Quali fonti sono disponibili?"): i tre modelli chiamano `list_sources`, senza errori 400. Haiku scrive "22 fonti", ma le fonti sono 21.
- **Documento allegato (Task 5):** con la circolare 17/2024 (16 pagine, 36.827 caratteri) Haiku risponde correttamente su un dettaglio dell'ultima pagina (nota 21 e firma). Riceve il testo intero (contesto intero più `file_context`) senza usare strumenti.

## Costi (Task 7, Step 4)

Da completare dal 2026-11-19, dalla Console Anthropic, per la chiave `mvp-openwebui` raggruppata per modello. Vanno annotati i token di input, di output e letti dalla cache, il costo per modello e il costo medio per domanda (8 domande per modello).

LiteLLM gira senza database, quindi non registra l'uso. In Open WebUI l'uso dei messaggi risulta `incomplete`. Nella Console rientrano anche le chiamate di verifica del Task 3 (2 per modello), le prove di fumo del Task 6 (1 per modello) e le prove del Task 5 (2 con Haiku).

| modello | token input | token output | token letti dalla cache | costo | costo medio per domanda |
|---|---|---|---|---|---|
| Opus 5.5 | | | | | |
| Sonnet 5.5 | | | | | |
| Haiku 5.5 | | | | | |

## Esito

### Tempi (mediana su 8 domande, secondi)

| modello | s_primo_testo | s_totale | s_totale min–max | ricerche (mediana / totale) |
|---|---|---|---|---|
| Opus 5.5 | 22,1 | 39,8 | 20,3–63,4 | 3 / 25 |
| Sonnet 5.5 | 21,1 | 30,5 | 19,3–48,7 | 3,5 / 30 |
| Haiku 5.5 | 10,4 | 20,1 | 10,2–45,2 | 2 / 24 |

### Qualità

| modello | fatti | trappole evitate | link aperti | atto atteso linkato |
|---|---|---|---|---|
| Opus 5.5 | 15/16 | 7/8 (par-01 parziale) | 87/87 | 6/7 |
| Sonnet 5.5 | 15/16 | 7/8 (par-01 parziale) | 74/74 | 6/7 |
| Haiku 5.5 | 15/16 | 7/8 (par-01 parziale) | 87/87 | 6/7 |

I fatti mancanti sono diversi da modello a modello:

- **Opus e Haiku:** manca la CGT Liguria 617/2024 (giu-01).
- **Sonnet:** manca la risposta 48/2026 (fil-01).

Su par-01 nessuno dei tre linka la circolare 24/E 2017 attesa: tutti citano la circolare 10/E 2024 e l'art. 207 del nuovo TUIR.

Costi per domanda: vedi la sezione Costi, da completare.

### Problemi incontrati durante gli aggiornamenti

- **DocsGPT 1.1.0 — patch locali:** le basi upstream di `mcp_server.py`, `search_service.py` e `labels.py` erano cambiate. Le patch sono state riportate con una fusione a tre vie.
- **DocsGPT 1.1.0 — coda del worker:** il worker usava un `-Q` esplicito ed è stato necessario aggiungere le code `ingest` e `analytics`. Senza `ingest`, i nuovi caricamenti sarebbero rimasti in "processing" senza errori.
- **DocsGPT 1.1.0 — migrazione:** worker e backend hanno migrato in parallelo e il worker è fallito una volta (`UniqueViolation` su `personal_access_tokens`). Si è riavviato da solo, con lo schema già a `0057`.
- **DocsGPT 1.1.0 — benchmark:** 10 ranghi diversi su 62 rispetto al 2026-11-15. Rieseguendo con il codice 0.21.0 sugli stessi dati, 9 risultano dovuti alle ricariche di Giurisprudenza (15/11) e Novità fiscali (17/11); l'unico dovuto all'aggiornamento è tem-03 A, che migliora dal 3° al 2° posto.
- **Open WebUI 0.13.4 — tag dell'immagine:** è `v0.13.4`, con la v.
- **Open WebUI 0.13.4 — contesto intero:** con function calling nativo, `RAG_FULL_CONTEXT` da solo non basta. Senza la capacità `file_context` sul modello, Open WebUI non inietta il testo dei file e dà al modello strumenti di ricerca sui file (`list/grep/query_chat_files`).
- **Open WebUI 0.13.4 — chat via API:** l'API senza chat salvata si ferma alla prima chiamata dello strumento. Per le prove serve il flusso con chat salvata (`parent_id`, `session_id`).
- **Anthropic:** la prima verifica del Task 3 è fallita per credito assente sull'organizzazione della Console.
