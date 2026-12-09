#!/usr/bin/env python3
"""端云协议校验：信封、离线队列、交易会话、OpenAPI 结构、状态机与文档一致性。

用法：python3 scripts/check_end_cloud.py
依赖：jsonschema（>=4.18，支持 2020-12）、PyYAML（>=6）
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from jsonschema import Draft202012Validator, FormatChecker

try:
    import yaml
except ImportError:
    sys.exit("缺少 PyYAML：python3 -m pip install pyyaml")

ROOT = Path(__file__).resolve().parents[1]
CG = ROOT / "interfaces" / "cloud-gateway"
ENVELOPE = CG / "envelope.schema.json"
QUEUE = CG / "offline-queue.schema.json"
SESSION = CG / "charging-session.schema.json"
OPENAPI = CG / "openapi.yaml"
STATE_DOC = CG / "state-machine.md"
STATE_DIAGRAM = ROOT / "diagrams" / "mermaid" / "charging-state-machine.md"
REGISTRY = ROOT / "interfaces" / "tool-contract" / "_meta" / "error-codes.json"

EXPECTED_PATHS = {
    "/v1/agent/invoke",
    "/v1/operations/{requestId}",
    "/v1/tools/search",
    "/v1/service-status",
}

DOC_REQUIRED = {
    "docs/04-end-cloud.md": ["信封", "版本", "幂等", "查单", "离线队列", "降级矩阵"],
    "docs/03-cloud-side.md": ["S0", "S1", "S2", "S3", "Workflow"],
    "docs/05-tool-contract.md": ["工具检索", "多版本"],
}


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        sys.exit(f"{path.relative_to(ROOT)}: JSON 解析失败：{exc}")


def schema_problems(schema: dict, data, label: str) -> list[str]:
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    out = []
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "<root>"
        out.append(f"{label}:{loc} 不符合 Schema：{err.message}")
    return out


def check_schema_file(path: Path, problems: list[str]) -> None:
    rel = str(path.relative_to(ROOT))
    schema = load_json(path)
    try:
        Draft202012Validator.check_schema(schema)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{rel}: 不是合法的 2020-12 Schema：{exc}")
        return

    for example in schema.get("examples", []):
        problems += schema_problems(schema, example, f"{rel}#examples")

    for name, sub in schema.get("$defs", {}).items():
        if not isinstance(sub, dict) or "examples" not in sub:
            continue
        root = dict(schema)
        root["$ref"] = f"#/$defs/{name}"
        for example in sub["examples"]:
            problems += schema_problems(root, example, f"{rel}#$defs.{name}")


def check_envelope_semantics(envelope: dict, problems: list[str]) -> None:
    rel = "interfaces/cloud-gateway/envelope.schema.json"
    for i, item in enumerate(envelope["$defs"]["response"].get("examples", [])):
        if item["status"] in ("ERROR", "UNKNOWN") and item["error"]["code"] != item["code"]:
            problems.append(f"{rel}#$defs.response#examples[{i}]: error.code 与外层 code 不一致")


def check_queue_semantics(queue: dict, problems: list[str]) -> None:
    rel = "interfaces/cloud-gateway/offline-queue.schema.json"
    for i, item in enumerate(queue.get("examples", [])):
        if datetime.fromisoformat(item["expiresAt"]) <= datetime.fromisoformat(item["enqueuedAt"]):
            problems.append(f"{rel}#examples[{i}]: expiresAt 必须晚于 enqueuedAt")


def check_session_semantics(session: dict, problems: list[str]) -> None:
    rel = "interfaces/cloud-gateway/charging-session.schema.json"
    for i, item in enumerate(session.get("examples", [])):
        history = item["history"]
        if history[-1]["status"] != item["status"]:
            problems.append(f"{rel}#examples[{i}]: history 末条状态与顶层 status 不一致")
        seqs = [h["seq"] for h in history]
        if seqs != sorted(seqs) or len(set(seqs)) != len(seqs):
            problems.append(f"{rel}#examples[{i}]: history.seq 必须递增且不重复")
        if seqs and seqs[-1] != item["eventSeq"]:
            problems.append(f"{rel}#examples[{i}]: eventSeq 应等于 history 末条 seq")


def iter_refs(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                yield value
            else:
                yield from iter_refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from iter_refs(value)


def uses_envelope_response(doc: dict, resp: dict) -> bool:
    if "$ref" in resp:
        name = resp["$ref"].rsplit("/", 1)[-1]
        resp = doc.get("components", {}).get("responses", {}).get(name, {})
    schema = resp.get("content", {}).get("application/json", {}).get("schema", {})
    return "envelope.schema.json" in schema.get("$ref", "")


def check_openapi(problems: list[str]) -> None:
    rel = "interfaces/cloud-gateway/openapi.yaml"
    try:
        doc = yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        problems.append(f"{rel}: YAML 解析失败：{exc}")
        return

    if not str(doc.get("openapi", "")).startswith("3.1"):
        problems.append(f"{rel}: openapi 版本应为 3.1.x")

    for server in doc.get("servers", []):
        host = urlparse(server.get("url", "")).hostname or ""
        if not (host == "example.com" or host.endswith(".example.com")):
            problems.append(f"{rel}: servers.url 必须使用 example.com 示例域名，实际 {host}")

    paths = doc.get("paths", {})
    missing = EXPECTED_PATHS - set(paths)
    if missing:
        problems.append(f"{rel}: 缺少路径 {', '.join(sorted(missing))}")

    seen_ops: set[str] = set()
    for path, item in paths.items():
        for method, op in item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            oid = op.get("operationId")
            if not oid:
                problems.append(f"{rel}: {method.upper()} {path} 缺少 operationId")
            elif oid in seen_ops:
                problems.append(f"{rel}: operationId 重复：{oid}")
            else:
                seen_ops.add(oid)

            responses = {str(k): v for k, v in op.get("responses", {}).items()}
            if not any(code.startswith(("4", "5")) for code in responses):
                problems.append(f"{rel}: {oid} 缺少 4xx/5xx 错误响应")
            for code, resp in responses.items():
                if code.startswith(("4", "5")) and not uses_envelope_response(doc, resp):
                    problems.append(f"{rel}: {oid} 的 {code} 响应未引用 envelope.schema.json")

    invoke = paths.get("/v1/agent/invoke", {}).get("post", {})
    if not any(
        p.get("$ref", "").endswith("/IdempotencyKey") for p in invoke.get("parameters", [])
    ):
        problems.append(f"{rel}: /v1/agent/invoke 缺少 Idempotency-Key 参数")

    for ref in iter_refs(doc):
        if ref.startswith("./"):
            target = (OPENAPI.parent / ref.split("#", 1)[0]).resolve()
            if not target.exists():
                problems.append(f"{rel}: $ref 指向不存在的文件 {ref}")

    schemas = doc.get("components", {}).get("schemas", {})
    limit_max = (
        schemas.get("ToolSearchRequest", {}).get("properties", {}).get("limit", {}).get("maximum")
    )
    candidates_max = (
        schemas.get("ToolSearchResponse", {})
        .get("properties", {})
        .get("candidates", {})
        .get("maxItems")
    )
    if limit_max != candidates_max:
        problems.append(
            f"{rel}: 检索 limit 上限 {limit_max} 与 candidates 上限 {candidates_max} 不一致"
        )

    levels = schemas.get("ServiceStatus", {}).get("properties", {}).get("levels", {})
    level_enum = levels.get("items", {}).get("properties", {}).get("level", {}).get("enum")
    if level_enum != ["S0", "S1", "S2", "S3"]:
        problems.append(f"{rel}: ServiceStatus.level 必须完整覆盖 S0–S3")
    if levels.get("minItems") != 4 or levels.get("maxItems") != 4:
        problems.append(f"{rel}: ServiceStatus.levels 必须固定 4 条")


def mermaid_edges(text: str) -> set[tuple[str, str, str]]:
    """迁移边取（起点, 事件, 终点）三元组，事件名参与比对。"""
    edges = set()
    for m in re.finditer(
        r"^\s*([A-Z_]+)\s*-->\s*([A-Z_]+)\s*:\s*([A-Za-z0-9_.]+)", text, re.M
    ):
        edges.add((m.group(1), m.group(3), m.group(2)))
    return edges


def table_edges(text: str) -> set[tuple[str, str, str]]:
    edges = set()
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        start, event, end = cells[0], cells[1], cells[2]
        if (
            re.fullmatch(r"[A-Z_]+", start)
            and re.fullmatch(r"[A-Za-z0-9_.]+", event)
            and re.fullmatch(r"[A-Z_]+", end)
        ):
            edges.add((start, event, end))
    return edges


def check_state_machine(session: dict, problems: list[str]) -> None:
    states = set(session["properties"]["status"]["enum"])
    if not STATE_DIAGRAM.exists():
        problems.append("diagrams/mermaid/charging-state-machine.md: 文件不存在")
        return

    diagram_edges = mermaid_edges(STATE_DIAGRAM.read_text(encoding="utf-8"))
    diagram_states = {s for start, _, end in diagram_edges for s in (start, end)}
    if diagram_states != states:
        problems.append(
            "状态机图与 charging-session.schema.json 状态不一致："
            f"图多 {sorted(diagram_states - states)}，Schema 多 {sorted(states - diagram_states)}"
        )

    doc_edges = table_edges(STATE_DOC.read_text(encoding="utf-8"))
    if doc_edges != diagram_edges:
        problems.append(
            "state-machine.md 迁移表与状态图不一致："
            f"表多 {sorted(doc_edges - diagram_edges)}，图多 {sorted(diagram_edges - doc_edges)}"
        )


def check_error_layers(envelope: dict, problems: list[str]) -> None:
    registry = load_json(REGISTRY)
    reg_layers = {v["layer"] for v in registry.values()} - {"SUCCESS"}
    env_layers = set(envelope["$defs"]["error"]["properties"]["layer"]["enum"])
    if env_layers != reg_layers:
        problems.append(
            "envelope.schema.json 的错误层与 error-codes.json 不一致："
            f"信封 {sorted(env_layers)}，登记表 {sorted(reg_layers)}"
        )


def check_docs(problems: list[str]) -> None:
    for rel, words in DOC_REQUIRED.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        missing = [w for w in words if w not in text]
        if missing:
            problems.append(f"{rel}: 缺少必备内容 {', '.join(missing)}")


def main() -> int:
    problems: list[str] = []
    envelope = load_json(ENVELOPE)
    queue = load_json(QUEUE)
    session = load_json(SESSION)

    for path in (ENVELOPE, QUEUE, SESSION):
        check_schema_file(path, problems)

    check_envelope_semantics(envelope, problems)
    check_queue_semantics(queue, problems)
    check_session_semantics(session, problems)
    check_openapi(problems)
    check_state_machine(session, problems)
    check_error_layers(envelope, problems)
    check_docs(problems)

    if problems:
        print(f"FAIL: {len(problems)} 个问题")
        for item in problems:
            print(f"  - {item}")
        return 1

    print("OK: 端云信封 / 离线队列 / 交易会话 / OpenAPI / 状态机 / 文档 一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
