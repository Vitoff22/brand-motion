"""Join measured diagnostics with a documented, human or editorial review."""
import json
import argparse
from pathlib import Path

RUBRIC = {
    "hook":"Compréhension de la promesse, son coupé, dès la première seconde",
    "identity":"Fidélité des couleurs, du signe, du ton et de la preuve produit",
    "continuity":"Continuité du geste, des matières et de la caméra aux raccords",
    "originality":"Différence concrète avec les films précédents",
    "readability":"Contraste et lecture en taille mobile après compression",
    "sync":"Accents perçus, respiration et alignement geste/son",
    "mix":"Intelligibilité et équilibre en mono et stéréo"
}

def report(file,notes=None):
    data=json.loads(file.read_text(encoding="utf-8"))
    rubric={key:dict(score=None,evidence="",criterion=label) for key,label in RUBRIC.items()}
    if not data["audio"]:
        rubric.pop("sync")
        rubric.pop("mix")
    if notes:
        supplied=json.loads(notes.read_text(encoding="utf-8"))
        for k,r in rubric.items():
            item=supplied[k]
            if type(item["score"]) is not int or not 0<=item["score"]<=100 or not item["evidence"].strip():
                raise ValueError(f"{k} demande une note entière sur 100 et une observation datée")
            r.update(score=item["score"],evidence=item["evidence"])
    else:
        template=file.with_name("notes.json")
        if not template.exists():
            template.write_text(json.dumps(rubric,ensure_ascii=False,indent=2),encoding="utf-8")
    verdict="Évaluation artistique à compléter"
    if notes:
        verdict=f"Appréciation éditoriale de {sum(x['score'] for x in rubric.values())/len(rubric):.1f}/100"
    lines=["# Revue du film","",verdict,"",f"{data['frames']} images · {data['format'][2]} i/s",
           "", "## Mesures et contrôles",""]
    for msg in data["errors"]+data["warnings"]:
        lines.append("- "+str(msg))
    if not data["errors"]+data["warnings"]:
        lines.append("Aucune alerte automatique.")
    if data["audio"]:
        lines.append(f"\nMix de {data['audio']['input_i']} LUFS, crête de {data['audio']['input_tp']} dBTP.")
    if data["mobile_mae"] is not None:
        lines.append(f"\nÉcart moyen du proxy en niveaux de gris de {data['mobile_mae']:.2f} sur 255.")
    lines+=["","| Geste | Image | Repère | Arrondi en ms | Lecture en s |","|---|---:|---|---:|---:|"]
    for m in data["markers"]:
        lines.append("| {id} | {frame} | {source} | {grid_ms} | {read_s} |".format(**m))
    lines+=["","## Regard artistique",""]
    for r in rubric.values():
        lines.append(f"- {r['criterion']} — "+(f"{r['score']}/100 · {r['evidence']}" if notes else "à revoir"))
    out=file.with_name("review.md")
    out.write_text("\n".join(lines)+"\n",encoding="utf-8")
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("--notes",type=Path)
    args=parser.parse_args()
    print(report(args.file,args.notes))
