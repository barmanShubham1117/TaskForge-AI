"""
Simple generator to convert Python dataclasses in `models.workspace` to TypeScript interfaces
It imports the classes by name and writes files into `ui/react-app/src/types/`.
Run: python tools/generate_ts_types.py
"""
from dataclasses import is_dataclass, fields
import importlib
import typing
from typing import get_origin, get_args
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "ui" / "react-app" / "src" / "types"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLASS_NAMES = [
    "WorkspaceState",
    "SprintPlan",
    "Sprint",
    "Task",
    "EvaluationSummary",
    "Warning",
    "ReasoningEvent",
    "Operation",
    "WorkspaceMetadata",
    "RepairAction",
]


PY_TO_TS = {
    str: "string",
    int: "number",
    float: "number",
    bool: "boolean",
    typing.Any: "any",
}


def type_to_ts(tp):
    origin = get_origin(tp)
    args = get_args(tp)
    if origin is list or origin is typing.List:
        inner = type_to_ts(args[0]) if args else "any"
        return f"{inner}[]"
    if origin is dict or origin is typing.Dict:
        return "Record<string, any>"
    if origin is typing.Union:
        # Optional[T] -> Union[T, NoneType]
        nones = [a for a in args if a is type(None)]
        others = [a for a in args if a is not type(None)]
        if len(nones) and others:
            return f"{type_to_ts(others[0])} | null"
        return " | ".join(type_to_ts(a) for a in args)
    if tp in PY_TO_TS:
        return PY_TO_TS[tp]
    if hasattr(tp, "__name__"):
        return tp.__name__
    return "any"


def extract_custom_types(tp):
    origin = get_origin(tp)
    args = get_args(tp)
    if origin is list or origin is typing.List:
        return extract_custom_types(args[0]) if args else set()
    if origin is dict or origin is typing.Dict:
        return set()
    if origin is typing.Union:
        return set().union(*(extract_custom_types(a) for a in args if a is not type(None)))
    if tp in PY_TO_TS:
        return set()
    if hasattr(tp, "__name__"):
        return {tp.__name__}
    return set()


def render_interface(cls):
    if not is_dataclass(cls):
        raise TypeError(f"{cls} is not a dataclass")
    imports = set()
    lines = []
    for f in fields(cls):
        imports.update(extract_custom_types(f.type))
    imports.discard(cls.__name__)
    if imports:
        for import_name in sorted(imports):
            lines.append(f"import type {{ {import_name} }} from './{import_name}'")
        lines.append("")
    lines.append(f"export interface {cls.__name__} {{")
    for f in fields(cls):
        ts_type = type_to_ts(f.type)
        lines.append(f"  {f.name}: {ts_type};")
    lines.append("}")
    return "\n".join(lines)


def main():
    module = importlib.import_module("models.workspace")
    for name in CLASS_NAMES:
        try:
            cls = getattr(module, name)
        except AttributeError:
            # try submodules
            for sub in ["task", "sprint", "workspace_state", "evaluation", "warning", "reasoning", "operation", "repair_action"]:
                try:
                    mod = importlib.import_module(f"models.workspace.{sub}")
                    if hasattr(mod, name):
                        cls = getattr(mod, name)
                        break
                except Exception:
                    cls = None
            else:
                print(f"Skipping missing class: {name}")
                continue
        if cls is None:
            continue
        try:
            ts = render_interface(cls)
        except TypeError as e:
            print(f"Skipping {name}: {e}")
            continue
        out = OUT_DIR / f"{name}.ts"
        out.write_text(ts, encoding="utf-8")
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
