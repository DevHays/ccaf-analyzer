#!/usr/bin/env python3
"""
Voie B — analyse des resultats via l'API Anthropic (cle dans .env).

Prerequis :
    pip install -r requirements.txt
    cp .env.example .env       puis renseigner ANTHROPIC_API_KEY

Usage :
    python extract_results.py resultats.html      # produit resultats.json
    python analyze_api.py resultats.json          # produit analyse.md

Si vous passez par Claude Code (voie A du README), ce script est inutile :
Claude Code lit le JSON et redige l'analyse sans consommer de credits API.
"""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    import anthropic
except ImportError:
    sys.exit("Module manquant. Lancez :  pip install -r requirements.txt")

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass  # .env optionnel si la variable est deja dans l'environnement

MODEL = "claude-opus-5"

PROMPT = """Tu es examinateur et coach pour la certification Claude Certified Architect \
— Foundations (CCAR-F).

Voici, en JSON, le resultat d'un examen blanc : le recapitulatif par domaine, puis chaque \
question ratee avec son enonce, les quatre options, l'explication de chacune, la reponse \
choisie par le candidat (`chosen`) et la bonne reponse (`correct`).

Produis une analyse en francais, structuree ainsi :

## 1. Repartition
Un tableau des erreurs par domaine. Signale les domaines sous la barre de qualification \
(72 %) meme si le score global est au-dessus, et croise avec le champ `weight_derived` \
(le poids du domaine dans le score) pour dire ou reviser rapporte le plus.

## 2. Schemas d'erreur
C'est le coeur du travail. Ne fais PAS une liste question par question : regroupe les \
erreurs en 3 a 5 schemas de raisonnement recurrents. Un schema utile nomme la frontiere \
que le candidat n'arrive pas a trancher, pas le chapitre du programme. Pour chacun :
- les questions concernees,
- ce que le candidat a choisi a chaque fois et pourquoi c'etait tentant,
- la regle de discrimination qui tranche, formulee comme un test applicable a l'examen,
- les mots de l'enonce qui signalent ce schema.
Cherche particulierement les erreurs SYMETRIQUES : deux questions ou le candidat s'est \
trompe dans des directions opposees revelent une echelle mal posee, pas deux lacunes.

## 3. Detail
Les questions une par une, en gardant les enonces en anglais (formulation d'examen) et \
l'analyse en francais : reponse donnee, bonne reponse, et la regle a retenir en une phrase.

## 4. Axes de revision
3 a 5 axes classes par (poids du domaine x nombre d'erreurs), pas par ordre du programme. \
Chacun avec des actions concretes et les lecons a relire (champ `sources`).
Termine par un objectif chiffre : quel gain de points apporterait le fait de porter les \
domaines faibles a 85 %, en utilisant les poids reconstitues.

Sois precis et direct. Pas de flatterie, pas de generalites sur l'apprentissage.

Donnees :
```json
{payload}
```
"""


def build_request(payload: str):
    return {
        "model": MODEL,
        "max_tokens": 64000,
        "thinking": {"type": "adaptive"},
        "messages": [{"role": "user", "content": PROMPT.format(payload=payload)}],
    }


def run(client, payload: str):
    """Appel principal, avec repli server-side ; degrade proprement si le beta est refuse."""
    req = build_request(payload)
    try:
        with client.beta.messages.stream(
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **req
        ) as stream:
            for chunk in stream.text_stream:
                print(chunk, end="", flush=True)
            return stream.get_final_message()
    except anthropic.BadRequestError:
        # beta indisponible sur ce compte : on repasse sur l'appel standard
        with client.messages.stream(**req) as stream:
            for chunk in stream.text_stream:
                print(chunk, end="", flush=True)
            return stream.get_final_message()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file", nargs="?", default="resultats.json")
    ap.add_argument("--out", default="analyse.md")
    args = ap.parse_args()

    src = Path(args.json_file)
    if not src.exists():
        sys.exit(f"Fichier introuvable : {src}\nLancez d'abord : python extract_results.py <page.html>")

    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        sys.exit("ANTHROPIC_API_KEY absent. Copiez .env.example vers .env et renseignez la cle.")

    data = json.loads(src.read_text(encoding="utf-8"))
    wrong = [q for q in data["questions"] if q["verdict"] == "Incorrect"]
    if not wrong:
        sys.exit("Aucune question incorrecte dans le JSON — la page a-t-elle ete sauvegardee depliee ?")

    payload = json.dumps(
        {"summary": data["summary"], "wrong_questions": wrong}, ensure_ascii=False, indent=2
    )
    print(f"{len(wrong)} question(s) a analyser · modele {MODEL}\n", file=sys.stderr)

    client = anthropic.Anthropic()

    try:
        message = run(client, payload)
    except anthropic.AuthenticationError:
        sys.exit("\nCle API refusee. Verifiez ANTHROPIC_API_KEY dans .env.")
    except anthropic.RateLimitError:
        sys.exit("\nLimite de debit atteinte. Reessayez dans quelques instants.")
    except anthropic.APIStatusError as e:
        sys.exit(f"\nErreur API ({e.status_code}) : {e.message}")
    except anthropic.APIConnectionError as e:
        sys.exit(f"\nConnexion impossible : {e}")

    if message.stop_reason == "refusal":
        detail = getattr(message, "stop_details", None)
        sys.exit(f"\nLa requete a ete declinee par le modele ({detail}).")

    text = "".join(b.text for b in message.content if b.type == "text")
    Path(args.out).write_text(text, encoding="utf-8")

    u = message.usage
    print(
        f"\n\n--- Ecrit : {args.out} · {u.input_tokens} tokens en entree, "
        f"{u.output_tokens} en sortie ---",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
