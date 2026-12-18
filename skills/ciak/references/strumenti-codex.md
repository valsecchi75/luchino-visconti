# Codex: che cosa cambia per `ciak`

Fatti letti il **17.12.2026**.
Vengono da una ricerca sugli strumenti fatta quel giorno, che cita le pagine indicate qui sotto.
Versione di Codex risultante quel giorno: CLI 0.178.0 del 15.12.2026 (changelog del produttore).
Uno strumento cambia in fretta: quando un fatto non torna, vale quello che vedi, e lo dici alla persona.

La colonna della fonte dice anche il livello: **produttore** è la documentazione ufficiale, **repository** è il codice di `openai/codex`, che non è documentazione.

| Che cosa | In Codex | Fonte, letta il 17.12.2026 |
|---|---|---|
| Come si richiama la skill | Nella CLI e nell'estensione IDE: `$nome-skill`, oppure `/skills`. Per questa skill: `$ciak`. Parte anche da sola quando il nome corrisponde al compito. | learn.chatgpt.com/docs/build-skills, produttore |
| Che cosa vede Codex all'avvio | Da Codex CLI 0.176.0 l'elenco predefinito delle skill contiene solo nomi e percorsi, senza descrizioni. | learn.chatgpt.com/docs/build-skills, produttore |
| Le domande a scelta | Esiste lo strumento `request_user_input` (da una a tre domande, ognuna con due o tre opzioni), ma è disponibile solo in certe modalità. | codice di `openai/codex`, repository |
| Guardare un'immagine dal disco | Lo strumento `view_image`, con il parametro `path`. | codice di `openai/codex`, repository |
| La rete | Spenta per impostazione predefinita. Si accende con `network_access = true` sotto `[sandbox_workspace_write]`. | learn.chatgpt.com/docs/agent-approvals-security, produttore |
| Scrivere sul disco | In una cartella sotto controllo di versione: sandbox `workspace-write`, con approvazione `on-request`. In una cartella non versionata: `read-only`. Per scrivere fuori dalla cartella di lavoro Codex chiede. | learn.chatgpt.com/docs/agent-approvals-security, produttore |
| La cartella della skill | Nessuna variabile di percorso documentata, e nessuna regola su come si risolvono i percorsi relativi. | learn.chatgpt.com/docs/build-skills, produttore |
| Dove Codex cerca le skill dell'utente | `$HOME/.agents/skills`, cioè `~/.agents/skills`. La pagina non cita `~/.codex/skills`. | learn.chatgpt.com/docs/build-skills, produttore |

## Che cosa ne segue per `ciak`

- **Le domande.** Falle in testo, una per messaggio, con le risposte possibili scritte nel messaggio. Non contare su `request_user_input`: c'è solo in certe modalità. Vale la parte 6 della skill.
- **`<CIAK_DIR>`.** Lo risolvi tu: è la cartella da cui hai letto `SKILL.md`. Se la riga con le parentesi graffe nella parte 1 di `SKILL.md` non è riempita, non usarla.
- **La rete.** In questa versione il motore non va in rete: non serve accenderla.
- **Le conferme.** `new-project`, `budget set`, `new-production` e `approve` scrivono nella cartella del progetto. In una cartella non versionata, o fuori dalla cartella di lavoro, Codex può chiedere conferma alla persona: è lo strumento che la chiede, non il motore.
- **Le immagini.** In questa versione `ciak` non ne guarda. Serviranno alle fasi che arrivano con le versioni successive.

## Da verificare

Queste cose non sono ancora state provate su questo plugin. Finché non lo sono, non darle per certe.

- In quale cartella Codex mette davvero le skill. La documentazione dice `~/.agents/skills`; un altro progetto letto lo stesso giorno installa in `~/.codex/skills` (fonte: il suo README, repository).
- Se l'elenco iniziale mostra la descrizione della skill o solo il nome.
- Se l'agente trova `visconti.py` partendo da `<CIAK_DIR>` senza aiuto.
- Che conferme chiede Codex prima di lanciare `visconti.py`.
