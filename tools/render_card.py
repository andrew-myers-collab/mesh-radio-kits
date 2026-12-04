"""Print a plain-text node card for one config file.

Usage: python tools/render_card.py CONFIG.yaml
Exit codes: 0 ok, 1 file cannot be read or parsed, 2 bad arguments.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from miniyaml import YamlError, parse  # noqa: E402

FOOTER = "Short text messages only. Not for emergencies."


def render(text):
    """Return the card as a list of lines. Raise YamlError on bad input."""
    data, _ = parse(text)
    cfg = data.get("config") if isinstance(data.get("config"), dict) else {}
    get = lambda sec, key: (cfg.get(sec) or {}).get(key, "(not set)") if isinstance(cfg.get(sec), dict) else "(not set)"
    # The channel name sits in a comment so the radio tool never sees it.
    m = re.search(r"^#\s*card-channel:\s*(.+?)\s*$", text, re.M)
    return [
        f"{data.get('owner', '(not set)')} ({data.get('owner_short', '?')})",
        f"Role: {get('device', 'role')}",
        f"Region: {get('lora', 'region')}",
        f"Preset: {get('lora', 'modem_preset')}",
        f"Channel: {m.group(1) if m else '(not set)'}",
        FOOTER,
    ]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: render_card.py CONFIG.yaml", file=sys.stderr)
        return 2
    try:
        with open(argv[0], encoding="utf-8") as f:
            lines = render(f.read())
    except (OSError, YamlError) as e:
        print(f"render_card: {e}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
