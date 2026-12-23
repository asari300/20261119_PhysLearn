"""章に貼った「実際に走らせた出力」を走らせ直して比べる（数値を動かす作業の最後に手で回す。pytest には入れない）。

    uv run python -m physlearn.docs_check [章のファイル ...] [--mujoco] [--strict]

実行: 章のコマンドはシェルに渡さない。`shlex.split` で引数に分けてそのまま実行する。引用符の外に `|`・`;`・`>`・`&`・
     `$(...)`・`$VAR`・バッククォートを含むコマンドは「飛ばした」（シェルなら意味が変わるため）。語の先頭の `#` から行末までは注釈として落とす。
     それでも章に書いたコードそのものは走る。信頼できない章（第三者の PR）に対して回さない。
CI に入れるなら main への push だけ（`permissions: contents: read`・シークレット無し）。`--strict` は `uv run` で始まらない
コマンドを飛ばすが、守りとしては不十分（`uv run` の引数は信用している）。

対象の書き方（章のコードブロックの形）:
  (i)  `$ ` で始まる行から始まるブロック: `$ ` の行がコマンド、次の `$ ` の行かブロックの終わりまでが期待する出力。
       引用符が閉じるまでを 1 つのコマンドとする（複数行の python -c）。
  (ii) ```bash / ```sh のブロックの `uv run` で始まる行がコマンド。直後（間に見出し・空行・「…:」で終わる行だけ）の
       言語指定なしのブロックが期待する出力。言語指定が `text` のブロックは「抜粋」で、行を順に含んでいれば一致とする。
  (iii) ブロックの直前に `<!-- docs_check: output uv run ... -->`: そのブロック（言語指定なし）を、そのコマンドの出力の「抜粋」として見る
       （断片だけを貼った章用。同じコマンドは 1 つの章で 1 回だけ走らせる）。
  (iv) 表や本文の数字に `<!-- docs_check: number 名前 ... -->` を書き、`<!-- docs_check: end -->` で閉じる。
       区間の数字（コードブロックの中は数えない）を現れた順に名前と 1 対 1 で結び、すぐ下のブロック（無ければすぐ上の
       ブロック）の出力に同じ数字があるかを見る。比べ方は (i)〜(iii) の数字と同じ。次の数字は比べない: コマンドの引数に
       ある数字（その場の設定）、名前の最後に `?` を付けた数字（数を数えるだけ。外部の資料から取った値など）、2019〜2099 の
       4 桁（年）。名前の数と数字の数が合わなければ「差」。`end` を書き忘れると extract が ValueError を出す。
飛ばす: ブロックの直前に `<!-- docs_check: skip 理由 -->`。印が無くても `--port`・`fakexiao`・`pytest` は飛ばし、
       それが書くファイルを読む後続のコマンドも飛ばす。`--extra mujoco` は `--mujoco` のときだけ走らせる。
比較: 数字は期待の最後の桁の半分 + 1e-9 以内で一致（小数点も指数も無い整数は厳密に一致）、数字以外は完全一致、
     `...` を含む期待の行は飛ばす、空行は無視。抜粋の期待が空（か `...` の行だけ）なら、何も確かめていないので「差」。
抜粋は行のまとまりで比べる。`...` だけの行は「ここで行が飛ぶ」の印で、`...` で区切ったまとまりは、それぞれ実際の行の
連続した並びに一致する（順番は保つ）。`...` を書かずに飛んだ行があると「差」。
`--mujoco` なしのとき、`ModuleNotFoundError: No module named 'mujoco'`・「mujoco が入っていない」で落ちたコマンドと `--plant mujoco`・`--real mujoco` は「飛ばした（mujoco なし）」。
終了コード: コマンドが 0 以外で終わったのに、期待が例外・usage を見せていなければ「差」。
期待に Error・Traceback・usage:・error: があれば、失敗を見せる例として通す。
--strict（既定は無効）: 次の 2 つを引き締める。
    FileNotFoundError は飛ばしたコマンドが作るはずのファイルの名前が stderr にあるときだけ「飛ばした」、「uv run」以外を飛ばす。
"""

import argparse
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = [*(sorted(ROOT.glob(f"doc/textbook/{n}-*.md"))[0] for n in
             ("04", "05", "06", "07", "08", "11", "12", "13", "14", "15", "16")),
           # 08 章は USD と Newton を毎回数百 MB 取りに行くので既定から外す。モデルを変えたら名指しで回す
           *(f for f in sorted(ROOT.glob("doc/robot/[0-9]*.md")) if not f.name.startswith("08-")),
           ROOT / "doc/textbook/solutions.md", ROOT / "README.md", ROOT / "doc/bringup.md"]
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
SKIP_MARK = re.compile(r"<!--\s*docs_check:\s*skip\b(.*?)-->")
OUT_MARK = re.compile(r"<!--\s*docs_check:\s*output\s+(uv run\b.*?)\s*-->")
# 表・本文の数字を、印で見張る（印の行から end の行まで。区間はすぐ下かすぐ上のブロックの出力と比べる）
NUM_MARK = re.compile(r"<!--\s*docs_check:\s*number\s+(.+?)\s*-->")
END_MARK = re.compile(r"<!--\s*docs_check:\s*end\s*-->")
SHELL_OP = re.compile(r"[;&|<>\$`\n]")


@dataclass
class Numbers:
    line: int  # 印の行（ファイル内、1 始まり）
    ids: list  # 区間の数字に付ける名前（現れた順）
    lines: list  # 区間の中身（印の行の次から end の行まで）

@dataclass
class Unit:
    line: int            # コマンドの先頭行（ファイル内、1 始まり）
    cmds: list
    expected: list       # None なら期待する出力が無い（準備のコマンド。走らせるだけ）
    excerpt: bool = False
    skip: str = None


def _commands(lines):
    """行の並びから、引用符が閉じるまでを 1 つにしたコマンドを (先頭の添字, 文字列, 次の添字) で返す。"""
    i = 0
    while i < len(lines):
        cmd, j = lines[i], i + 1
        while True:
            try:
                shlex.split(cmd)
                break
            except ValueError:
                if j >= len(lines):
                    break
                cmd += "\n" + lines[j]
                j += 1
        yield i, cmd, j
        i = j


def extract(text):
    """Markdown の文字列から、Unit の一覧と数字の印の一覧（(Unit の一覧, 数字の印の一覧)）を作る。"""
    lines = text.split("\n")
    blocks, i = [], 0  # (開きの添字, 言語, 中身, 閉じの添字, 飛ばす理由)
    while i < len(lines):
        m = re.match(r"\s*```(\w*)\s*$", lines[i])
        if not m:
            i += 1
            continue
        j = i + 1
        while j < len(lines) and not lines[j].lstrip().startswith("```"):
            j += 1
        k = i - 1
        while k >= 0 and not lines[k].strip():
            k -= 1
        s = SKIP_MARK.search(lines[k]) if k >= 0 else None
        o = OUT_MARK.search(lines[k]) if k >= 0 else None
        blocks.append((i, m.group(1), lines[i + 1:j], j, s and (s.group(1).strip() or "理由なし"), o and o.group(1)))
        i = j + 1
    units, numbers = [], _numbers(lines)
    for n, (start, lang, body, end, skip, out_cmd) in enumerate(blocks):
        first = next((l for l in body if l.strip()), "")
        if out_cmd and lang == "":  # (iii)
            units.append(Unit(start + 2, [out_cmd], body, True, skip))
        elif lang in ("", "text") and first.startswith("$ "):  # (i)
            cmds = [(a, c[2:] if c.startswith("$ ") else None, j) for a, c, j in _commands(body)]
            starts = [a for a, c, _ in cmds if c is not None]
            for a, c, j in cmds:
                if c is None:
                    continue
                nxt = next((b for b in starts if b > a), len(body))
                units.append(Unit(start + 2 + a, [c], body[j:nxt], skip=skip))
        elif lang in ("bash", "sh"):  # (ii)
            cmds = [(a, c) for a, c, _ in _commands(body) if c.startswith("uv run")]
            if not cmds:
                continue
            exp, excerpt = None, False
            if n + 1 < len(blocks):
                s2, l2, b2, _, _, o2 = blocks[n + 1]
                between = lines[end + 1:s2]
                f2 = next((l for l in b2 if l.strip()), "")
                if l2 in ("", "text") and not o2 and not f2.startswith("$ ") and all(
                        not l.strip() or l.startswith("#") or l.rstrip().endswith((":", "：")) for l in between):
                    exp, excerpt = b2, l2 == "text"
            units.append(Unit(start + 2 + cmds[0][0], [c for _, c in cmds], exp, excerpt, skip))
    return units, numbers


def _numbers(lines):
    """印の行から end の行までの区間を Numbers の一覧にする（コードブロックの中の印は見ない）。end の無い印は ValueError。"""
    out, fenced, start = [], None, None
    for i, l in enumerate(lines):
        if re.match(r"\s*```", l):
            fenced = None if fenced is not None else i
            continue
        if fenced is not None:
            continue
        if start is None:
            m = NUM_MARK.search(l)
            if m:
                start = (i, m.group(1).split())
        elif END_MARK.search(l):
            out.append(Numbers(start[0] + 1, start[1], lines[start[0] + 1:i]))
            start = None
    if start is not None:
        raise ValueError(f"{start[0] + 1} 行目の number の印に end の印がありません")
    return out


def number_values(lines, ids):
    """区間の本文（コードブロックは除く）に出てくる数字を文脈付きで、名前の順に返す。名前の数と数字の数が合わなければ ValueError。"""
    text, fenced = [], False
    for l in lines:
        if re.match(r"\s*```", l):
            fenced = not fenced
            continue
        if not fenced:
            text.append(l)
    body = " ".join(text).replace("−", "-")  # 章では全角のマイナスを使うので、符号を拾えるようにそろえる
    vals = [m.group(0) for m in NUM.finditer(body) if not re.fullmatch(r"[-+]?(?:19|20)\d\d", m.group(0))]
    if len(vals) != len(ids):  # 数え違いを黙って通さない（表に数字を足したら印の名前も直す）
        raise ValueError(f"数字が {len(vals)} 個、印の名前が {len(ids)} 個（{', '.join(vals)}）")
    out = []
    for m, v in zip(NUM.finditer(body), vals):
        before = body[max(0, m.start() - 10):m.start()]
        out.append((v, f"…{before}{v}"))
    return out


def same(exp, act):
    if "..." in exp:
        return True
    if NUM.split(exp) != NUM.split(act):
        return False
    e, a = NUM.findall(exp), NUM.findall(act)
    if len(e) != len(a):
        return False
    for x, y in zip(e, a):
        mant, _, ex = x.lower().partition("e")
        dec = len(mant.split(".")[1]) if "." in mant else 0
        tol = 0 if not ex and "." not in mant else 10 ** (int(ex or 0) - dec) / 2  # 整数（件数・回数）は厳密に
        if abs(float(x) - float(y)) > tol + 1e-9:
            return False
    return True


def num_match(x, y):
    """1 つの数字（文字列）が、出力の数字と同じか。same() と同じ規則（整数は厳密、少数は最後の桁の半分 + 1e-9）。"""
    try:
        a, b = float(x), float(y)
    except ValueError:
        return False
    mant, _, ex = x.lower().replace("−", "-").partition("e")
    dec = len(mant.split(".")[1]) if "." in mant else 0
    tol = 0 if not ex and "." not in mant else 10 ** (int(ex or 0) - dec) / 2
    return abs(a - b) <= tol + 1e-9


def compare_excerpt(exp, act):
    """抜粋を行のまとまりで比べる。`...` の行は「ここで行が飛ぶ」の印。

    `...` で区切ったまとまりは、それぞれ実際の行の連続した並びに一致しなければならない（順番は保つ）。
    まとまりの間には 1 行以上の飛びが要る（`...` の所で実際の行が続いていたら「差」）。
    `...` を書かずに飛んだ行があると「差」。抜粋の期待が空か `...` だけなら、何も確かめていないので「差」。
    """
    if not exp or all(e.strip() == "..." for e in exp):
        return "(抜粋の期待が空か ... だけ)", "(何も確かめていない)"
    groups, cur = [], []
    for e in exp:
        if e.strip() == "...":
            if cur:
                groups.append(cur)
            cur = []
        else:
            cur.append(e)
    if cur:
        groups.append(cur)
    pos = 0
    for n, g in enumerate(groups):
        nxt = groups[n + 1][0] if n + 1 < len(groups) else None
        # 次のまとまりの先頭の行は、このまとまりの終わりを越えた所に要る（境目が 1 行以上ずれる）
        start = next((s for s in range(pos, len(act) - len(g) + 1)
                      if all(same(g[i], act[s + i]) for i in range(len(g))) and
                      (nxt is None or any(same(nxt, a) for a in act[s + len(g):]))), None)
        if start is None:
            return g[0], "(この行の並びが無い)"
        pos = start + len(g)
    return None


def compare(expected, actual, excerpt=False):
    """一致なら None、食い違えば最初の (期待の行, 実際の行)。"""
    exp = [l.rstrip() for l in expected if l.strip()]
    act = [l.rstrip() for l in actual if l.strip()]
    if excerpt:
        return compare_excerpt(exp, act)
    for e, a in zip_longest(exp, act):
        if e is None or a is None or not same(e, a):
            return e or "(なし)", a or "(なし)"
    return None


def auto_skip(cmd, mujoco):
    if "--port" in cmd or "fakexiao" in cmd:
        return "擬似端末かポートが要る"
    if re.search(r"\bpytest\b", cmd):
        return "試験は回さない"
    if "--extra mujoco" in cmd and not mujoco:
        return "mujoco なし"
    if not mujoco and re.search(r"--(plant|real)[ =]mujoco\b", cmd):
        return "mujoco なし"


def outside_quotes(cmd):
    """引用符の外にある文字を (位置, 文字) で返す。シェルの記号と # 注釈を、引用符の中と区別して見るため。"""
    out, q, i = [], None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            if c == "\\" and q == '"':  # 二重引用符の中の \" は引用符を閉じない
                i += 2
                continue
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == "\\":
            i += 2
            continue
        else:
            out.append((i, c))
        i += 1
    return out


def shell_op(cmd):
    """引用符の外にあるシェルの記号を 1 文字返す（無ければ None）。shell=False では意味が変わるので、その行は飛ばす。"""
    m = SHELL_OP.search("".join(c for _, c in outside_quotes(cmd)))
    return m and m.group(0)


def strip_comment(cmd):
    """行末の # 注釈を落とす（シェルと同じく、語の先頭の # から行末まで）。引用符の中の # と、語の途中の # は残す。"""
    for i, c in outside_quotes(cmd):
        if c == "#" and (i == 0 or cmd[i - 1] in " \t"):
            return cmd[:i]
    return cmd


def unsafe(cmd):
    """--strict: 実行してよくない形なら理由、よければ None。シェルの記号は既定で飛ばすので、ここでは uv run 以外を見る。"""
    if not cmd.startswith("uv run"):
        return "uv run 以外"


def run_file(path, mujoco, strict=False):
    """[(行, 先頭行の文字列, 結果, 詳細)] を返す。"""
    rows, missing, cache = [], set(), {}  # cache: 同じコマンドは 1 章で 1 回だけ（(iii) の断片用）。missing: 飛ばしたコマンドが書くはずのファイル
    env = {**os.environ, "PYTHONHASHSEED": "0"}
    text = Path(path).read_text()
    units, numbers = extract(text)
    records = []  # 走らせた（か飛ばした）ブロックの記録。数字の印は、すぐ下のブロックの出力で見る
    with tempfile.TemporaryDirectory() as d:
        for u in units:
            out, why, ran, head, codes, used = [], None, False, u.cmds[0].split("\n")[0], [], []
            for cmd in u.cmds:
                op = shell_op(cmd)  # 引用符の外のシェルの記号。shell=False では意味が変わるので、その行は飛ばす
                try:
                    argv = None if op else shlex.split(strip_comment(cmd))  # 行末の # 注釈は落とす
                except ValueError:
                    argv = None
                bad_cmd = f"シェルの記号（{op}）を含む" if op else ("コマンドが空" if not argv else None)
                toks = argv or cmd.split()
                r = (u.skip or auto_skip(cmd, mujoco) or bad_cmd or (strict and unsafe(cmd))
                     or ("前のコマンドを飛ばした" if missing & set(toks) else None))
                if r:
                    why = why or r
                    missing |= {t for t in toks if re.fullmatch(r"[\w./-]+\.(csv|json)", t) and not (Path(d) / t).exists()}
                    continue
                if argv[:2] == ["uv", "run"]:
                    argv = ["uv", "run", "--quiet", "--project", str(ROOT)] + argv[2:]
                if tuple(argv) in cache:
                    p = cache[tuple(argv)]
                else:
                    p = cache[tuple(argv)] = subprocess.run(argv, cwd=d, env=env, text=True, capture_output=True, timeout=900)
                if not mujoco and ("No module named 'mujoco'" in p.stderr or "mujoco が入っていない" in p.stderr):
                    why = why or "mujoco なし"
                    continue
                # 章の中に入力ファイルを作る手順が無い。--strict では飛ばしたコマンドの出力のファイル名が出ているときだけ
                if p.returncode and "FileNotFoundError" in p.stderr and (not strict or any(m in p.stderr for m in missing)):
                    why = why or "入力ファイルが無い"
                    continue
                codes.append(p.returncode)
                out += (p.stdout + p.stderr).split("\n")
                used = list(dict.fromkeys(used + argv))  # 走らせたコマンド（cache で 2 回目以降も引く）
                head = head if ran else cmd.split("\n")[0]
                ran = True
            records.append((u.line, "run", out, used) if ran else (u.line, "skip", why or "飛ばした", []))
            if u.expected is None:
                continue
            if not ran:
                rows.append((u.line, head, "飛ばした", why))
                continue
            diff = compare(u.expected, out, u.excerpt)
            bad = [c for c in codes if c]
            if diff is None and bad and not re.search(r"Error|Traceback|usage:|error:", "\n".join(u.expected)):
                diff = ("(終了コード 0)", f"(終了コード {bad[0]})")
            rows.append((u.line, head, "一致" if diff is None else "差", diff))
    for nm in numbers:  # 表・本文の数字は、すぐ下のブロック（無ければすぐ上）の出力で見る
        end_line = nm.line + len(nm.lines)
        after = [r for r in records if r[0] > end_line][:1]
        before = [r for r in records if r[0] < nm.line][-1:]
        rows.append(numbers_row(nm, after + before))
    rows.sort(key=lambda r: r[0])  # 数字の印はブロックの後で足すので、行の順に戻す
    return rows


def numbers_row(nm, records):
    """印の区間の数字を、となりのブロック（下、無ければ上）の出力と比べる。

    コマンドの引数にある数字は、その場の設定なので比べない。名前の最後に ? を付けた数字は、数を数えるだけで比べない。
    """
    try:
        vals = number_values(nm.lines, nm.ids)
    except ValueError as e:
        return (nm.line, f"数字の印 {len(nm.ids)} 個", "差", ("印の数と数字の数が合わない", str(e)))
    head, best, reason = f"数字 {len(vals)} 個", None, None
    for rec in records:
        if rec[1] == "skip":
            reason = reason or rec[2]
            continue
        miss = missing_numbers(vals, nm.ids, rec[2], rec[3])
        if not miss:
            return (nm.line, head, "一致", None)
        if best is None or len(miss) < len(best):  # 食い違うときは、合う数字が多い側の食い違いを言う
            best = miss
    if best is not None:
        return (nm.line, head, "差", ("、".join(best), "出力の数字に無い"))
    return (nm.line, head, "飛ばした", reason or "比べる出力のブロックが無い")


def missing_numbers(vals, ids, out, known):
    """出力に無い数字の名前を返す。"""
    act = [m.group(0) for o in out for m in NUM.finditer(o.replace("−", "-"))]
    args = [m.group(0) for k in known for m in NUM.finditer(k.replace("−", "-"))]  # コマンドの中の数字（設定）
    miss = []
    for name, (v, ctx) in zip(ids, vals):
        if name.endswith("?") or any(num_match(v, k) for k in args):
            continue
        if not any(a == v or num_match(v, a) for a in act):
            miss.append(f"{name}（{ctx}）")
    return miss


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*", help="章のファイル（無ければ対象の章すべて）")
    ap.add_argument("--mujoco", action="store_true", help="`--extra mujoco` のブロックも走らせる")
    ap.add_argument("--strict", action="store_true", help="誤判定になりうる経路を塞ぐ（既定は無効。説明は冒頭）")
    a = ap.parse_args(argv)
    files = [Path(f) for f in a.files] or TARGETS
    n_diff, summary = 0, []
    for f in files:
        t0 = time.time()
        rows = run_file(f, a.mujoco, a.strict)
        for line, head, res, detail in rows:
            label = f"{res}（{detail}）" if res == "飛ばした" else res
            print(f"{f.name}:{line}\t{label}\t{head[:70]}")
            if res == "差":
                print(f"    期待: {detail[0]}\n    実際: {detail[1]}")
        c = [sum(r[2] == k for r in rows) for k in ("一致", "差", "飛ばした")]
        n_diff += c[1]
        summary.append(f"{f.name}\t一致 {c[0]}\t差 {c[1]}\t飛ばした {c[2]}\t{time.time() - t0:.1f} s")
    print("\n" + "\n".join(summary))
    return 1 if n_diff else 0


if __name__ == "__main__":
    sys.exit(main())
