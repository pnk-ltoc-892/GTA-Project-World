"""Models that the survey files as buildings but that must not be planned as one: checked by eye. not_buildings.py add <reason> <id> ... | sheets

config/not_buildings.json: {reason: [model numbers]}. "sheets" draws every model the planner may still pick and that nobody has looked at
yet as data/city-rules/models-<n>.html; "seen" marks those as looked at. The pictures are those of the city survey.
"""
from functools import lru_cache
import json
import sys

from base import CITIES, OUT, ROOT, TOWNS, survey

FILE, SEEN = ROOT/"config/not_buildings.json", OUT/"seen-models.json"


@lru_cache(None)
def refused():
    return {m for v in json.loads(FILE.read_text("utf-8"))["models"].values() for m in v} if FILE.exists() else set()


def main():
    data = json.loads(FILE.read_text("utf-8")) if FILE.exists() else dict(about="Models filed as buildings that are none, or only a part of one. Looked at one by one on 2026-12-28; add more with tools/city-rules/not_buildings.py.", models={})
    seen = set(json.loads(SEEN.read_text("utf-8"))) if SEEN.exists() else set()
    if sys.argv[1] == "add":
        ids = {int(v) for v in sys.argv[3:]}
        for k, v in data["models"].items():  # a model has one reason
            data["models"][k] = [m for m in v if m not in ids]
        data["models"][sys.argv[2]] = sorted({*data["models"].get(sys.argv[2], ()), *ids})
        text = json.dumps(data, ensure_ascii=False)
        FILE.write_text(text.replace('"models": {', '"models": {\n  ').replace('], "', '],\n  "').replace("]}}", "]\n}}\n"), "utf-8", newline="\n")
        print({k: len(v) for k, v in data["models"].items()})
        return
    from plan_blocks import stock
    use, models = {}, survey("models.json")
    for c in CITIES+TOWNS:
        for _, r in stock(c).values():
            use[r["model"]] = (models[str(r["model"])]["use"], r["name"])
    for m in (m for v in survey("plan.json")["offered"].values() for m in v):
        if not models[str(m)]["special"]:
            use.setdefault(int(m), (models[str(m)]["use"], models[str(m)]["name"]))
    todo = sorted((m for m in use if m not in seen and m not in refused()), key=lambda m: (use[m][0], m))
    if sys.argv[1] == "seen":
        SEEN.write_text(json.dumps(sorted(seen | set(todo))), "utf-8")
        return
    for i in range(0, len(todo), 182):
        (OUT/f"models-{i//182}.html").write_text('<body style="margin:0;background:#222;color:#eee;font:9px sans-serif">'+"".join(f'<div style="display:inline-block;margin:1px;width:110px;height:118px;overflow:hidden;vertical-align:top"><img src="../city-survey/models/{k}.png" style="width:110px;height:92px;object-fit:contain;display:block">{k} {use[k][1][:15]}<br>{use[k][0]}</div>' for k in todo[i:i+182]), "utf-8")
    print(len(use), "models the planner may pick,", len(todo), "not looked at,", (len(todo)+181)//182, "pages")


if __name__ == "__main__":
    main()
