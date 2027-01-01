#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""summarize_runs.py (C1 检查器)：从 probe_runner 的 runs/*.json 机械生成三态表并核对报告，禁凭记忆手填。

用法：
  python -B summarize_runs.py --runs-dir <runs目录> --since-mtime <epoch秒> [--until-mtime <epoch秒>] --out-md <输出.md>
  python -B summarize_runs.py --runs-dir <runs目录> --since-mtime <epoch秒> --verify-report <报告.md>

退出码：0=已生成/核对一致；1=报告与真值不符或零 runs 却报告 PASS 或存在解析失败 JSON；2=目录/参数错误（未验证不当通过）。
"""
import argparse, collections, glob, json, os, re, sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def load_runs(runs_dir, since=0.0, until=None):
    if not os.path.isdir(runs_dir):
        raise SystemExit(2)
    files = sorted(glob.glob(os.path.join(runs_dir, "*.json")))
    latest = {}
    parse_errors = []
    for fp in files:
        mt = os.path.getmtime(fp)
        if mt < since or (until is not None and mt > until):
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                j = json.load(f)
            if not isinstance(j, dict):
                raise ValueError("not object")
        except Exception as e:
            parse_errors.append("%s: %s" % (os.path.basename(fp), e))
            continue
        tool = str(j.get("tool", "?"))
        vec = str(j.get("vector", "?"))
        key = (tool, vec)
        rec = {"tool": tool, "vector": vec, "verdict": str(j.get("verdict", "UNKNOWN")),
               "reason": str(j.get("reason", "")), "rc": j.get("rc"), "dur_s": j.get("dur_s"),
               "file": os.path.basename(fp), "mtime": mt}
        if key not in latest or mt >= latest[key]["mtime"]:
            latest[key] = rec
    items = sorted(latest.values(), key=lambda r: (r["tool"], r["vector"]))
    return items, parse_errors


def build_md(items, parse_errors, since, until):
    def bucket(v):
        u = v.upper()
        if u.startswith("PASS"): return "PASS"
        if u.startswith("FAIL"): return "FAIL"
        if u.startswith("INCONCLUSIVE"): return "INCONCLUSIVE"
        return "OTHER"
    by_tool = collections.defaultdict(lambda: {"total": 0, "PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "OTHER": 0})
    tot = {"total": 0, "PASS": 0, "FAIL": 0, "INCONCLUSIVE": 0, "OTHER": 0}
    for it in items:
        b = bucket(it["verdict"])
        by_tool[it["tool"]]["total"] += 1; by_tool[it["tool"]][b] += 1
        tot["total"] += 1; tot[b] += 1
    out = ["<!-- 本表由 fault-find-ops/scripts/summarize_runs.py 从 runs/*.json 机械生成，禁手工誊改 -->",
           "<!-- since_mtime=%s until_mtime=%s unique_runs=%d -->" % (since, until if until is not None else "now", len(items)),
           "", "### 三态汇总（脚本生成）", "",
           "| 工具 | 向量数 | PASS | FAIL | INCONCLUSIVE | OTHER |", "|---|---|---|---|---|---|"]
    for t in sorted(by_tool):
        r = by_tool[t]
        out.append("| %s | %d | %d | %d | %d | %d |" % (t, r["total"], r["PASS"], r["FAIL"], r["INCONCLUSIVE"], r["OTHER"]))
    out.append("| **合计** | **%d** | **%d** | **%d** | **%d** | **%d** |" % (tot["total"], tot["PASS"], tot["FAIL"], tot["INCONCLUSIVE"], tot["OTHER"]))
    out += ["", "### 逐向量真值明细（脚本生成）", "", "| 工具/向量 | verdict | reason | rc | 来源 JSON |", "|---|---|---|---|---|"]
    for it in items:
        out.append("| %s/%s | %s | %s | %s | %s |" % (it["tool"], it["vector"], it["verdict"], it["reason"], it["rc"], it["file"]))
    if parse_errors:
        out += ["", "解析失败 JSON："] + ["- " + e for e in parse_errors]
    return "\n".join(out) + "\n"


def verify_report(report_text, items, parse_errors):
    problems = []
    verdict_map = {it["tool"] + "/" + it["vector"]: it["verdict"].upper() for it in items}
    row_re = re.compile(r"^\|\s*([A-Za-z0-9_-]+/[A-Za-z0-9_-]+)\s*\|(.*)$")
    for line in report_text.splitlines():
        m = row_re.match(line.strip())
        if m and m.group(1) in verdict_map:
            real_u = verdict_map[m.group(1)]
            expected_prefix = "PASS" if real_u.startswith("PASS") else ("FAIL" if real_u.startswith("FAIL") else "INCONCLUSIVE")
            tokens = re.findall(r"\b(PASS|FAIL|INCONCLUSIVE)\b", m.group(2))
            if tokens and tokens[0] != expected_prefix:
                problems.append("向量 %s 报告写 %s，runs JSON 真值为 %s" % (m.group(1), tokens[0], real_u))
    tot_m = re.search(r"\|\s*\*\*合计\*\*\s*\|\s*\*\*(\d+)\*\*\s*\|\s*\*\*(\d+)\*\*\s*\|\s*\*\*(\d+)\*\*\s*\|\s*\*\*(\d+)\*\*", report_text)
    if tot_m:
        real_tot = len(items)
        real_p = sum(1 for it in items if it["verdict"].upper().startswith("PASS"))
        real_f = sum(1 for it in items if it["verdict"].upper().startswith("FAIL"))
        real_i = sum(1 for it in items if it["verdict"].upper().startswith("INCONCLUSIVE"))
        got = tuple(int(tot_m.group(k)) for k in (1, 2, 3, 4))
        if got != (real_tot, real_p, real_f, real_i):
            problems.append("合计行数字 %s 与脚本重算 (%d,%d,%d,%d) 不一致" % (got, real_tot, real_p, real_f, real_i))
    if parse_errors:
        problems.append("存在 %d 份解析失败 runs JSON，不能宣布全量核对通过" % len(parse_errors))
    if not items and re.search(r"\bPASS\b", report_text):
        problems.append("时间窗内 0 份 runs 记录，报告却包含 PASS 结论")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", required=True)
    ap.add_argument("--since-mtime", type=float, default=0.0)
    ap.add_argument("--until-mtime", type=float, default=None)
    ap.add_argument("--out-md")
    ap.add_argument("--verify-report")
    a = ap.parse_args()
    if not os.path.isdir(a.runs_dir):
        print("[summarize_runs] ERROR runs dir not found: %s" % a.runs_dir, file=sys.stderr)
        return 2
    try:
        items, parse_errors = load_runs(a.runs_dir, a.since_mtime, a.until_mtime)
        md = build_md(items, parse_errors, a.since_mtime, a.until_mtime)
    except Exception as e:
        print("[summarize_runs] ERROR loading runs: %s" % e, file=sys.stderr)
        return 2
    if a.out_md:
        os.makedirs(os.path.dirname(os.path.abspath(a.out_md)), exist_ok=True)
        with open(a.out_md, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
        print("[summarize_runs] WROTE %s (runs=%d)" % (a.out_md, len(items)))
    if a.verify_report:
        if not os.path.isfile(a.verify_report):
            print("[summarize_runs] ERROR report not found: %s" % a.verify_report, file=sys.stderr)
            return 2
        txt = open(a.verify_report, encoding="utf-8-sig").read()
        probs = verify_report(txt, items, parse_errors)
        if probs:
            print("[summarize_runs] VERIFY FAIL (%d):" % len(probs))
            for p in probs[:20]:
                print("  - " + p)
            return 1
        print("[summarize_runs] VERIFY PASS (%s)" % a.verify_report)
        return 0
    if not a.out_md:
        sys.stdout.write(md)
    return 1 if parse_errors else 0


if __name__ == "__main__":
    sys.exit(main())
