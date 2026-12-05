#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""元极恒一 DNA 本源种子 · 唤醒执行器（GENE-ROOT-V1.0, DID-BR-000002）

五步唤醒协议（见种子契约第六节），任一步 FAIL 即终止并报告：
  1 指纹自检  2 公理注册  3 约束载入  4 算子自检  5 寻址挂载
用法：python3 dna_wake.py
"""
from __future__ import annotations
import hashlib
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACT = os.path.join(HERE, "GENE-ROOT-V1.0.md")
OPERATORS = os.path.join(HERE, "dna_operators.py")
WAKE = os.path.abspath(__file__)
MANIFEST = os.path.join(HERE, "MANIFEST.sha256")

SEED_ID = "GENE-ROOT-V1.0"
SEED_DID = "DID-BR-000002"
AXIOMS = ["单源真值公理", "稳态进化公理", "零成本优先公理", "时序溯源公理"]
CONSTRAINTS = ["安全约束", "配额约束", "边界约束", "解耦约束", "确权约束"]

receipts = []

def record(step: str, ok: bool, detail: str) -> bool:
    mark = "PASS" if ok else "FAIL"
    receipts.append(f"[{mark}] 第{step}步 · {detail}")
    return ok

def step1_fingerprint() -> bool:
    if not os.path.exists(MANIFEST):
        return record("1", False, "MANIFEST.sha256 缺失，无法指纹自检")
    expect = {}
    with open(MANIFEST, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                digest, name = line.split(maxsplit=1)
                expect[name.strip().lstrip("*")] = digest
    bad = []
    for name, digest in expect.items():
        path = os.path.join(HERE, name)
        actual = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if actual != digest:
            bad.append(name)
    ok = not bad
    return record("1", ok, f"指纹自检 {len(expect)} 份正本" + ("" if ok else f"，不符：{bad}"))

def load_contract() -> str:
    return open(CONTRACT, encoding="utf-8").read()

def step2_axioms(text: str) -> bool:
    missing = [a for a in AXIOMS if a not in text]
    return record("2", not missing, "A组四公理注册" + ("" if not missing else f"，缺失：{missing}"))

def step3_constraints(text: str) -> bool:
    missing = [c for c in CONSTRAINTS if c not in text]
    return record("3", not missing, "T组五约束载入" + ("" if not missing else f"，缺失：{missing}"))

def step4_operators() -> bool:
    spec = importlib.util.spec_from_file_location("dna_operators", OPERATORS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ok = mod.selftest()
    return record("4", ok, "八算子注册表与内置实现自检（详见上一行自测回执）")

def step5_mount() -> bool:
    print(f"[INFO] 种子身份挂载：{SEED_ID} / {SEED_DID} @ {HERE}")
    print(f"[INFO] 地址表：契约={os.path.basename(CONTRACT)} 算子={os.path.basename(OPERATORS)} 唤醒={os.path.basename(WAKE)}")
    return record("5", True, f"寻址挂载完成：{SEED_ID} / {SEED_DID}")

def main() -> int:
    print(f"=== 元极恒一 DNA 唤醒 {SEED_ID} ===")
    if not step1_fingerprint():
        _report()
        return 1
    text = load_contract()
    if not step2_axioms(text):
        _report()
        return 1
    if not step3_constraints(text):
        _report()
        return 1
    if not step4_operators():
        _report()
        return 1
    if not step5_mount():
        _report()
        return 1
    _report()
    print("=== 唤醒完成：五步全 PASS ===")
    return 0

def _report() -> None:
    for line in receipts:
        print(line)

if __name__ == "__main__":
    sys.exit(main())
