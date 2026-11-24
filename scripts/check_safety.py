#!/usr/bin/env python3
"""权限与安全定义校验：Schema 合法、内嵌示例可回放、工具权限已登记。

用法：python3 scripts/check_safety.py
依赖：jsonschema（>=4.18，支持 2020-12）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SAFETY = ROOT / "interfaces" / "safety"
TOOL_CONTRACT = ROOT / "interfaces" / "tool-contract"
PERMISSIONS = SAFETY / "permissions.json"


def load(path: Path):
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


def main() -> int:
    problems: list[str] = []
    schemas = sorted(SAFETY.glob("*.schema.json"))
    if not schemas:
        print("未找到 interfaces/safety/*.schema.json")
        return 2

    for path in schemas:
        rel = str(path.relative_to(ROOT))
        schema = load(path)
        try:
            Draft202012Validator.check_schema(schema)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{rel}: 不是合法的 2020-12 Schema：{exc.message}")
            continue

        examples = schema.get("examples") or []
        if not examples:
            problems.append(f"{rel}: 缺少 examples，无法回放验证")
            continue

        validator = Draft202012Validator(schema)
        for idx, example in enumerate(examples):
            problems += schema_errors(validator, example, f"{rel}#examples[{idx}]")

    registry = load(PERMISSIONS)
    if registry.get("version") != 1:
        problems.append("permissions.json: version 应为 1")

    grants = {"signature", "user", "service"}
    owners = {"vehicle", "hmi", "third_party", "cloud"}
    permissions = registry.get("permissions")
    if not isinstance(permissions, dict) or not permissions:
        problems.append("permissions.json: permissions 必须是非空对象")
        permissions = {}
    for name, item in permissions.items():
        if not isinstance(item, dict):
            problems.append(f"permissions.json: {name} 必须是对象")
            continue
        for field in ("grant", "owner", "description"):
            if field not in item:
                problems.append(f"permissions.json: {name} 缺少 {field}")
        if item.get("grant") not in grants:
            problems.append(f"permissions.json: {name} grant 非法：{item.get('grant')}")
        if item.get("owner") not in owners:
            problems.append(f"permissions.json: {name} owner 非法：{item.get('owner')}")

    registered = set(permissions)

    tools = sorted(TOOL_CONTRACT.glob("*.schema.json"))
    if not tools:
        problems.append("interfaces/tool-contract 下没有工具契约，无法交叉校验权限")
    for path in tools:
        rel = str(path.relative_to(ROOT))
        doc = load(path)
        for perm in doc.get("policy", {}).get("requiredPermissions", []):
            if perm not in registered:
                problems.append(f"{rel}: 权限 {perm} 未在 permissions.json 登记")

    if problems:
        print(f"FAIL: {len(problems)} 个问题")
        for item in problems:
            print(f"  - {item}")
        return 1

    example_count = sum(len(load(p).get("examples") or []) for p in schemas)
    print(
        f"OK: {len(schemas)} 份安全 Schema、{example_count} 个示例、"
        f"{len(registered)} 条权限、{len(tools)} 个工具契约交叉校验通过"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
