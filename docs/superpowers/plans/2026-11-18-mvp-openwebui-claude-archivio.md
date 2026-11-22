# MVP: Open WebUI + Claude + archivio DocsGPT — piano d'azione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** un utente (l'amministratore) usa Open WebUI con Claude e l'archivio DocsGPT via MCP, e misuriamo tempi di risposta, costi, qualità, uso di cartelle-progetto e sorgenti, con tre modelli, per decidere i passi successivi.

**Architecture:** si aggiornano le due istanze esistenti (DocsGPT 0.21.0 → 1.1.0, Open WebUI 0.8.12 → 0.13.4). Open WebUI parla con Claude attraverso un proxy LiteLLM (API nativa Anthropic, con prompt caching) e usa come strumento il server MCP di DocsGPT (`search_docs`, `list_sources`) sulla rete Docker interna. Il "modello" visibile è un modello personalizzato di Open WebUI, "Assistente Fiscale", con il prompt di `claude/archivio-documentale/SKILL.md`.

**Tech Stack:** Docker Compose, DocsGPT 1.1.0 (`arc53/docsgpt`), Open WebUI 0.13.4 (`ghcr.io/open-webui/open-webui`), LiteLLM proxy (`ghcr.io/berriai/litellm`), Claude API (`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`).

**Spec:** richiesta dell'utente del 2026-11-18 (in questo piano: MVP a utente singolo; scelta del modello da decidere sull'esito) e matrice DocsGPT/Open WebUI della stessa conversazione.

## Global Constraints

- Versioni fissate, mai `latest`: `DOCSGPT_IMAGE_TAG=1.1.0`; Open WebUI `0.13.4`; LiteLLM a una versione stabile esplicita.
- Un solo utente: l'admin esistente di Open WebUI. Niente SSO, gruppi, filtro delle domande, marchio: sono fuori dall'MVP.
- Chiavi (Anthropic, agente DocsGPT) solo in file `.env` fuori dal repository o non tracciati; mai nei file versionati né nei log.
- Una chiave API Anthropic dedicata, chiamata `mvp-openwebui`, così i costi dell'MVP si leggono separati nella Console.
- I lavori lunghi (dump, ripristini) partono con `setsid nohup ... > log 2>&1 &`, non in background di sessione.
- Limiti `UPLOAD_MAX_*` di DocsGPT: restano come sono (decisione presa, CLAUDE.md).
- Disco `/home` al 95% (48 GB liberi): i backup vanno in `/home/htpc/backup/2026-11-18/` solo dopo aver verificato lo spazio; pgvector pesa 13 GB, postgres 70 MB, `data/` 11 GB, Open WebUI 3,2 GB.
- Il ricaricamento mensile del 1° dicembre dipende da DocsGPT: l'aggiornamento deve lasciare funzionanti `loader/carica_docsgpt.py` e l'MCP.

## Review Focus

1. **Patch locali dopo l'aggiornamento di DocsGPT:** se upstream 1.1.0 ha cambiato `mcp_server.py`, `search_service.py`, `retriever/labels.py` o il percorso di Python/Flask, il mount delle patch può rompere il backend o riportare `search_docs` alla versione originale senza errori visibili. Atteso: stessi ranghi del benchmark del 2026-11-15 (Task 1, Step 6).
2. **Parametri rifiutati da Claude 5.5:** Open WebUI può inviare `temperature`/`top_p`; su Opus 5.5 e Sonnet 5.5 producono un errore 400. Atteso: risposta normale (Task 3, `drop_params`, e Task 6, Step 2).
3. **Contesto che cresce con le ricerche:** ogni `search_docs` restituisce circa 50.000 caratteri; con 4–5 ricerche la richiesta è grande e lenta. Atteso: nessun errore di contesto o timeout dello strumento (timeout MCP ≥ 60 s), tempi registrati (Task 7).
4. **Avvio a freddo di Sablier:** il container Open WebUI si spegne dopo 20 minuti; la prima richiesta paga l'avvio. Atteso: misurato a parte, non mescolato ai tempi delle domande (Task 7).
5. **Documenti lunghi o scansionati caricati dall'utente:** con il contesto intero, un fascicolo di centinaia di pagine fa crescere costi e tempi; un PDF scansionato senza testo arriva vuoto al modello. Atteso: la risposta dice che il documento non è leggibile invece di inventare (Task 5, Step 2; casi limite lasciati all'utente di test).

---

### Task 1: Aggiornare DocsGPT da 0.21.0 a 1.1.0 con le patch locali

**Files:**
- Modify: `.env` (`DOCSGPT_IMAGE_TAG`, `LLM_NAME`, `ENCRYPTION_SECRET_KEY`)
- Modify, se upstream è cambiato: `patches/mcp_server.py`, `patches/search_service.py`, `patches/labels.py`, `patches/flask_form_limit.*`, `docker-compose-standalone.yaml` (percorsi dei mount)
- Update: `patches/mcp_server.py.upstream`, `patches/search_service.py.upstream`; Create: `patches/labels.py.upstream`
- Create: `eval/risultati-2026-11-18-dopo-1.1.jsonl`

**Interfaces:**
- Produces: MCP su `http://docsgpt-backend-1:7091/mcp/` (rete `docsgpt_default`) con `search_docs(query, keywords, max_documents, sources)` e `list_sources()` invariati; autenticazione `Authorization: Bearer <chiave agente "Archivio documentale">`.

- [ ] **Step 1: Spazio e backup.** Verificare con `df -h /home` che ci siano almeno 30 GB liberi. Poi lanciare staccati:
  - `pg_dump -Fc` di `docsgpt` (container `docsgpt-postgres-1`) e di `docsgpt_vectors` (`docsgpt-pgvector-1`);
  - un archivio di `data/`;
  - una copia di `.env` e di `docker-compose-standalone.yaml`.

  Destinazione: `/home/htpc/backup/2026-11-18/docsgpt/`. Atteso: i dump si rileggono con `pg_restore -l` senza errori.
- [ ] **Step 2: Note di aggiornamento.** Leggere in `docs/content/upgrading.mdx` (upstream) le sezioni 1.0.0 e 1.1.0, in particolare `ENCRYPTION_SECRET_KEY` ("da impostare prima dell'aggiornamento") e `LLM_NAME=docsgpt-local` per restare sul modello ospitato. Decidere il valore di `ENCRYPTION_SECRET_KEY` solo dopo aver letto che cosa succede ai dati già cifrati con la chiave di default.
- [ ] **Step 3: File upstream nuovi senza avviare nulla.** Estrarre dall'immagine `arc53/docsgpt:1.1.0` (con `docker create` + `docker cp`, poi `docker rm`) i file `docsgpt/mcp_server.py`, `docsgpt/services/search_service.py` e `docsgpt/retriever/labels.py`, più la versione di Python e di Flask. Fare lo stesso con `labels.py` dall'immagine 0.21.0, per avere una base.
- [ ] **Step 4: Fusione a tre vie per ogni patch.** Confrontare la vecchia base (`*.upstream`) con il nuovo upstream:
  - se la base non è cambiata, la patch resta com'è;
  - se è cambiata, riportare le modifiche locali sul nuovo file e aggiornare la copia `.upstream`.

  Correggere i percorsi dei mount nel compose se l'immagine li ha spostati (per esempio `python3.12`).
- [ ] **Step 5: Aggiornamento.** Impostare `DOCSGPT_IMAGE_TAG=1.1.0` e le variabili dello Step 2, poi `docker compose -f docker-compose-standalone.yaml up -d`. Atteso: nei log di backend e worker le migrazioni Alembic applicate (compresa la `0057`) e nessun traceback; `curl -s 127.0.0.1:7091/api/health` (o l'endpoint equivalente nella 1.1) risponde 200.
- [ ] **Step 6: Regressione della ricerca.** Eseguire `patches/test_search_service.py` come dice la sua intestazione: atteso OK. Poi eseguire `eval/bench.py` come dice la sua intestazione, scrivendo in `eval/risultati-2026-11-18-dopo-1.1.jsonl`. Confronto con `eval/risultati-2026-11-15-dopo-issue7.jsonl`:
  - per ogni coppia (`id`, `mode`): stessi `ranks` e stesso `fuori`;
  - `sec` mediano non oltre +50%.

  Ogni differenza va spiegata prima di proseguire.
- [ ] **Step 7: Il caricamento funziona ancora.** Lanciare `python -m pytest loader -q`: atteso tutto verde. Poi una chiamata reale a `list_sources` via MCP con la chiave dell'agente: atteso l'elenco delle fonti, con lo stesso numero di prima dell'aggiornamento (annotato allo Step 1).
- [ ] **Step 8: Ripristino, se uno degli Step 5–7 fallisce senza correzione.** Rimettere `DOCSGPT_IMAGE_TAG=0.21.0`, ripristinare i dump dello Step 1 e riavviare.

### Task 2: Aggiornare Open WebUI da 0.8.12 a 0.13.4

**Files:**
- Modify: `/home/htpc/containers/open-webui/docker-compose.yaml` (immagine fissata, rete esterna `docsgpt_default`)
- Create: `/home/htpc/containers/open-webui/.env`

**Interfaces:**
- Produces: Open WebUI raggiungibile come prima (`https://ilz.duckdns.org:3100`, Traefik + Sablier) e in grado di risolvere `docsgpt-backend-1` sulla rete `docsgpt_default`.

- [ ] **Step 1: Backup.** Fermare il container e copiare `data/` e `docker-compose.yaml` in `/home/htpc/backup/2026-11-18/open-webui/`. Atteso: `webui.db` copiato e leggibile con `sqlite3 ... "pragma integrity_check"` → `ok`.
- [ ] **Step 2: Compose.** Immagine `ghcr.io/open-webui/open-webui:<tag 0.13.4>`; verificare con `docker pull` il nome esatto del tag (`v0.13.4` o `0.13.4`). Aggiungere la rete esterna `docsgpt_default` lasciando `open-webui_default` e l'etichetta `traefik.docker.network=open-webui_default`.
- [ ] **Step 3: Avvio.** `docker compose up -d`. Atteso: nei log le migrazioni del database senza errori, login dell'admin riuscito, le 16 chat esistenti visibili. Da dentro il container, `docsgpt-backend-1:7091` deve rispondere.
- [ ] **Step 4: Ripristino, se lo Step 3 fallisce.** Rimettere l'immagine 0.8.12 (`ea51ab128ef7…`) e la cartella `data/` del backup.

### Task 3: Proxy LiteLLM verso Claude

**Files:**
- Modify: `/home/htpc/containers/open-webui/docker-compose.yaml` (servizio `litellm`, solo sulla rete interna, nessuna porta pubblicata)
- Create: `/home/htpc/containers/open-webui/litellm/config.yaml`
- Modify: `/home/htpc/containers/open-webui/.env` (`ANTHROPIC_API_KEY` della chiave `mvp-openwebui`, `LITELLM_MASTER_KEY`)

**Interfaces:**
- Produces: endpoint compatibile OpenAI `http://litellm:4000/v1` con i modelli `claude-opus-5-5`, `claude-sonnet-5-5` e `claude-haiku-5-5`.

- [ ] **Step 1: Configurazione.** In `config.yaml`, per ciascuno dei tre modelli: `model: anthropic/<id>`, `api_key: os.environ/ANTHROPIC_API_KEY` e `cache_control_injection_points` sul messaggio di sistema e sull'ultimo messaggio. In `litellm_settings`: `drop_params: true`. Prima di scrivere, verificare i nomi esatti delle chiavi sulla documentazione LiteLLM della versione scelta.
- [ ] **Step 2: Verifica diretta.** Con `curl`, da dentro la rete, inviare a `http://litellm:4000/v1/chat/completions` la stessa richiesta due volte di seguito, con un messaggio di sistema di almeno 5.000 token (per esempio il testo di `SKILL.md` ripetuto), con il parametro `temperature` e con il modello `claude-opus-5-5`. Atteso:
  - risposta 200 entrambe le volte (quindi `temperature` è stato scartato);
  - nella seconda risposta i token in cache (`cache_read_input_tokens` o il campo equivalente esposto da LiteLLM) maggiori di 0.

### Task 4: Collegare Open WebUI a LiteLLM e all'MCP dell'archivio

**Files:**
- Configurazione nel database di Open WebUI tramite l'interfaccia di amministrazione (nessun file versionato)

**Interfaces:**
- Consumes: `http://litellm:4000/v1` (Task 3); MCP `http://docsgpt-backend-1:7091/mcp/` (Task 1).
- Produces: connessione "LiteLLM" e strumento MCP "Archivio documentale" utilizzabili dai modelli.

- [ ] **Step 1: Connessione al modello.** In Admin → Connections, aggiungere una connessione OpenAI con URL `http://litellm:4000/v1` e la chiave `LITELLM_MASTER_KEY`. Lasciare attiva la connessione Ollama. Atteso: i tre modelli Claude compaiono nel selettore.
- [ ] **Step 2: Strumento MCP.** In Admin → Settings → Integrations / External Tools, aggiungere una connessione di tipo **MCP (Streamable HTTP)** (non OpenAPI), con URL `http://docsgpt-backend-1:7091/mcp/`, autenticazione Bearer con la chiave dell'agente "Archivio documentale" e timeout di almeno 60 s. Atteso: la verifica della connessione elenca `search_docs` e `list_sources`.

### Task 5: Documenti dell'utente letti per intero

I documenti che l'utente carica nella chat o nella cartella-progetto sono il materiale da studiare dal punto di vista normativo, non un secondo archivio: il RAG resta DocsGPT via MCP. Il modello deve quindi ricevere il documento intero, non frammenti scelti per somiglianza.

**Files:**
- Configurazione di Open WebUI in Admin → Settings → Documents

- [ ] **Step 1: Contesto intero.** Attivare il Full Context Mode (variabile `RAG_FULL_CONTEXT`), oppure "Bypass Embedding and Retrieval" (`BYPASS_EMBEDDING_AND_RETRIEVAL`). Prima di scegliere, verificare nella documentazione della 0.13.4 quale dei due manda al modello il testo completo dei file allegati. Non toccare e non cancellare la knowledge "circolari".
- [ ] **Step 2: Verifica.** Allegare a una chat con "Assistente Fiscale" un PDF di più pagine (per esempio una circolare lunga da `circolari/`) e chiedere un dettaglio presente solo nell'ultima pagina. Atteso: risposta corretta, e nella richiesta registrata da LiteLLM i token di input compatibili con la lunghezza del documento intero.

### Task 6: Modelli "Assistente Fiscale"

**Files:**
- Configurazione di Open WebUI in Workspace → Models
- Fonte del prompt: `claude/archivio-documentale/SKILL.md` (corpo senza frontmatter)

**Interfaces:**
- Consumes: modelli del Task 4; strumento MCP del Task 4.
- Produces: `Assistente Fiscale` (Opus 5.5), `Assistente Fiscale S` (Sonnet 5.5), `Assistente Fiscale H` (Haiku 5.5). Stesso prompt, stesso strumento, function calling **Native**, nessun parametro di campionamento impostato.

- [ ] **Step 1: Creare i tre modelli** con il prompt di sistema uguale al corpo di `SKILL.md` e l'unico strumento "Archivio documentale".
- [ ] **Step 2: Prova di fumo per ciascun modello**, con la domanda "Quali fonti sono disponibili?". Atteso: viene chiamato `list_sources`, la risposta elenca le fonti e non c'è nessun errore 400.

### Task 7: Prove e registro delle misure

**Files:**
- Create: `eval/mvp-owui/registro.md`

**Interfaces:**
- Consumes: i tre modelli del Task 6; `eval/domande.yaml`.

- [ ] **Step 1: Scegliere le domande.** Prendere da `eval/domande.yaml` la prima domanda, in ordine di file, di ciascuna di queste categorie: `riferimento-esatto`, `codice-tributo`, `parafrasi`, `versioni-nel-tempo`, `giurisprudenza`, `locazioni-curate`, `inesistente`, `filtri`. Sono 8 domande.
- [ ] **Step 2: Registro.** Scrivere `registro.md` con una tabella che per ogni coppia (domanda, modello) ha queste colonne:
  - `id`, `modello`;
  - `s_primo_testo` e `s_totale` (cronometro, dall'invio alla fine della risposta);
  - `n_ricerche` (chiamate a `search_docs` visibili in chat);
  - `fatti_ok` (n/tot, dal campo `fatti`);
  - `trappola_evitata` (sì/no);
  - `link_ok` (i link si aprono e portano all'atto citato);
  - note.
- [ ] **Step 3: Eseguire le 24 prove** (8 domande × 3 modelli), ciascuna in una chat nuova, con il container già avviato. Misurare una volta a parte l'avvio a freddo: attendere 20 minuti di inattività, poi cronometrare dalla prima richiesta alla pagina pronta.
- [ ] **Step 4: Costi.** Il giorno dopo, dalla Console Anthropic (chiave `mvp-openwebui`, raggruppata per modello), annotare per ciascun modello i token di input, di output e letti dalla cache, e il costo. Ricavare il costo medio per domanda.

### Task 8: Esito

**Files:**
- Modify: `eval/mvp-owui/registro.md` (sezione "Esito")

- [ ] **Step 1: Sintesi.** Scrivere la sintesi: per ciascun modello tempi mediani, qualità (fatti, trappole, link) e costo per domanda; problemi incontrati durante gli aggiornamenti. Riportare i dati senza raccomandazione: i passi successivi li decide l'utente.

## Da fare dopo l'MVP

- **Monitoraggio** (richiesto dall'utente il 2026-11-18, rimandato): costi e token per richiesta, tempi di risposta, uso di cartelle-progetto e sorgenti, stato dei servizi. Nell'MVP bastano il registro manuale del Task 7 e la Console Anthropic.
