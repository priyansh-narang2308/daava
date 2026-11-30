"""Tool registry: plain Python functions -> Claude tool definitions.

    reg = ToolRegistry()
    @reg.tool
    def search_docs(query: str, k: int = 5) -> list[dict]:
        '''Search the knowledge base.

        Args:
            query: what to look for, any language.
            k: number of results.
        '''

The JSON schema comes from type hints, the description from the docstring. Inputs are
validated before the function runs; errors go back to the model as is_error results.
"""
from __future__ import annotations

import inspect
import json
import re
import typing
from typing import Any, Callable

_PY2JSON = {str: "string", int: "integer", float: "number", bool: "boolean", dict: "object", list: "array"}


def _schema_for(tp) -> dict:
    origin = typing.get_origin(tp)
    if tp in _PY2JSON:
        return {"type": _PY2JSON[tp]}
    if origin in (list, typing.List):
        args = typing.get_args(tp)
        return {"type": "array", "items": _schema_for(args[0]) if args else {}}
    if origin in (dict, typing.Dict):
        return {"type": "object"}
    if origin is typing.Literal:
        return {"type": "string", "enum": list(typing.get_args(tp))}
    if origin in (typing.Union, getattr(__import__("types"), "UnionType", None)):
        args = [a for a in typing.get_args(tp) if a is not type(None)]
        return _schema_for(args[0]) if args else {}
    return {}


def _arg_docs(doc: str) -> dict[str, str]:
    out, in_args = {}, False
    for line in (doc or "").splitlines():
        s = line.strip()
        if s.lower().startswith("args:"):
            in_args = True
            continue
        if in_args:
            m = re.match(r"(\w+)\s*(?:\(.*?\))?:\s*(.+)", s)
            if m:
                out[m.group(1)] = m.group(2)
            elif s and not line.startswith((" ", "\t")):
                in_args = False
    return out


class Tool:
    def __init__(self, fn: Callable, name: str | None = None):
        self.fn, self.name = fn, name or fn.__name__
        doc = inspect.getdoc(fn) or ""
        self.description = doc.split("\n\n")[0].strip() or self.name
        hints = typing.get_type_hints(fn)
        argdoc = _arg_docs(doc)
        props, required = {}, []
        for p in inspect.signature(fn).parameters.values():
            sch = _schema_for(hints.get(p.name, str))
            if p.name in argdoc:
                sch["description"] = argdoc[p.name]
            props[p.name] = sch
            if p.default is inspect.Parameter.empty:
                required.append(p.name)
        self.schema = {"type": "object", "properties": props, "required": required, "additionalProperties": False}

    def definition(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}

    def validate(self, args: dict) -> None:
        if not isinstance(args, dict):
            raise ValueError("tool input must be an object")
        missing = [r for r in self.schema["required"] if r not in args]
        extra = [k for k in args if k not in self.schema["properties"]]
        if missing or extra:
            raise ValueError(f"missing={missing} unexpected={extra}")

    def __call__(self, **kw):
        return self.fn(**kw)


class ToolRegistry:
    def __init__(self):
        self.tools: dict[str, Tool] = {}

    def tool(self, fn=None, *, name: str | None = None):
        def wrap(f):
            t = Tool(f, name)
            self.tools[t.name] = t
            return f
        return wrap(fn) if fn else wrap

    def definitions(self) -> list[dict]:
        return [t.definition() for t in self.tools.values()]

    def run(self, name: str, args: dict) -> Any:
        if name not in self.tools:
            raise KeyError(f"unknown tool {name}")
        t = self.tools[name]
        t.validate(args)
        return t(**args)


def to_text(result: Any, limit: int = 12000) -> str:
    """Serialise a tool result for the model; keep it bounded."""
    s = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, default=str)
    return s if len(s) <= limit else s[:limit] + f"... [truncated {len(s) - limit} chars]"
