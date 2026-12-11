"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500] [--files 0000,0001]   work/tl/bNNN.tsv (+ work/tl/terms_bNNN.txt)
    python -X utf8 tools/batches.py check [bNNN ...]      a batch's .out.tsv; with no batch, all shipped English (check.py)
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fit "English text"     the lines and pages insert.py makes of it
    python -X utf8 tools/batches.py stats                  translated / total per file

Batch TSV: id, speaker, form, limit, JP (`[n]` shown as ` / `, the doubled dash glyph [0D80] as `―`).
Output: work/tl/bNNN.out.tsv, `id<TAB>English`, every id once. English is plain ASCII (plus … — ’ “ ” ‘), one
paragraph: insert.py word-wraps it at 44 letters x 3 lines a page. `[n]` forces a line break, `[p]` a page break.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402

TL = ROOT / "work" / "tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
PAGES_MAX = 1            # D11: every message fits one page (the backlog repeats page 1 for continuation pages)
EXTRA = set("…—’“”‘")    # enfont.PRINTABLE beyond ASCII
FREE = re.compile(r"\[(n|p)\]")
HONORIFICS = {"先輩": ("senpai",), "先生": ("sensei", "teacher")}
# a name + さん/くん/君/ちゃん in the JP needs that honorific in the English (D1), except the ids ruled below
NAMES = ("杉崎", "鍵", "くりむ", "桜野", "知弦", "紅葉", "深夏", "真冬", "椎名", "真儀瑠", "リリシア", "藤堂", "エリス",
         "中目黒", "善樹", "巡", "守", "林檎")
NAME_SUFFIX = {"さん": "-san", "くん": "-kun", "君": "-kun", "ちゃん": "-chan"}
HONORIFIC_OK = {
    "0001:m01488": "announcer's Ms. Akaba", "0001:m01492": "announcer's Ms. Sakurano",
    "0005:m01191": "a radio sender's name read out",
}
SPEAKERS = {"杉崎鍵": "Ken", "桜野くりむ": "Kurimu", "紅葉知弦": "Chizuru", "椎名深夏": "Minatsu",
            "椎名真冬": "Mafuyu", "真儀瑠紗鳥": "Magiru-sensei", "藤堂リリシア": "Lilicia", "中目黒善樹": "Zenki",
            "みんな": "Everyone", "くりむ達": "Kurimu & co.", "杉崎達": "Ken & co.", "？？？": "???",
            "(none)": "(narration)", "アナウンサー": "Announcer", "魔物": "Monster", "校内放送": "PA"}


def kind(c):
    if "぀" <= c <= "ゟ":
        return "h"
    if "゠" <= c <= "ヿ":
        return "k"
    if "一" <= c <= "鿿" or c == "々":
        return "x"
    return "o"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run: ミン isn't in タイミング."""
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid)] from glossary.md's | JP | EN | max | notes | Avoid | tables."""
    rows = []
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            avoid = [x.strip() for x in cells[4].split("/") if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows


def plain_jp(jp):
    return jp.replace("[n]", "").replace("[0D80]", "―")


def show_jp(jp):
    s = jp[:-3] if jp.endswith("[n]") else jp
    return s.replace("[n]", " / ").replace("[0D80]", "―").replace("\n", "\\n")


def decode(e, en):
    """The UTF-8 dialog strings keep real line breaks: written `\\n` in the batch output."""
    return en.replace("\\n", "\n") if e["kind"] == "utf8" else en


def docs():
    for path in [SCRIPT / "system.json"] + sorted((SCRIPT / "sc").glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        yield path, doc


def index():
    return {e["id"]: e for _, doc in docs() for e in doc["entries"]}


def form_of(e):
    return {"msg": "dlg", "choice": "choice"}.get(e["kind"], "menu")


def limit_of(e):
    if e["kind"] == "msg":
        return "132ch"
    if e["kind"] == "choice":
        return f"{insert.CHOICE_WIDTH}ch"
    if e.get("max"):
        return f"{e['max']}b"
    return {"eboot": "44ch"}.get(e["kind"], "")


def problems(e, en, terms):
    out = []
    if not en.strip():
        return [] if not plain_jp(e["jp"]).strip(" 　") else ["empty English"]   # an all-blank JP slot stays as is
    ok = EXTRA | ({"\n", "®"} if e["kind"] == "utf8" else set())
    if bad := sorted({c for c in en if not (" " <= c <= "~" or c in ok)}):
        out.append(f"unencodable characters {bad}")
    if re.search(r"\\u[0-9a-fA-F]{4}", en):
        out.append("escape sequence")
    if en != en.strip():
        out.append("leading/trailing blank")
    if sorted(re.findall(r"%\w", en)) != sorted(re.findall(r"%\w", e["jp"])):
        out.append("printf codes differ from the JP")
    if e["kind"] == "msg":
        n = len(insert.pages(insert.wrap(en)))
        if n > PAGES_MAX:
            out.append(f"{n} pages (max {PAGES_MAX})")
        if st := insert.stubs(en):
            out.append(f"stub last line {st} (under {insert.STUB} letters: rephrase)")
    elif e["kind"] == "choice":
        if len(en) > insert.CHOICE_WIDTH or "[" in en:
            out.append(f"choice over {insert.CHOICE_WIDTH} letters or has a code")
    elif e["kind"] == "utf8" and e.get("max") and len(en.encode()) > e["max"]:
        out.append(f"{len(en.encode())} bytes > {e['max']}")
    jp = plain_jp(e["jp"])
    low = " ".join(FREE.sub(" ", en).split()).lower()
    # longest JP term first; a matched term is blanked so 生徒会 inside 生徒会の一存 needs no "council" of its own
    for jps, ens, avoid in sorted(terms, key=lambda t: -max(len(j) for j in t[0])):
        hit = [j for j in jps if has_term(jp, j)]
        if hit and not any(x.lower() in low for x in ens):
            out.append(f"glossary: {jps[0]} -> {' / '.join(ens)}")
        for j in hit:
            jp = jp.replace(j, "□")
        out += [f"glossary Avoid: {a}" for a in avoid if re.search(rf"\b{re.escape(a)}\b", en)]
    for j, forms in HONORIFICS.items():
        if j in jp and not any(f in low for f in forms):
            out.append(f"honorific {j} needs {forms[0]}")
    if e["id"] not in HONORIFIC_OK:
        for name in NAMES:
            for j, form in NAME_SUFFIX.items():
                if name + j in jp and form not in low:
                    out.append(f"honorific {name}{j} needs {form}")
    return out


def read_out(batch):
    path = TL / f"{batch}.out.tsv"
    rows = {}
    dups = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        i, _, en = ln.partition("\t")
        if i in rows:
            dups.append(i)
        rows[i] = en
    return rows, dups


def batch_ids(batch):
    return [ln.split("\t")[0] for ln in (TL / f"{batch}.tsv").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]


def check_batch(batch, idx, terms):
    ids = batch_ids(batch)
    rows, dups = read_out(batch)
    bad = [f"{batch}: duplicate id {d}" for d in dups]
    bad += [f"{batch}: missing {i}" for i in ids if i not in rows]
    bad += [f"{batch}: extra {i}" for i in rows if i not in ids]
    rows = {i: decode(idx[i], en) if i in idx else en for i, en in rows.items()}
    for i, en in rows.items():
        if i in idx:
            bad += [f"{i}: {p}" for p in problems(idx[i], en, terms)]
    return bad, rows


def multipage(rows, idx):
    return [i for i, en in rows.items() if i in idx and idx[i]["kind"] == "msg" and len(insert.pages(insert.wrap(en))) > 1]


def split(size, files):
    TL.mkdir(parents=True, exist_ok=True)
    done = {i for b in sorted(TL.glob("b[0-9][0-9][0-9].tsv")) for i in batch_ids(b.stem)}
    n = len(list(TL.glob("b[0-9][0-9][0-9].tsv")))
    terms = glossary()
    cur, chars, made = [], 0, []

    def flush():
        nonlocal cur, chars, n
        if not cur:
            return
        n += 1
        name = f"b{n:03d}"
        path = TL / f"{name}.tsv"
        if path.exists():
            sys.exit(f"{path} exists: refusing to overwrite")
        path.write_text("".join("\t".join(r) + "\n" for r in cur), encoding="utf-8", newline="\n")
        jp = " ".join(r[4] for r in cur)
        hits = [f"{'/'.join(j)} = {'/'.join(en)}" for j, en, _ in terms if any(has_term(jp.replace(" / ", ""), x) for x in j)]
        (TL / f"terms_{name}.txt").write_text("\n".join(hits) + "\n", encoding="utf-8")
        made.append(f"{name} {cur[0][0]}..{cur[-1][0]} {len(cur)} entries {chars} JP chars")
        cur, chars = [], 0

    for path, doc in docs():
        if files and path.stem not in files:
            continue
        for e in doc["entries"]:
            if not e.get("jp") or e.get("en") or e["id"] in done:
                continue
            sp = SPEAKERS.get(e.get("speaker", ""), e.get("speaker", "")) if e["kind"] == "msg" else ""
            row = [e["id"], sp, form_of(e), limit_of(e), show_jp(e["jp"])]
            if cur and (chars + len(row[4]) > size or len(cur) >= MAX_ENTRIES):
                flush()
            cur.append(row)
            chars += len(row[4])
        flush()
    print("\n".join(made) or "nothing to split")


def merge(batches, overwrite):
    idx, terms = index(), glossary()
    rc, new = 0, {}
    for b in batches:
        bad, rows = check_batch(b, idx, terms)
        if bad:
            print("\n".join(bad))
            print(f"{b}: NOT merged ({len(bad)} problems)")
            rc = 1
            continue
        new.update(rows)
        print(f"{b}: {len(rows)} lines ok")
    for path, doc in docs():
        changed = False
        for e in doc["entries"]:
            if e["id"] in new and (overwrite or not e.get("en") or e["en"] == new[e["id"]]):
                if e.get("en") != new[e["id"]]:
                    e["en"], e["status"], changed = new[e["id"]], "done", True
        if changed:
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                            newline="\n")
    return rc


def check_all():
    terms, bad = glossary(), []
    for _, doc in docs():
        for e in doc["entries"]:
            if e.get("en"):
                bad += [f"{e['id']}: {p}" for p in problems(e, e["en"], terms)]
    print("\n".join(bad) if bad else "batches check: all shipped English OK")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["split", "check", "merge", "fit", "stats"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--size", type=int, default=3500)
    ap.add_argument("--files", default="")
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "split":
        split(a.size, set(a.files.split(",")) - {""})
    elif a.cmd == "check":
        if not a.args:
            return check_all()
        idx, terms, rc = index(), glossary(), 0
        for b in a.args:
            bad, rows = check_batch(b, idx, terms)
            mp = multipage(rows, idx)
            print("\n".join(bad) if bad else f"{b}: OK ({len(rows)} lines, {len(mp)} over one page)"
                  + "".join(f"\n  2+ pages: {i}" for i in ([] if bad else mp)))
            rc |= bool(bad)
        return rc
    elif a.cmd == "merge":
        return merge(a.args, a.overwrite)
    elif a.cmd == "fit":
        for i, page in enumerate(insert.pages(insert.wrap(" ".join(a.args)))):
            print(f"-- page {i + 1}")
            print("\n".join(f"{len(x):3d} {x}" for x in page))
    elif a.cmd == "stats":
        tot = [0, 0]
        for path, doc in docs():
            ents = [e for e in doc["entries"] if e.get("jp")]
            d = sum(1 for e in ents if e.get("en"))
            tot[0] += d
            tot[1] += len(ents)
            print(f"{path.stem}: {d}/{len(ents)}")
        print(f"total: {tot[0]}/{tot[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
