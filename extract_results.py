#!/usr/bin/env python3
"""
Extrait les questions ratees d'une page de resultats de mock exam sauvegardee.

Cible : les pages de resultats de claudecertificationguide.com enregistrees
depuis le navigateur ("Enregistrer sous > Page web complete").

Le script ne depend d'aucune classe CSS (elles changent a chaque build du site).
Il travaille sur le texte visible et se cale sur des reperes de contenu stables :
   Q<n>  /  D<n>  /  Incorrect  /  A B C D  /  (your answer)  /  (correct answer)

Usage :
    python extract_results.py resultats.html
    python extract_results.py resultats.html --json out.json --md out.md
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

OPTION_LETTERS = ("A", "B", "C", "D", "E", "F")
END_MARKERS = ("Where this comes from", "Support", "Found this useful?")


def visible_text(raw_html: str) -> str:
    """Reduit le HTML au texte visible, une unite de contenu par ligne."""
    body = re.sub(r"(?is)<script.*?</script>", "", raw_html)
    body = re.sub(r"(?is)<style.*?</style>", "", body)
    body = re.sub(r"(?s)<[^>]+>", "\n", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{2,}", "\n", body)
    return body


def parse_summary(lines):
    """Score global + repartition par domaine, avec les poids reconstitues.

    La page n'affiche qu'un seul poids (celui de D1). Les autres se deduisent
    des points attribues : pts = (correct / total) * poids * 1000.
    """
    summary = {"scaled_score": None, "pass_mark": None, "raw": None, "domains": []}

    joined = "\n".join(lines)
    m = re.search(r"(\d+)\s*of\s*(\d+)\s*correct\s*\((\d+)%\).*?Pass mark:\s*(\d+)", joined, re.S)
    if m:
        summary["raw"] = {"correct": int(m.group(1)), "total": int(m.group(2)), "pct": int(m.group(3))}
        summary["pass_mark"] = int(m.group(4))
        # le score global est la ligne " / 1000" juste avant
        s = re.search(r"\n(\d{3,4})\n\s*/\s*1000", joined)
        if s:
            summary["scaled_score"] = int(s.group(1))

    # blocs domaine : D<n> / <nom> / <c>/<t> / (<p>%) / +<pts>pts
    for m in re.finditer(
        r"\n(D\d)\n([^\n]+)\n(\d+)/(\d+)\n\((\d+)%\)\n\+(\d+)pts", joined
    ):
        code, name, c, t, pct, pts = m.groups()
        c, t, pts = int(c), int(t), int(pts)
        weight = round(pts / (c / t * 1000), 4) if c else None
        summary["domains"].append(
            {
                "code": code,
                "name": name.strip(),
                "correct": c,
                "total": t,
                "pct": int(pct),
                "points": pts,
                "weight_derived": weight,
            }
        )
    return summary


def parse_questions(lines):
    """Decoupe les blocs de question et en extrait la structure."""
    starts = [i for i, l in enumerate(lines) if re.fullmatch(r"Q\d+", l.strip())]
    questions = []

    for idx, start in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else len(lines)
        block = [l.strip() for l in lines[start:end]]
        block = [l for l in block if l and l != "·"]  # retire les puces separatrices

        q = {
            "id": block[0],
            "domain": None,
            "task_statement": None,
            "question_id": None,
            "scenario": None,
            "verdict": None,
            "stem": "",
            "options": [],
            "sources": [],
        }

        # --- en-tete : jusqu'a Incorrect / Correct ---
        i = 1
        header = []
        while i < len(block) and block[i] not in ("Incorrect", "Correct", "Skipped"):
            header.append(block[i])
            i += 1
        if i >= len(block):
            continue  # bloc tronque, on ignore
        q["verdict"] = block[i]
        i += 1

        for h in header:
            if re.fullmatch(r"D\d", h):
                q["domain"] = h
            elif re.fullmatch(r"q(-\d+){2,}-\d+", h):
                q["question_id"] = h
            elif re.match(r"^\d+\.\d+\s", h):
                q["task_statement"] = h
            else:
                q["scenario"] = h

        # --- enonce : jusqu'a la premiere option ---
        stem = []
        while i < len(block) and block[i] not in OPTION_LETTERS:
            stem.append(block[i])
            i += 1
        q["stem"] = " ".join(stem).strip()

        # --- options ---
        current = None
        while i < len(block):
            line = block[i]
            if line in END_MARKERS:
                if line != "Where this comes from":
                    break  # pied de page : plus rien a lire dans ce bloc
                i += 1
                # les sources s'arretent au premier repere de fin suivant
                # (le dernier bloc de la page est suivi du pied de site)
                while i < len(block) and block[i] not in END_MARKERS:
                    if block[i] != "↗":
                        q["sources"].append(block[i])
                    i += 1
                break
            if line in OPTION_LETTERS:
                current = {"letter": line, "text": "", "explanation": "", "chosen": False, "correct": False}
                q["options"].append(current)
                i += 1
                if i < len(block):
                    current["text"] = block[i]
                    i += 1
                continue
            if current is None:
                i += 1
                continue
            if line == "(your answer)":
                current["chosen"] = True
            elif line == "(correct answer)":
                current["correct"] = True
            else:
                current["explanation"] = (current["explanation"] + " " + line).strip()
            i += 1

        questions.append(q)

    return questions


def to_markdown(summary, questions):
    out = ["# Questions ratees — extraction brute", ""]

    if summary.get("raw"):
        r = summary["raw"]
        out.append(
            f"Score : **{summary.get('scaled_score')}/1000** "
            f"(barre {summary.get('pass_mark')}) — {r['correct']}/{r['total']} correctes ({r['pct']} %)"
        )
        out.append("")

    if summary["domains"]:
        out += ["| Domaine | Score | % | Points | Poids reconstitue |", "|---|---|---|---|---|"]
        for d in summary["domains"]:
            w = f"{d['weight_derived']*100:.0f} %" if d["weight_derived"] else "—"
            out.append(
                f"| {d['code']} {d['name']} | {d['correct']}/{d['total']} | {d['pct']} % | +{d['points']} | {w} |"
            )
        total_w = sum(d["weight_derived"] or 0 for d in summary["domains"])
        out += ["", f"_Somme des poids reconstitues : {total_w*100:.0f} % (doit valoir 100 %)._", ""]

    wrong = [q for q in questions if q["verdict"] == "Incorrect"]
    out += ["", f"## {len(wrong)} question(s) incorrecte(s)", ""]

    for q in wrong:
        head = f"### {q['id']} — {q['domain'] or '?'}"
        if q["task_statement"]:
            head += f" — {q['task_statement']}"
        out.append(head)
        meta = [x for x in (q["question_id"], q["scenario"]) if x]
        if meta:
            out.append("*" + " · ".join(meta) + "*")
        out += ["", q["stem"], ""]
        for o in q["options"]:
            tags = []
            if o["chosen"]:
                tags.append("TA REPONSE")
            if o["correct"]:
                tags.append("BONNE REPONSE")
            tag = f" **[{' / '.join(tags)}]**" if tags else ""
            out.append(f"- **{o['letter']}.**{tag} {o['text']}")
            if o["explanation"]:
                out.append(f"  - _{o['explanation']}_")
        if q["sources"]:
            out += ["", "Sources : " + " · ".join(q["sources"])]
        out.append("")

    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html_file", help="page de resultats sauvegardee (.html)")
    ap.add_argument("--json", dest="json_out", default="resultats.json")
    ap.add_argument("--md", dest="md_out", default="resultats.md")
    args = ap.parse_args()

    path = Path(args.html_file)
    if not path.exists():
        sys.exit(f"Fichier introuvable : {path}")

    raw = path.read_bytes()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            source = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        sys.exit("Impossible de decoder le fichier.")

    lines = visible_text(source).split("\n")
    summary = parse_summary(lines)
    questions = parse_questions(lines)
    wrong = [q for q in questions if q["verdict"] == "Incorrect"]

    payload = {"summary": summary, "questions": questions}
    Path(args.json_out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(args.md_out).write_text(to_markdown(summary, questions), encoding="utf-8")

    print(f"{len(questions)} bloc(s) de question trouve(s), dont {len(wrong)} incorrect(s).")
    for d in summary["domains"]:
        print(f"  {d['code']}  {d['correct']:>2}/{d['total']:<2} {d['pct']:>3} %  +{d['points']} pts")
    if summary["domains"]:
        total = sum(d["weight_derived"] or 0 for d in summary["domains"])
        print(f"  somme des poids reconstitues : {total*100:.1f} %")

    expected = summary.get("raw", {}).get("total", 0) - summary.get("raw", {}).get("correct", 0)
    if expected and len(wrong) != expected:
        print(
            f"\n  ATTENTION : {expected} erreurs annoncees par la page mais {len(wrong)} extraites."
            "\n  La page n'a probablement pas ete sauvegardee avec l'onglet des questions deplie."
            "\n  Rouvrez la page, cliquez 'Show Detail' puis l'onglet 'Incorrect', et re-enregistrez."
        )

    print(f"\nEcrit : {args.json_out}  et  {args.md_out}")


if __name__ == "__main__":
    main()
