#!/usr/bin/env python3
"""工具契约校验：元 Schema、文件命名、错误码登记、幂等与确认约束、示例回放。

用法：python3 scripts/check_contracts.py
依赖：jsonschema（>=4.18，支持 2020-12）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
TC = ROOT / "interfaces" / "tool-contract"
META = TC / "_meta" / "tool-definition.schema.json"
REGISTRY = TC / "_meta" / "error-codes.json"
ENVELOPE = ROOT / "interfaces" / "cloud-gateway" / "envelope.schema.json"
AUDIT = ROOT / "interfaces" / "safety" / "audit-event.schema.json"

SIDE_EFFECT_FIELD = "requestId"
CONFIRM_FIELD = "confirmToken"


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"{path.relative_to(ROOT)}: JSON 解析失败：{exc}")


def schema_errors(validator: Draft202012Validator, data, label: str) -> list[str]:
    out = []
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "<root>"
        out.append(f"{label}:{loc} 不符合 Schema：{err.message}")
    return out


def defs_validator(schema: dict, name: str) -> Draft202012Validator:
    """用共享 Schema 的某个 $defs 条目校验场景步骤。"""
    root = {"$defs": schema["$defs"], "$ref": f"#/$defs/{name}"}
    return Draft202012Validator(root, format_checker=FormatChecker())


def main() -> int:
    meta = load(META)
    Draft202012Validator.check_schema(meta)
    meta_validator = Draft202012Validator(meta)
    registry = load(REGISTRY)

    files = sorted(TC.glob("*.schema.json"))
    if not files:
        print("未找到工具定义文件 interfaces/tool-contract/*.schema.json")
        return 2

    problems: list[str] = []
    for path in files:
        rel = str(path.relative_to(ROOT))
        doc = load(path)

        problems += schema_errors(meta_validator, doc, rel)
        if problems and problems[-1].startswith(rel):
            # 元 Schema 已不通过，后续逐项检查会基于错误结构，跳过
            continue

        expected = path.name.removesuffix(".schema.json")
        if doc["name"] != expected:
            problems.append(f"{rel}: name={doc['name']} 与文件名不一致")

        for err in doc["errors"]:
            reg = registry.get(str(err["code"]))
            if reg is None:
                problems.append(f"{rel}: 错误码 {err['code']} 未在 error-codes.json 登记")
                continue
            if reg["layer"] != err["layer"]:
                problems.append(
                    f"{rel}: 错误码 {err['code']} 层级应为 {reg['layer']}，实际 {err['layer']}"
                )
            if reg["name"] != err["name"]:
                problems.append(
                    f"{rel}: 错误码 {err['code']} 名称应为 {reg['name']}，实际 {err['name']}"
                )

        policy = doc["policy"]
        input_schema = doc["inputSchema"]
        required = set(input_schema.get("required", []))
        properties = input_schema.get("properties", {})

        if policy["idempotent"] and SIDE_EFFECT_FIELD not in required:
            problems.append(f"{rel}: idempotent=true 时 {SIDE_EFFECT_FIELD} 必须必填")
        if not policy["idempotent"] and SIDE_EFFECT_FIELD in properties:
            problems.append(f"{rel}: 无副作用工具不应声明 {SIDE_EFFECT_FIELD}")
        if policy["confirmLevel"] in ("R2", "R3") and CONFIRM_FIELD not in required:
            problems.append(
                f"{rel}: {policy['confirmLevel']} 必须必填 {CONFIRM_FIELD}"
            )
        if policy["confirmLevel"] in ("R0", "R1") and CONFIRM_FIELD in required:
            problems.append(f"{rel}: {policy['confirmLevel']} 不应必填 {CONFIRM_FIELD}")
        if "code" in doc["outputSchema"].get("properties", {}):
            problems.append(f"{rel}: 出参只描述成功结构，code 应走错误通道")

        for key, schema_key in (("input", "inputSchema"), ("output", "outputSchema")):
            validator = Draft202012Validator(doc[schema_key])
            problems += schema_errors(validator, doc["examples"][key], f"{rel}#examples.{key}")

    names = {p.name.removesuffix(".schema.json") for p in files}
    contracts = {name: load(TC / f"{name}.schema.json") for name in names}
    envelope_schema = load(ENVELOPE)
    audit_schema = load(AUDIT)

    ex_dir = ROOT / "interfaces" / "examples"
    for path in sorted(ex_dir.glob("*.json")):
        rel = str(path.relative_to(ROOT))
        doc = load(path)
        caps: set[str] = set()

        def walk(node) -> None:
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == "capability" and isinstance(value, str):
                        caps.add(value)
                    walk(value)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        walk(doc)
        if not caps:
            problems.append(f"{rel}: 未声明任何 capability")
        for cap in sorted(caps - names):
            problems.append(f"{rel}: capability {cap} 没有同名工具契约")

        # 每个 JSON 步骤按 kind 绑定各自的 Schema；AIDL 步骤没有 JSON 契约，跳过
        for index, step in enumerate(doc.get("steps", [])):
            kind = step.get("kind")
            label = f"{rel}#steps[{index}]"
            if kind == "cloud-request":
                envelope = step.get("envelope")
                problems += schema_errors(
                    defs_validator(envelope_schema, "request"), envelope, f"{label}.envelope"
                )
                cap = envelope.get("capability") if isinstance(envelope, dict) else None
                if cap in contracts:
                    problems += schema_errors(
                        Draft202012Validator(
                            contracts[cap]["inputSchema"], format_checker=FormatChecker()
                        ),
                        envelope.get("params"),
                        f"{label}.params",
                    )
            elif kind == "cloud-response":
                problems += schema_errors(
                    defs_validator(envelope_schema, "response"),
                    step.get("envelope"),
                    f"{label}.envelope",
                )
            elif kind == "cloud-query":
                problems += schema_errors(
                    defs_validator(envelope_schema, "operationRecord"),
                    step.get("response"),
                    f"{label}.response",
                )
            elif kind == "audit":
                problems += schema_errors(
                    Draft202012Validator(audit_schema, format_checker=FormatChecker()),
                    step.get("event"),
                    f"{label}.event",
                )

    doc = ROOT / "docs" / "05-tool-contract.md"
    text = doc.read_text(encoding="utf-8")
    for phrase in ("`null`", '`""`', "字段缺失"):
        if phrase not in text:
            problems.append(f"docs/05-tool-contract.md: 空值语义缺少 {phrase}")

    if problems:
        print(f"FAIL: {len(problems)} 个问题")
        for item in problems:
            print(f"  - {item}")
        return 1

    print(f"OK: {len(files)} 个工具契约，元 Schema / 命名 / 错误码 / 约束 / 示例全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
