#!/bin/zsh
# Design-rule check; prints a summary.
D="$(cd "$(dirname "$0")" && pwd)"; T="${TMPDIR:-/tmp}/doodlebed-drc.json"
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --severity-all --format json -o "$T" "$D/doodlebed-home.kicad_pcb" >/dev/null 2>&1
python3 - "$T" <<'PY'
import json,sys,collections
d=json.load(open(sys.argv[1]))
print("violations:",len(d["violations"]),dict(collections.Counter(v["type"] for v in d["violations"])),"| unconnected:",len(d["unconnected_items"]))
for v in d["violations"][:8]:
    print("  ",v["type"],"|",v["description"][:100],"|",[i["description"][:50] for i in v["items"]])
PY
