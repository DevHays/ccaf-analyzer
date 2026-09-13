# Banque de questions

Des questions **originales**, écrites pour tester un schéma de décision précis.

## Pourquoi pas les questions de l'examen

Les énoncés des examens blancs appartiennent à leurs auteurs, et les republier
abîmerait l'outil pour tout le monde — vous compris, au prochain tirage. Les
pages de résultats sont dans le `.gitignore` pour cette raison.

Ce qui se partage ici, c'est autre chose et c'est plus utile : une question dont
le distracteur reproduit exactement le réflexe qu'on cherche à corriger. Un QCM
générique ne teste pas un réflexe, celui-là si.

## Un fichier par schéma

Le nom du fichier reprend le schéma, pas le domaine :
`tool-vs-orchestration.md`, `deterministic-vs-model.md`, `hook-placement.md`.

Un schéma se nomme par la frontière qu'on n'arrive pas à trancher, pas par un
chapitre du programme. « Tool Design » n'est pas un schéma ; « corriger le
contrat plutôt qu'ajouter un composant autour » en est un.

## Format

````markdown
# <Nom du schéma>

**Règle testée :** une phrase, formulée comme un test applicable à une question
jamais vue.

**Réflexe erroné :** ce que les gens choisissent à la place, et pourquoi c'est
tentant.

---

## Q1

An agent does X. Symptom Y appears. What is the best fix?

- [ ] A — <distracteur reprenant le réflexe erroné>
- [x] B — <bonne réponse>
- [ ] C — <distracteur plausible sur un autre axe>
- [ ] D — <distracteur contenant un absolu ou une confusion de couche>

**Pourquoi B :** deux phrases maximum. Dire ce qui décide, pas paraphraser la
bonne réponse.

**Piège :** ce qui rend A tentant.

## Q2 — contre-exemple

<Un scénario où la règle NE s'applique PAS et où le move évident est faux.>

- [ ] A — <la règle appliquée à tort>
- [x] B — <la bonne réponse, qui contredit le réflexe entraîné>
...
````

## Les contre-exemples ne sont pas optionnels

Chaque fichier en contient au moins un. Une règle drillée sans contre-exemple
produit un réflexe qui se déclenche partout, y compris là où il est faux — et
ce sur-apprentissage coûte autant de points que la lacune d'origine.

Un fichier sans contre-exemple ne sera pas mergé.

## Règles d'écriture

- **Énoncés en anglais**, comme à l'examen. Vous réviserez la formulation exacte
  que vous retrouverez le jour J. Les commentaires peuvent être en français.
- **Quatre options**, une seule correcte, trois plausibles. Un distracteur
  visiblement absurde ne teste rien.
- **Une contrainte dans l'énoncé élimine trois options.** C'est la structure de
  l'examen : la contrainte décisive est dans le texte, pas dans les options.
- **Pas d'absolus dans la bonne réponse.** « toujours », « jamais », « n'a aucun
  impact » sont des marqueurs de distracteur ; les mettre dans la bonne réponse
  entraîne un mauvais réflexe de lecture.
- **Scénarios inventés.** Si vous transposez une question d'examen, changez le
  domaine métier, les chiffres et la formulation. Si le résultat reste
  reconnaissable, ne le soumettez pas.

## Contribuer

Vous avez raté un item sur un schéma déjà présent ? Ajoutez une question à son
fichier. Sur un schéma absent ? Créez le fichier, avec au moins trois questions
dont un contre-exemple.

Une PR par schéma. Dans la description, dites quelle erreur réelle vous a
conduit à l'écrire — c'est ce qui permet de juger si le distracteur vise juste.
