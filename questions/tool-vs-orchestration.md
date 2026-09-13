# Tool contract vs orchestration

**Règle testée :** quand un symptôme peut se corriger dans le tool ou par un
composant autour, demander quelle couche produit le symptôme. Ce qui entre ou
sort d'un appel → le tool. Combien de fois, dans quel ordre, où ça s'accumule →
l'orchestration.

**Réflexe erroné :** ajouter un subagent dès qu'il y a du volume. Un subagent
isole un contexte, il ne réduit pas un payload — le tool lui renverra la même
chose.

---

## Q1

A search tool returns full document bodies for every match. On broad queries it
returns 40 documents and floods the context window, degrading later reasoning.
What is the best redesign?

- [x] A — Return ranked summaries with document IDs, plus a separate tool to fetch one full document by ID
- [ ] B — Move the search tool to a subagent so the flood happens in an isolated context
- [ ] C — Silently truncate the combined result to the first 10,000 tokens
- [ ] D — Instruct the model in the system prompt to use narrower search queries

**Pourquoi A :** la taille de ce qui revient est décidée dans la signature du
tool. Deux étapes — recherche large et bon marché, puis récupération ciblée —
laissent le contexte se dépenser sur ce qui sert réellement.

**Piège :** B déplace l'inondation sans la supprimer. Le subagent reçoit les 40
documents entiers, crame sa propre fenêtre, et remonte une synthèse lossy qu'on
ne contrôle pas.

## Q2

A tool returns a customer record with 60 fields. The agent uses four of them.
Contexts fill after 20 lookups. What is the best fix?

- [x] A — Add a fields parameter so the tool returns only the columns the agent uses
- [ ] B — Delegate the lookups to a subagent
- [ ] C — Compact the conversation after each lookup
- [ ] D — Cap the number of lookups per session

**Pourquoi A :** 56 champs inutilisés par appel, c'est du bruit retirable à la
source. Un appel trop gros, pas trop d'appels.

**Piège :** l'énoncé mentionne un contexte qui se remplit, ce qui déclenche
l'association avec le subagent avant d'avoir regardé la taille d'un appel.

## Q3

An engineer writes a tool description: "Gets data from the system." The tool
actually retrieves a customer's open support tickets from Zendesk, filtered by
priority. Claude keeps calling it at the wrong moments. What is the primary fix?

- [x] A — Rewrite the description to state what it returns, when to use it, and when not to
- [ ] B — Rename the tool to something shorter so it is easier to select
- [ ] C — Add few-shot examples of correct tool use to the system prompt
- [ ] D — Reduce the number of available tools so there is less ambiguity

**Pourquoi A :** la description est le seul signal de sélection dont dispose le
modèle. Une description vague produit des erreurs qu'aucun prompt ne répare
vraiment.

**Piège :** B retire du bruit là où il manquait du signal. Un nom court
n'ajoute aucune information ; le nom sert à désambiguïser entre tools proches,
pas à décrire.

## Q4 — contre-exemple

A migration agent calls a well-designed `check_file` tool once per file across
300 files. Each response is two lines. Every call is appropriate. The history
becomes unmanageable. What is the best fix?

- [ ] A — Add a limit parameter to the tool
- [x] B — Run the sweep in a subagent that returns only the files needing changes
- [ ] C — Have the tool return a shorter result
- [ ] D — Rewrite the tool description to discourage repeated calls

**Pourquoi B :** chaque appel est minimal et correct. Le volume vient de la
répétition sur une longue série, ce qui est la couche orchestration.

**Piège :** une fois la règle « corrige le tool » installée, on l'applique ici
aussi. Limiter quoi, sur un tool qui renvoie deux lignes ? Quand chaque appel
est déjà correct, le problème n'est pas dans le tool.

## Q5 — contre-exemple

A code review agent uses a `get_diff` tool that returns one file's diff at a
time. The tool is well designed, but a 40-file pull request means 40 large diffs
accumulating in one context, and quality drops on the later files. What is the
best fix?

- [ ] A — Add a limit parameter so fewer lines of the diff are returned
- [ ] B — Have the tool return only the file names that changed
- [x] C — Delegate the review to a subagent per file, each returning only its findings
- [ ] D — Rewrite the tool description to discourage large diffs

**Pourquoi C :** chaque diff est légitimement gros et légitimement nécessaire.
Il n'y a rien à retirer sans perdre ce que l'agent doit lire.

**Piège :** même symptôme apparent que Q2 — du volume qui sature — mais décision
inverse. Le second test tranche : ce qui déborde est-il du bruit ou du signal ?
Bruit → le tool. Signal → l'orchestration.
