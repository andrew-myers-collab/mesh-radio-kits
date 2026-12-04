"""Small parser for the YAML subset in the node config files.

Supports: comments, nested blocks by indentation, inline {a: b} maps,
quoted strings, true/false, integers and floats. No lists, no anchors.
"""
import re


class YamlError(Exception):
    def __init__(self, line, msg):
        super().__init__(f"line {line}: {msg}")
        self.line = line
        self.msg = msg


def _scalar(text, line):
    t = text.strip()
    if t[:1] in ("'", '"'):
        if len(t) < 2 or t[-1] != t[0]:
            raise YamlError(line, "unclosed quote")
        return t[1:-1]
    if t.lower() in ("true", "false"):
        return t.lower() == "true"
    if re.fullmatch(r"-?\d+", t):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return t


def _flow(text, line):
    t = text.strip()
    if not t.endswith("}"):
        raise YamlError(line, "unclosed '{'")
    out = {}
    body = t[1:-1].strip()
    for part in (body.split(",") if body else []):
        key, sep, val = part.partition(":")
        if not sep or not key.strip():
            raise YamlError(line, "bad item in inline map")
        out[key.strip()] = _scalar(val, line)
    return out


def parse(text):
    """Return (data, lines). lines maps a key path tuple to its line number."""
    root, lines = {}, {}
    # Stack entries: [key indent, dict, child indent, path]
    stack = [[-1, root, None, ()]]
    for num, raw in enumerate(text.splitlines(), 1):
        lead = raw[: len(raw) - len(raw.lstrip())]
        if "\t" in lead:
            raise YamlError(num, "tab in indentation")
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        indent = len(lead)
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        top = stack[-1]
        if top[2] is None:
            top[2] = indent
        elif top[2] != indent:
            raise YamlError(num, "bad indentation")
        key, sep, val = s.partition(":")
        key = key.strip()
        if not sep or not re.fullmatch(r"[A-Za-z_][\w-]*", key):
            raise YamlError(num, "expected 'key: value'")
        if key in top[1]:
            raise YamlError(num, f"duplicate key '{key}'")
        path = top[3] + (key,)
        lines[path] = num
        val = val.strip()
        if val == "":
            child = {}
            top[1][key] = child
            stack.append([indent, child, None, path])
        elif val.startswith("{"):
            top[1][key] = _flow(val, num)
        else:
            top[1][key] = _scalar(val, num)
    return root, lines
