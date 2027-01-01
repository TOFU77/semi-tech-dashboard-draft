import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pipeline"))
from open_data_core import notice
t=open(sys.argv[1],encoding="utf-8").read(); d=open(sys.argv[2],encoding="utf-8").read()
t=t.replace("__NOTICE__", notice({"repository": "https://github.com/TOFU77/semi-tech-dashboard-draft"}, 2))
# 画面下部の紹介文（このサイトについて）の件数は、データから入れる
j=json.loads(d)
for k, v in {"THEMES": sum(x["id"]!="UNC" for x in j["themes"]), "CASES": len({c["id"] for c in j["cases"]}), "ORGS": len(j["players"]), "SIGNALS": len(j["signals"])}.items():
    t=t.replace(f"__N_{k}__", f"{v:,}")
open(sys.argv[3],"w",encoding="utf-8").write(t.replace("__DATA__", d.replace("</","<\\/")))
