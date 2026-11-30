#!/usr/bin/env python3
"""道枢 · Daoshu Anchor — 全域记忆同步锚定算子

锚（anchor）＝体系最小自治内核的符号记录：Ω₀ ⊂ ⊙∞ ⊂ Ω。
一切全域记忆同步以锚为根，经只加不删的锚链（append-only chain）逐条钉住。
每条记录 sha256 自洽即过；prev 指针回溯至锚，篡改即断链。

用法:
  python3 daoshu_anchor.py init                # 生成锚记录 anchor.json（已存在则拒绝覆盖）
  python3 daoshu_anchor.py stamp <file>...     # 对文件取指纹，追加锚链记录
  python3 daoshu_anchor.py verify              # 校验锚链：prev 连续性 + 文件指纹
"""
import argparse, hashlib, json, sys, os
from datetime import datetime, timezone

ANCHOR_FILE = "anchor.json"
CHAIN_FILE = "anchor_chain.jsonl"

FORMULA = "Ω₀ ⊂ ⊙∞ ⊂ Ω"


def _h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _record_hash(rec: dict) -> str:
    payload = json.dumps(rec, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return _h(payload)


def cmd_init(_args) -> int:
    if os.path.exists(ANCHOR_FILE):
        print(f"refuse: {ANCHOR_FILE} 已存在，锚不可覆盖", file=sys.stderr)
        return 1
    anchor = {
        "id": "daoshu-anchor",
        "kernel": "道枢",
        "formula": FORMULA,
        "role": "全域记忆同步之根锚；账本只加不删",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    anchor["anchor_hash"] = _record_hash(anchor)
    with open(ANCHOR_FILE, "w", encoding="utf-8") as f:
        json.dump(anchor, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"anchor ok: {anchor['anchor_hash']}")
    return 0


def cmd_stamp(args) -> int:
    if not os.path.exists(ANCHOR_FILE):
        print("refuse: 先 init 生成锚记录", file=sys.stderr)
        return 1
    with open(ANCHOR_FILE, encoding="utf-8") as f:
        anchor = json.load(f)
    prev = anchor["anchor_hash"]
    if os.path.exists(CHAIN_FILE):
        with open(CHAIN_FILE, encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
        if lines:
            prev = _record_hash(json.loads(lines[-1]))
    with open(CHAIN_FILE, "a", encoding="utf-8") as out:
        for path in args.files:
            if not os.path.exists(path):
                print(f"skip: {path} 不存在", file=sys.stderr)
                continue
            with open(path, "rb") as fh:
                digest = _h(fh.read())
            rec = {
                "seq": len(open(CHAIN_FILE, encoding="utf-8").read().splitlines()) if os.path.exists(CHAIN_FILE) else 0,
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "file": path,
                "sha256": digest,
                "prev": prev,
            }
            rec["hash"] = _record_hash(rec)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            prev = rec["hash"]
            print(f"stamp ok: {path} -> {digest[:16]}…")
    return 0


def cmd_verify(_args) -> int:
    if not (os.path.exists(ANCHOR_FILE) and os.path.exists(CHAIN_FILE)):
        print("verify fail: 锚记录或锚链缺失", file=sys.stderr)
        return 1
    with open(ANCHOR_FILE, encoding="utf-8") as f:
        anchor = json.load(f)
    prev = anchor["anchor_hash"]
    problems = []
    with open(CHAIN_FILE, encoding="utf-8") as f:
        for i, ln in enumerate(f.read().splitlines()):
            if not ln.strip():
                continue
            rec = json.loads(ln)
            expect = rec.pop("hash")
            if _record_hash(rec) != expect:
                problems.append(f"#{i} 记录哈希不自洽")
                continue
            if rec["prev"] != prev:
                problems.append(f"#{i} prev 断链")
            path = rec["file"]
            if os.path.exists(path):
                with open(path, "rb") as fh:
                    if _h(fh.read()) != rec["sha256"]:
                        problems.append(f"#{i} 文件指纹不符: {path}")
            prev = expect
    if problems:
        print("verify fail:")
        for p in problems:
            print(" -", p)
        return 1
    print("verify ok: 锚链完整，全部记录自洽且可回溯至锚")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="道枢锚定算子")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(func=cmd_init)
    p_stamp = sub.add_parser("stamp")
    p_stamp.add_argument("files", nargs="+")
    p_stamp.set_defaults(func=cmd_stamp)
    sub.add_parser("verify").set_defaults(func=cmd_verify)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
