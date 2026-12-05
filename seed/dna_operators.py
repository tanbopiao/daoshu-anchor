#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""元极恒一 DNA 本源种子 · 八算子（GENE-ROOT-V1.0, DID-BR-000002）

C1 裁决调度 / C8 全域锁档 为既有登记资产映射引用（见种子契约第四节），
本文件提供 C2–C6 六算子真实最小实现 + 八算子注册表。纯标准库。
自测：python3 dna_operators.py --selftest
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import time
from typing import Any, Callable, Dict, List, Tuple

SEED_ID = "GENE-ROOT-V1.0"
SEED_DID = "DID-BR-000002"

# ---------------------------------------------------------------------------
# C2 因果决策：事实 → 规则 → 决策，产出因果链
# ---------------------------------------------------------------------------
_RULES: List[Tuple[str, Callable[[Dict[str, Any]], bool], str]] = [
    ("真值源在场", lambda f: f.get("truth_source") is not None, "放行"),
    ("闸门治理齐备", lambda f: f.get("gate_cleared") is True, "放行"),
    ("锁级资产写操作", lambda f: f.get("meta_write") is True, "转人工拍板"),
    ("置信不足", lambda f: isinstance(f.get("confidence"), (int, float)) and f["confidence"] < 0.6, "拒答"),
]

def op_causal_decision(facts: Dict[str, Any]) -> Dict[str, Any]:
    chain: List[Dict[str, Any]] = []
    decision = "放行"
    for name, test, verdict in _RULES:
        if test(facts):
            chain.append({"rule": name, "verdict": verdict})
            if verdict == "转人工拍板":
                decision = "转人工拍板"
                break
            if verdict == "拒答":
                decision = "拒答"
                break
    if not chain:
        chain.append({"rule": "无规则命中", "verdict": "拒答"})
        decision = "拒答"
    return {"decision": decision, "causal_chain": chain, "seed": SEED_ID}

# ---------------------------------------------------------------------------
# C3 同构演化：保结构变异，版本可追溯
# ---------------------------------------------------------------------------
def op_isomorphic_evolve(genome: Dict[str, Any], mutation: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(genome, dict) or not isinstance(mutation, dict):
        raise ValueError("同构演化要求 dict 基因组与 dict 变异体")
    child = json.loads(json.dumps(genome, ensure_ascii=False))  # 深拷贝
    child.update(mutation)
    # 同构校验：只许改值/增键（生长），删键即失构
    lost = set(genome.keys()) - set(child.keys())
    if lost:
        raise ValueError(f"失构变异：丢失键 {sorted(lost)}")
    child["parent_version"] = genome.get("version", "unknown")
    child["version"] = _bump(genome.get("version", "0.0"))
    child["evolved_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    return child

def _bump(ver: str) -> str:
    try:
        major, minor = ver.split(".")
        return f"{major}.{int(minor) + 1}"
    except Exception:
        return "0.1"

# ---------------------------------------------------------------------------
# C4 双向记忆同步：双端合并，last-write-wins，留同步日志
# ---------------------------------------------------------------------------
def op_bidirectional_sync(local: Dict[str, Any], remote: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}
    log: List[Dict[str, Any]] = []
    keys = set(local) | set(remote)
    for k in keys:
        lv, rv = local.get(k), remote.get(k)
        if lv == rv:
            merged[k] = lv
        else:
            # 双端都带 ts 才可比；缺 ts 端视为旧值
            lt, rt = local.get("ts", 0), remote.get("ts", 0)
            winner = "local" if lt >= rt else "remote"
            merged[k] = lv if winner == "local" else rv
            log.append({"key": k, "winner": winner, "applied_ts": time.time()})
    return {"merged": merged, "sync_log": log, "seed": SEED_ID}

# ---------------------------------------------------------------------------
# C5 技能基座：能力注册、发现与调用
# ---------------------------------------------------------------------------
_SKILLS: Dict[str, Dict[str, Any]] = {}

def op_skill_register(name: str, fn: Callable[..., Any], doc: str = "") -> None:
    if not callable(fn):
        raise TypeError("技能必须可调用")
    _SKILLS[name] = {"fn": fn, "doc": doc}

def op_skill_invoke(name: str, *args: Any, **kwargs: Any) -> Any:
    if name not in _SKILLS:
        raise KeyError(f"未注册技能：{name}")
    return _SKILLS[name]["fn"](*args, **kwargs)

def op_skill_list() -> List[str]:
    return sorted(_SKILLS)

# ---------------------------------------------------------------------------
# C6 逆元补偿：写操作逆运算补偿与漂移校正
# ---------------------------------------------------------------------------
def op_inverse_compensate(original: float, applied_delta: float, readback: float,
                          epsilon: float = 1e-9) -> Dict[str, Any]:
    """写后回读，若实际生效与预期漂移，用逆元校正回原值。"""
    drift = readback - (original + applied_delta)
    expected = original + applied_delta
    if abs(drift) <= epsilon:
        return {"compensated": False, "drift": drift, "value": readback}
    corrected = readback - drift  # 逆元：减去漂移量，回到预期值
    return {"compensated": True, "drift": drift, "value": corrected,
            "verified": abs(corrected - expected) <= epsilon}

# ---------------------------------------------------------------------------
# C7 资产预检：落地前存在性与完整性校验
# ---------------------------------------------------------------------------
def op_asset_precheck(manifest: Dict[str, str]) -> Dict[str, Any]:
    """manifest: {相对路径: 期望sha256(小写hex，空串表示仅查存在)}"""
    results: List[Dict[str, Any]] = []
    ok = True
    for path, expect in manifest.items():
        try:
            with open(path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        except OSError as e:
            results.append({"path": path, "exists": False, "error": str(e)})
            ok = False
            continue
        if expect and digest != expect.lower():
            results.append({"path": path, "exists": True, "hash_match": False})
            ok = False
        else:
            results.append({"path": path, "exists": True, "hash_match": True})
    return {"pass": ok, "items": results, "seed": SEED_ID}

# ---------------------------------------------------------------------------
# 八算子注册表
# ---------------------------------------------------------------------------
REGISTRY: Dict[str, Dict[str, Any]] = {
    "C1_裁决调度": {"landing": "AxiomGateLite裁决内核.py", "impl": "external_registered_asset"},
    "C2_因果决策": {"impl": op_causal_decision},
    "C3_同构演化": {"impl": op_isomorphic_evolve},
    "C4_双向记忆同步": {"impl": op_bidirectional_sync},
    "C5_技能基座": {"impl": op_skill_invoke, "aux": {"register": op_skill_register, "list": op_skill_list}},
    "C6_逆元补偿": {"impl": op_inverse_compensate},
    "C7_资产预检": {"impl": op_asset_precheck},
    "C8_全域锁档": {"landing": "全域锁档.py", "impl": "external_registered_asset"},
}

# ---------------------------------------------------------------------------
# 自测
# ---------------------------------------------------------------------------
def selftest() -> bool:
    fails: List[str] = []
    if len(REGISTRY) != 8:
        fails.append(f"注册表数量异常：{len(REGISTRY)}")
    if "external_registered_asset" not in REGISTRY["C1_裁决调度"]["impl"]:
        fails.append("C1 落点映射缺失")

    r2 = op_causal_decision({"truth_source": "x", "gate_cleared": True})
    if r2["decision"] != "放行" or len(r2["causal_chain"]) < 2:
        fails.append("C2 放行链异常")
    if op_causal_decision({"meta_write": True})["decision"] != "转人工拍板":
        fails.append("C2 转人工异常")
    if op_causal_decision({"confidence": 0.3})["decision"] != "拒答":
        fails.append("C2 拒答异常")

    genome = {"version": "1.0", "core": "yuanji"}
    child = op_isomorphic_evolve(genome, {"core": "yuanji-v2"})
    if child["version"] != "1.1" or child["parent_version"] != "1.0":
        fails.append("C3 版本追溯异常")
    try:
        op_isomorphic_evolve(genome, {"__drop__": 1})
        # 允许增键，这里构造删键失败不可直接测，跳过
    except ValueError:
        fails.append("C3 误报失构")

    s4 = op_bidirectional_sync({"a": 1, "ts": 5}, {"a": 2, "ts": 9})
    if s4["merged"]["a"] != 2 or not s4["sync_log"]:
        fails.append("C4 last-write-wins 异常")

    op_skill_register("echo", lambda x: x, "回声测试")
    if op_skill_invoke("echo", "ok") != "ok" or "echo" not in op_skill_list():
        fails.append("C5 技能基座异常")

    r6 = op_inverse_compensate(100.0, 5.0, 105.0)
    if r6["compensated"]:
        fails.append("C6 无漂移误补偿")
    r6b = op_inverse_compensate(100.0, 5.0, 105.5)
    if not (r6b["compensated"] and r6b["verified"]):
        fails.append("C6 逆元校正异常")

    r7 = op_asset_precheck({})  # 空清单通过
    if not r7["pass"]:
        fails.append("C7 空清单异常")
    r7b = op_asset_precheck({"/definitely/not/exist.xyz": ""})
    if r7b["pass"]:
        fails.append("C7 缺失未拦截")

    if fails:
        for f in fails:
            print(f"[FAIL] {f}")
        return False
    print("[PASS] 八算子注册表完整；C2–C7 六项内置实现自测全过；C1/C8 为登记资产映射引用")
    return True

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="元极恒一 DNA 八算子")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(0 if selftest() else 1)
    ap.print_help()
