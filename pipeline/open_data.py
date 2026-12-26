"""配布用データ（docs/data/）とデータ案内ページ、サイトマップを作る。run_all.py が画面の組み立ての後に呼ぶ。

使い方: python pipeline/open_data.py <mock/build_data.py が書いた JSON>
- 公開する列は tables() に挙げた分だけ。
- 記事の見出し、目標年を抜き出した一文、資料の段落は、著作権が発表元にあるため書き出さない（LICENSE の3）。
"""
import csv
import json
import runpy
import sys
from pathlib import Path

from open_data_core import esc, export, jsonld, page_body, sitemap

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://tofu77.github.io/semi-tech-dashboard-draft/"
REPOSITORY = "https://github.com/TOFU77/semi-tech-dashboard-draft"
TARGET_BASIS = {"見出し": "stated_in_headline", "本文": "stated_in_text", "推定": "estimated"}
# 画面（mock/template.html）の LINK_TYPES・RES_TYPES と同じ分け方
LINK_TYPES = {"共同研究", "実証", "製品発表", "国プロ", "投資・拠点", "標準化"}
RES_TYPES = {"研究発表", "論文", "招待講演", "Best Paper"}


def read(path):
    with open(ROOT / "data" / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def tables(d):
    label = {r["url"]: r["label_source"] for r in read("signals/signals.csv")}
    group = {t: g for g in d["groups"] for t in g["ids"]}
    themes = [t for t in d["themes"] if t["id"] != "UNC"]
    signals = [{"url": s["url"], "org": s["org"], "date": s["date"] or None, "column": s["col"], "article_type": s["type"], "domains": s["domains"],
                "theme_ids": [t for t in s["themes"] if t != "UNC"], "subtheme": None if s["sub"] == "未分類" else s["sub"],
                "label_source": {"手作業": "manual", "規則": "rule"}[label[s["url"]]],
                "target_year": s["target"], "target_basis": TARGET_BASIS[s["targetSrc"]] if s["target"] else None} for s in d["signals"]]
    theme_of = {}
    for c in d["cases"]:
        theme_of.setdefault(c["id"], {})[c["theme"]] = None
    cases = [{"case_id": c["case_id"], "decade": c["decade"], "event": c["event"], "theme_label": c["theme"], "theme_ids": list(theme_of.get(c["case_id"], {})),
              "columns": c["column"].split("/"), "driving_application": c["driving_application"], "domains": c["domain"].split("/"),
              "requirement": None if c["requirement"] == "―" else c["requirement"], "status": c["status"], "source_label": c["source"],
              "article_url": f'{SITE}novelize/{c["case_id"]}/', "app_url": f'{SITE}#case={c["case_id"]}'} for c in read("initial/cases.csv")]
    gaps = []
    for t in themes:
        for dom in d["domains"]:
            s = [x for x in signals if t["id"] in x["theme_ids"] and dom in x["domains"]]
            c = [x["case_id"] for x in cases if t["id"] in x["theme_ids"] and dom in x["domains"]]
            dates = sorted(x["date"] for x in s if x["date"])
            gaps.append({"theme_id": t["id"], "theme_name": t["name"], "domain": dom, "state": "observed" if s or c else "not_observed", "signal_count": len(s),
                         "research_count": sum(x["article_type"] in RES_TYPES for x in s), "connection_count": sum(x["article_type"] in LINK_TYPES for x in s),
                         "first_date": dates[0] if dates else None, "last_date": dates[-1] if dates else None, "case_ids": c})
    return [
        {"name": "technologies", "title": "技術分類", "about": "一件が一つの大テーマ。T番号はバリューチェーン・ブロックビューワーのデータと共通。",
         "fields": [("theme_id", "大テーマの番号（T01〜T29）"), ("name", "名前"), ("group_id", "束ねるグループの番号"), ("group_name", "グループの名前"),
                    ("columns", "主な列（材料・製造・デバイス・モジュール・システム・サービス）"), ("first_seen", "元にした資料での初出の年代"), ("barrier_tags", "普及を妨げる要因の仮の分類")],
         "rows": [{"theme_id": t["id"], "name": t["name"], "group_id": group[t["id"]]["id"], "group_name": group[t["id"]]["name"], "columns": t["cols"],
                   "first_seen": t["firstLabel"] or None, "barrier_tags": t["barriers"]} for t in themes]},
        {"name": "cases", "title": "資料から起こした転換点", "about": "一件が一つの技術の転換点。",
         "fields": [("case_id", "事例の番号（C01〜）"), ("decade", "年代"), ("event", "見出し"), ("theme_label", "資料での技術の呼び名"), ("theme_ids", "対応する大テーマの番号"), ("columns", "列"),
                    ("driving_application", "牽引した応用"), ("domains", "応用領域"), ("requirement", "求められたもの"), ("status", "接続の状況（作者の判断）"),
                    ("source_label", "元にした資料の略称と章"), ("article_url", "読み物のURL"), ("app_url", "画面で開くURL")], "rows": cases},
        {"name": "signals", "title": "公開記事の分類", "about": "一件が一つの公開記事。見出しと本文は含まないため、url から発表元で確かめる。",
         "fields": [("url", "記事のURL。この表で一件を見分ける鍵"), ("org", "発表した機関（organizations の player）"), ("date", "発表日。学会は開催日など。読めないものは値なし"),
                    ("column", "列"), ("article_type", "記事の種類"), ("domains", "応用先の領域。見出しから読めないものは空"), ("theme_ids", "大テーマの番号。空は未分類"),
                    ("subtheme", "小テーマ"), ("label_source", "manual＝列と種類を手作業で付けた、rule＝語の規則で自動的に付けた"),
                    ("target_year", "見出しなどから拾った、発表の年より後の年。実装や量産の目標とみなす"),
                    ("target_basis", "stated_in_headline＝見出しに書かれた年、stated_in_text＝本文に書かれた年、estimated＝作者の規則による推定")], "rows": signals},
        {"name": "gaps", "title": "技術と応用の組み合わせの観測状況", "about": "一件が、大テーマと応用領域の一つの組み合わせ。すべての組を載せる。",
         "fields": [("theme_id", "大テーマの番号"), ("theme_name", "大テーマの名前"), ("domain", "応用領域"),
                    ("state", "observed＝記事か転換点がある、not_observed＝収集した範囲に見つからない。用途が存在しないという意味ではない"),
                    ("signal_count", "記事の件数"), ("research_count", "うち研究発表・論文・招待講演など"), ("connection_count", "うち共同研究・実証・製品発表・国プロ・投資・標準化"),
                    ("first_date", "最も古い記事の日付"), ("last_date", "最も新しい記事の日付"), ("case_ids", "対応する転換点の番号")], "rows": gaps},
        {"name": "organizations", "title": "収集の対象とした機関", "about": "一件が一つの機関。ここにない機関の動きは、記事に現れない。",
         "fields": [("player", "機関の略称"), ("official_name", "正式名"), ("country", "国・地域（二文字の符号）"), ("side", "技術側か応用側か"), ("signal_count", "収録した記事の件数")],
         "rows": [{"player": p["id"], "official_name": p["name"], "country": p["country"], "side": p["side"], "signal_count": sum(s["org"] == p["id"] for s in signals)} for p in d["players"]]},
    ]


def info(T):
    t = {x["name"]: x["rows"] for x in T}
    dates = sorted(s["date"] for s in t["signals"] if s["date"])
    missing = sum(g["state"] == "not_observed" for g in t["gaps"])
    return {
        "base": SITE, "name": "semi-tech-dashboard-draft", "title": "半導体技術と応用の動向データ", "repository": REPOSITORY,
        "description": f'半導体を中心とする技術{len(t["technologies"])}分類について、過去の転換点{len(t["cases"])}件と、{len(t["organizations"])}機関の公開記事{len(t["signals"]):,}件の分類、応用領域ごとの観測状況をまとめたデータです。',
        "data_date": dates[-1], "data_date_note": f"収録した記事の最も新しい発表日。最も古いものは {dates[0]}",
        "license_scope": "作者による分類、転換点の整理、集計", "license_excluded": "収集した記事の見出し・日付・URLと記事そのもの、企業名・製品名などの第三者の権利、プログラム",
        "excluded": ["記事の見出しと本文（著作権は発表元にあります）", "目標年を抜き出した記事の一文", "転換点の根拠にした資料の段落", "ふるい分けで除いた記事と、画面の対象外とした記事",
                     "AIによる月ごとの要約と見立て", "読み物の全文（article_url で読めます）"],
        "notes": [("未接続の読み方", f'{len(t["gaps"])}通りの組み合わせのうち{missing}通りが not_observed です。集めた機関と期間の中で見つからなかったことだけを示し、用途がないという意味ではありません。'),
                  ("目標年", "stated_ で始まるものは記事に書かれた年、estimated は推定です。年は自動で拾っており、何の目標かは記事で確かめてください。達成したかどうかの実績は記録していません。"),
                  ("分類", f'label_source が rule の{sum(s["label_source"] == "rule" for s in t["signals"]):,}件は、見出しの語から自動で分類しています。誤りを含みます。'),
                  ("期間の偏り", "記事は主に2024年以降で、機関ごとに遡れた期間が違います。件数をそのまま活発さの比較に使わないでください。")],
        "cross": "C番号の転換点と、技術創出事例（I番号）、産業の転換点（E番号）との対応表（crosswalk）は、技術創出事例分析で配布しています。T番号のテーマはバリューチェーン・ブロックビューワーのデータと共通です。",
        "example": f'''
# CCD から CMOS への転換（C16）を取り出す（Python、標準ライブラリだけ）
import json, urllib.request
url = "{SITE}data/cases.json"
rows = json.load(urllib.request.urlopen(url))["records"]
print(next(r for r in rows if r["case_id"] == "C16"))

# 保存する
curl -O {SITE}data/signals.csv''',
    }


def main():
    d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    T = tables(d)
    I, out = info(T), ROOT / "docs/data"
    export(out, I, T)
    reader = runpy.run_path(str(ROOT / "novelize/build.py"))
    index = "".join(f'<li id="{c["case_id"]}"><a href="../novelize/{c["case_id"]}/">{c["decade"].replace("s", "年代")}　{esc(c["event"])}（{esc(c["theme_label"])}）</a>　<a href="../#case={c["case_id"]}">{c["case_id"]}を画面で見る</a></li>' for c in T[1]["rows"])
    extra = f'<h2>転換点の索引</h2><ul>{index}</ul>'
    body = f'{reader["header"]("../novelize/contents.html")}\n<main class="data">{page_body(out, I, T, extra)}</main>'
    (out / "index.html").write_text(reader["document"]("研究・分析用データ", "../novelize/style.css", body, reader["head"](SITE + "data/", I["description"]) + jsonld(I, T)), encoding="utf-8", newline="\n")
    sitemap(ROOT / "docs/sitemap.xml", [SITE, SITE + "novelize/contents.html", *(c["article_url"] for c in T[1]["rows"]), SITE + "data/"])
    print("docs/data/：" + "、".join(f'{t["title"]} {len(t["rows"])}' for t in T))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
