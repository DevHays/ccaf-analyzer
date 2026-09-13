# Analyser un mock exam CCAR-F avec Claude

Transforme une page de résultats d'examen blanc en post-mortem exploitable : les questions
ratées, leurs domaines, les **schémas de raisonnement** qui les relient, et un plan de
révision classé par ce qu'il rapporte.

Conçu pour les examens blancs de [claudecertificationguide.com](https://claudecertificationguide.com)
(CCAR-F et apparentés), mais la méthode vaut pour toute page de résultats détaillée.

Deux voies, au choix :

| | Voie A — Claude Code | Voie B — clé API |
|---|---|---|
| Ce qu'il faut | Claude Code installé | une clé API dans `.env` |
| Crédits consommés | ceux de l'abonnement Claude Code | crédits API, **facturés séparément** |
| Mise en place | rien à installer | `pip install -r requirements.txt` |
| Souplesse | conversationnelle : on affine, on relance | un aller-retour, prompt figé |

> **Les crédits ne sont pas les mêmes.** Un abonnement Claude Pro / Max couvre Claude Code,
> pas l'API. Une clé API se facture au token depuis la console. Si vous avez Claude Code,
> prenez la voie A — la voie B existe pour ceux qui ne l'ont pas, ou pour automatiser.

---

## Étape 0 — Sauvegarder la page correctement

**C'est l'étape où tout se joue.** La page de résultats est une application : elle ne rend
dans le DOM que l'onglet ouvert. Si vous enregistrez sans avoir déplié le détail, le fichier
ne contiendra aucune question et l'analyse sera vide.

1. Terminez l'examen et arrivez sur la page de résultats.
2. Cliquez **Show Detail** pour déplier « Question-by-Question Review ».
3. Sélectionnez l'onglet **Incorrect** (ou **All** si vous voulez aussi les réussites).
4. Faites défiler jusqu'en bas pour que tout soit rendu.
5. `Ctrl+S` → **Page web, complète** → enregistrez dans ce dossier.

Le script vous prévient si le compte n'y est pas :

```
ATTENTION : 11 erreurs annoncées par la page mais 0 extraites.
La page n'a probablement pas été sauvegardée avec l'onglet des questions déplié.
```

> À noter : avec l'onglet **Incorrect** seul, les bonnes réponses ne sont pas dans le fichier.
> On ne peut donc pas distinguer une question sue d'une trouvée par élimination. L'onglet
> **All** permet cette lecture, au prix d'un fichier plus lourd.

---

## Voie A — Claude Code (recommandée)

Placez la page sauvegardée dans un dossier, ouvrez Claude Code dedans, et demandez :

```
Extrais depuis le HTML de ce dossier les questions que j'ai ratées, avec leur domaine,
puis analyse-les et propose-moi des axes d'apprentissage.
```

Claude Code lit le fichier directement. Pour une analyse cadrée, collez plutôt le prompt de
la section [Le cadre d'analyse](#le-cadre-danalyse) ci-dessous.

**Le script d'extraction reste utile en voie A** quand la page est volumineuse (un examen de
60 questions avec l'onglet *All* peut peser plusieurs centaines de kilo-octets) : il réduit
la page à un JSON structuré, ce qui économise du contexte.

```bash
python extract_results.py ccaf3.html
# → resultats.json  (structuré, pour Claude)
# → resultats.md    (lisible, pour vous)
```

Puis, dans Claude Code : `Analyse resultats.json selon le cadre du README.`

### Prolonger la session

Une fois l'analyse faite, la conversation garde tout le contexte. Ce qui se demande ensuite,
dans l'ordre où ça sert :

- **une fiche de révision publiée** — « fais-en un artifact » ;
- **une phase de cours** sur les frontières mal tranchées, avant de re-tester ;
- **un test personnalisé** : des questions inédites dont les distracteurs reprennent
  exactement les options que vous aviez choisies. C'est le meilleur usage de l'analyse :
  un QCM générique ne teste pas vos réflexes, celui-là si ;
- **un second examen blanc analysé de la même façon**, pour comparer les schémas plutôt que
  les scores. Un score qui monte pendant qu'un schéma persiste, c'est de la chance.

---

## Voie B — clé API

```bash
pip install -r requirements.txt
cp .env.example .env        # puis renseignez ANTHROPIC_API_KEY

python extract_results.py resultats.html     # → resultats.json
python analyze_api.py resultats.json         # → analyse.md
```

Le script envoie le JSON à `claude-opus-5` avec le cadre d'analyse ci-dessous et écrit le
rapport en Markdown. Il affiche la réponse au fil de l'eau et reporte la consommation de
tokens à la fin.

Pour changer de modèle, éditez la constante `MODEL` en tête de `analyze_api.py`.

---

## Le cadre d'analyse

C'est la partie qui compte. Une analyse qui liste les questions ratées une par une n'apprend
rien : elle redonne ce que la page affichait déjà. Une analyse utile trouve **ce que les
erreurs ont en commun**.

Le prompt complet est dans `analyze_api.py` (constante `PROMPT`) — copiez-le pour la voie A.
Il demande quatre choses :

### 1. Répartition, pondérée

Les erreurs par domaine, avec deux lectures que la page ne fait pas :

- **La barre par domaine.** Un score global au-dessus de la barre peut masquer des domaines
  en dessous. Ce sont eux qui feront échouer un tirage de scénarios différent.
- **Le poids des domaines.** La page n'affiche généralement qu'un poids. Les autres se
  reconstituent depuis les points attribués :

  ```
  points = (correct / total) × poids × 1000     ⟹     poids = points / (%correct × 1000)
  ```

  `extract_results.py` fait ce calcul et vérifie que la somme retombe sur 100 % — si ce
  n'est pas le cas, la page a changé de format et il faut revoir le parsing.

  Une erreur ne vaut pas le même nombre de points partout. Réviser un domaine à 88 % qui
  pèse 25 % rapporte moins que le même effort sur un domaine à 60 % qui pèse 16 %.

### 2. Les schémas d'erreur

Regrouper les erreurs en 3 à 5 **schémas de raisonnement**, pas en chapitres du programme.
Un schéma utile nomme la frontière que le candidat n'arrive pas à trancher.

Ce qu'il faut chercher en priorité :

- **Les erreurs symétriques.** Deux questions ratées dans des directions *opposées* — trop
  loin ici, pas assez là — révèlent une échelle mal posée, pas deux lacunes indépendantes.
  C'est le signal le plus rentable, et le plus facile à corriger : on apprend l'échelle une
  fois et les deux erreurs tombent ensemble.
- **Les distracteurs répétés.** La même option fausse choisie deux ou trois fois est un
  réflexe, pas un accident.
- **Les paires miroir.** Deux questions au symptôme de surface identique et à la bonne
  réponse différente : c'est là que se cache le critère de discrimination à apprendre.
- **La règle sous forme de test.** « Améliorer les descriptions quand il y a peu d'outils »
  n'est pas actionnable. « ≤ 5 outils → description ; > 5 → réduire le nombre » l'est.
- **Les mots déclencheurs.** Les termes de l'énoncé qui signalent le schéma
  (« deterministic », « guaranteed », « every worker returned complete results for the
  files it was given »). L'examen les place volontairement.

### 3. Le détail

Question par question. **Gardez les énoncés dans la langue de l'examen** et faites l'analyse
dans la vôtre : vous réviserez la formulation exacte que vous retrouverez le jour J.

### 4. Les axes de révision

Classés par `poids du domaine × nombre d'erreurs`, jamais par ordre du programme. Chaque axe
porte des actions concrètes et les leçons à relire — le champ `sources` de chaque question
contient les renvois exacts.

Terminez par un objectif chiffré : ce que rapporterait de porter les domaines faibles à 85 %,
calculé avec les poids reconstitués. Une cible en points est plus motivante qu'un « réviser
le domaine 2 ».

---

## Fichiers

| Fichier | Rôle |
|---|---|
| `patterns.md` | Les règles de décision qui tranchent les confusions les plus coûteuses. À lire avant toute analyse ; à coller dans le prompt en voie B. |
| `questions/` | Banque de questions **originales**, un fichier par schéma d'erreur. Contributions bienvenues (voir `questions/README.md`). |
| `extract_results.py` | HTML sauvegardé → `resultats.json` + `resultats.md`. Aucune dépendance. |
| `analyze_api.py` | Voie B : `resultats.json` → `analyse.md` via l'API. Contient le prompt. |
| `.env.example` | Gabarit pour la clé API (voie B seulement). |
| `requirements.txt` | `anthropic`, `python-dotenv`. Voie B seulement. |

### Format du JSON produit

```jsonc
{
  "summary": {
    "scaled_score": 810,
    "pass_mark": 720,
    "raw": { "correct": 49, "total": 60, "pct": 82 },
    "domains": [
      { "code": "D1", "name": "...", "correct": 11, "total": 14,
        "pct": 79, "points": 212, "weight_derived": 0.2698 }
    ]
  },
  "questions": [
    {
      "id": "Q07", "domain": "D2",
      "task_statement": "2.x <slug-de-la-lecon>",
      "question_id": "q-2-x-000",
      "scenario": "<nom du scenario>",
      "verdict": "Incorrect",
      "stem": "An agent has N tools and ...",
      "options": [
        { "letter": "A", "text": "...", "explanation": "...",
          "chosen": true, "correct": false }
      ],
      "sources": ["Lesson 2.x: <titre de la lecon>"]
    }
  ]
}
```

---

## Ce qui reste local

Les pages de résultats et tout ce qui en dérive contiennent les énoncés verbatim des examens
blancs. Ils appartiennent à leurs auteurs, et les republier abîmerait l'outil pour tout le
monde. Le `.gitignore` les exclut : `*.html`, `resultats.*`, `analyse.md`, `*.zip`, et les
fichiers de session datés.

Ce qui se partage, c'est `patterns.md` — les règles de décision — et `questions/`, une banque
de questions écrites de zéro pour tester un schéma précis. Vous avez raté un item ? Écrivez
la question originale qui aurait dû vous le faire voir, et ouvrez une PR. Le format est dans
`questions/README.md`.

---

## Notes de mise en œuvre

**Le parsing ne s'appuie sur aucune classe CSS.** Le site est un build Next.js dont les
classes changent à chaque déploiement. Le script travaille sur le texte visible et se cale
sur des repères de contenu stables : `Q<n>`, `D<n>`, `Incorrect`, les lettres d'option
isolées, `(your answer)`, `(correct answer)`, `Where this comes from`.

**Vérifiez la somme des poids.** C'est le contrôle de cohérence le plus rapide : si elle ne
fait pas 100 %, le format de la page a bougé et le reste de l'extraction est suspect.

**Encodage.** Le script essaie UTF-8, puis cp1252, puis latin-1. Un `?` ou un `�` à
l'affichage vient le plus souvent de la console Windows, pas du fichier — le JSON écrit sur
disque est en UTF-8.

**Ne validez pas une analyse sur sa forme.** Le test qui compte : est-ce que chaque schéma
donne une règle que vous pourriez appliquer à une question que vous n'avez jamais vue ? Si
la réponse est non, c'est un résumé, pas une analyse — redemandez.
