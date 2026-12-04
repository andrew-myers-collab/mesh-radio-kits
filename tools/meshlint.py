"""Lint the kit documents, the parts list, and the node config files.

Usage: python tools/meshlint.py DOCS_DIR PARTS_DIR CONFIGS_DIR [--json] [--strict]
Exit codes: 0 no errors, 1 errors, 2 bad arguments.
"""
import argparse
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from miniyaml import YamlError, parse  # noqa: E402

CSV_HEADER = ["part_id", "name", "spec", "qty_per_kit", "unit", "safety_note", "alt_ok"]
HEADER_KEYS = ["Title", "Doc-ID", "Revision", "Status", "Hazard-Class",
               "Reviewed-By", "Reviewed-Date"]
SECTIONS = ["Purpose", "Safety", "Parts and tools", "Steps", "Check your work",
            "If it does not work", "References"]
PROCEDURE_DOCS = {"03", "04", "05", "06", "08"}
FORBIDDEN = re.compile(r"\b(mains|120 ?V|230 ?V|outlet|backfeed|inverter)\b", re.I)
CLAIMS = re.compile(r"\b(compliant|certified|approved|guaranteed)\b", re.I)
NEGATION = re.compile(r"\b(not|no|never|without|cannot|neither|nor)\b", re.I)
RECORD_FIELDS = ["date", "node A", "node B", "distance_m", "rssi", "snr",
                 "message_delivered"]
ROLES = ["CLIENT", "CLIENT_MUTE", "ROUTER", "ROUTER_LATE"]


def finding(fid, sev, file, line, msg):
    return {"id": fid, "severity": sev, "file": file, "line": line, "message": msg}


def load_presets():
    with open(os.path.join(HERE, "known_presets.txt"), encoding="utf-8") as f:
        return {x.strip() for x in f if x.strip()}


def load_max_power():
    try:
        with open(os.path.join(HERE, "limits.json"), encoding="utf-8") as f:
            return min(30, json.load(f).get("max_tx_power_dbm", 20))
    except (OSError, ValueError):
        return 20


# ---------- configs ----------

def lint_config(path, name, text):
    """Check one config file. Return (findings, owner_short, owner_line)."""
    out = []
    try:
        data, lines = parse(text)
    except YamlError as e:
        return [finding("CFG009", "error", path, e.line, f"file does not parse: {e.msg}")], None, 1

    def get(*keys):
        cur = data
        for k in keys:
            if not isinstance(cur, dict) or k not in cur:
                return None
            cur = cur[k]
        return cur

    def at(*keys):
        for n in range(len(keys), 0, -1):
            if keys[:n] in lines:
                return lines[keys[:n]]
        return 1

    def err(fid, keys, msg, sev="error"):
        out.append(finding(fid, sev, path, at(*keys), msg))

    region = get("config", "lora", "region")
    if region != "US":
        err("CFG001", ("config", "lora", "region"), f"region is {region!r}; this kit supports US only")
    preset = get("config", "lora", "modem_preset")
    if preset not in load_presets():
        err("CFG002", ("config", "lora", "modem_preset"), f"modem_preset {preset!r} is missing or not in known_presets.txt")
    hop = get("config", "lora", "hop_limit")
    if isinstance(hop, bool) or not isinstance(hop, int) or not 1 <= hop <= 7:
        err("CFG003", ("config", "lora", "hop_limit"), f"hop_limit {hop!r} is not an integer from 1 to 7")
    elif hop > 4:
        err("CFG003", ("config", "lora", "hop_limit"), f"hop_limit {hop} is above 4 (flooding risk)", "warning")
    power = get("config", "lora", "tx_power")
    limit = load_max_power()
    if power is not None:
        if isinstance(power, bool) or not isinstance(power, (int, float)):
            err("CFG004", ("config", "lora", "tx_power"), f"tx_power {power!r} is not a number")
        elif power > limit:
            err("CFG004", ("config", "lora", "tx_power"), f"tx_power {power} dBm is above the limit of {limit} dBm")
    if get("channel_url") != "PLACEHOLDER":
        err("CFG005", ("channel_url",), "channel_url must be the literal PLACEHOLDER")
    role = get("config", "device", "role")
    if role not in ROLES:
        err("CFG006", ("config", "device", "role"), f"role {role!r} is not one of {', '.join(ROLES)}")
    elif role == "ROUTER" and name != "fixed-router.yaml":
        err("CFG006", ("config", "device", "role"), "role ROUTER is allowed only in fixed-router.yaml")
    mode = get("config", "bluetooth", "mode")
    if mode == "NO_PIN":
        err("CFG007", ("config", "bluetooth", "mode"), "bluetooth mode NO_PIN is not allowed")
    elif mode == "FIXED_PIN" and get("config", "bluetooth", "fixed_pin") in (None, 123456, "123456"):
        err("CFG007", ("config", "bluetooth", "mode"), "FIXED_PIN uses the default pin 123456")
    short = get("owner_short")
    if not isinstance(short, str) or not short:
        err("CFG008", ("owner_short",), "owner_short is missing")
        short = None
    elif len(short) > 4:
        err("CFG008", ("owner_short",), f"owner_short {short!r} is longer than 4 characters")
    return out, short, at("owner_short")


def lint_configs(configs_dir):
    files, found, seen = [], [], {}
    for name in sorted(os.listdir(configs_dir)):
        if not name.endswith(".yaml"):
            continue
        path = configs_dir.rstrip("/\\") + "/" + name
        files.append(path)
        with open(os.path.join(configs_dir, name), encoding="utf-8") as f:
            res, short, line = lint_config(path, name, f.read())
        found += res
        if short is not None:
            if short in seen:
                found.append(finding("CFG008", "error", path, line,
                                     f"owner_short {short!r} is also used in {seen[short]}"))
            else:
                seen[short] = path
    return files, found


# ---------- parts ----------

def lint_parts(parts_dir):
    """Return (files, findings, {part_id: line}, csv path)."""
    files, found, ids = [], [], {}
    for name in sorted(os.listdir(parts_dir)):
        if not name.endswith(".csv"):
            continue
        path = parts_dir.rstrip("/\\") + "/" + name
        files.append(path)
        with open(os.path.join(parts_dir, name), encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = [(reader.line_num, r) for r in reader]
        if not rows or rows[0][1] != CSV_HEADER:
            found.append(finding("DOC009", "error", path, 1, "header is not: " + ",".join(CSV_HEADER)))
        seen = {}
        for line, row in rows[1:]:
            if len(row) != len(CSV_HEADER):
                found.append(finding("DOC009", "error", path, line, f"row has {len(row)} columns, expected {len(CSV_HEADER)}"))
                continue
            pid = row[0]
            if not re.fullmatch(r"P-\d{3}", pid):
                found.append(finding("DOC009", "error", path, line, f"bad part_id {pid!r}"))
            elif pid in seen:
                found.append(finding("DOC009", "error", path, line, f"duplicate part_id {pid}"))
            else:
                seen[pid] = line
            if not row[5].strip():
                found.append(finding("DOC009", "error", path, line, f"{pid} has an empty safety_note"))
            if not re.fullmatch(r"[1-9]\d*", row[3].strip()):
                found.append(finding("DOC009", "error", path, line, f"{pid} has a bad qty_per_kit {row[3]!r}"))
        nums = sorted(int(p[2:]) for p in seen if re.fullmatch(r"P-\d{3}", p))
        for n in range(1, (nums[-1] if nums else 0) + 1):
            if n not in nums:
                found.append(finding("DOC009", "error", path, 1, f"gap in part numbers: P-{n:03d} is missing"))
        ids.update({p: (path, ln) for p, ln in seen.items()})
    return files, found, ids


# ---------- docs ----------

def parse_header(lines):
    hdr, end = {}, None
    for i, text in enumerate(lines, 1):
        if text.strip() == "---":
            end = i
            break
        m = re.match(r"([A-Za-z-]+):\s*(.*)$", text)
        if m:
            hdr[m.group(1)] = (m.group(2).strip(), i)
    return hdr, end


def lint_doc(path, name, text, part_ids, cited):
    out = []
    lines = text.splitlines()
    prefix = name[:2]
    hdr, end = parse_header(lines)

    def add(fid, line, msg):
        out.append(finding(fid, "error", path, line, msg))

    # DOC001 and DOC002
    if end is None:
        add("DOC001", 1, "header block is not closed with '---'")
    for key in HEADER_KEYS:
        if key not in hdr:
            add("DOC001", 1, f"header key {key} is missing")
    val = lambda k: hdr.get(k, ("", 1))[0]
    if "Doc-ID" in hdr and not re.fullmatch(r"MRK-\d\d", val("Doc-ID")):
        add("DOC001", hdr["Doc-ID"][1], "Doc-ID must look like MRK-NN")
    if "Status" in hdr and val("Status") not in ("draft", "reviewed"):
        add("DOC001", hdr["Status"][1], "Status must be draft or reviewed")
    if "Hazard-Class" in hdr and val("Hazard-Class") not in ("none", "battery", "rf"):
        add("DOC001", hdr["Hazard-Class"][1], "Hazard-Class must be none, battery, or rf")
    if val("Status") == "reviewed":
        who, when = val("Reviewed-By"), val("Reviewed-Date")
        if who.lower() in ("", "none", "n/a") or not re.fullmatch(r"\d{4}-\d\d-\d\d", when):
            add("DOC002", hdr["Status"][1], "reviewed status needs Reviewed-By and a Reviewed-Date (YYYY-MM-DD)")

    body = list(enumerate(lines, 1))[end or 0:]
    heads = [(i, t[3:].strip()) for i, t in body if t.startswith("## ")]

    def section(title):
        """Return the numbered lines inside a section, or None."""
        for n, (i, h) in enumerate(heads):
            if h == title:
                stop = heads[n + 1][0] if n + 1 < len(heads) else len(lines) + 1
                return i, [(j, t) for j, t in body if i < j < stop]
        return None

    if prefix in PROCEDURE_DOCS:
        # DOC003
        names = [h for _, h in heads]
        missing = [s for s in SECTIONS if s not in names]
        for s in missing:
            add("DOC003", 1, f"required section '{s}' is missing")
        order = [h for h in names if h in SECTIONS]
        if not missing and order != SECTIONS:
            add("DOC003", 1, "required sections are not in the required order")
        # DOC004
        sec = section("Safety")
        if sec:
            first = next(((j, t) for j, t in sec[1] if t.strip()), None)
            if not first or not first[1].lstrip().startswith(("WARNING:", "CAUTION:")):
                add("DOC004", first[0] if first else sec[0], "first line under Safety must start with WARNING: or CAUTION:")
        # DOC005 and DOC006
        sec = section("Steps")
        if sec:
            steps = [(j, int(m.group(1)), m.group(2)) for j, t in sec[1]
                     if (m := re.match(r"\s*(\d+)\.\s+(.*)", t))]
            if not steps or not steps[0][2].startswith("Safety:"):
                add("DOC005", steps[0][0] if steps else sec[0], "first numbered step must start with 'Safety:'")
            for k, (j, num, _) in enumerate(steps, 1):
                if num != k:
                    add("DOC006", j, f"step number {num} found, expected {k}")
                    break

    # Line-by-line rules
    for i, t in body:
        s = t.strip()
        for m in re.finditer(r"\[(P-\d{3})\]", t):
            cited.add(m.group(1))
            if m.group(1) not in part_ids:
                add("DOC007", i, f"part {m.group(1)} is not in the parts list")
        if not s.startswith("WARNING:"):
            m = FORBIDDEN.search(t)
            if m:
                add("DOC010", i, f"forbidden word {m.group(0)!r} outside a WARNING line")
        if re.match(r"\d+\.\s", s) and re.search(r"\b(bare cell|unprotected)\b", s, re.I) \
                and not NEGATION.search(s):
            add("DOC011", i, "step uses a bare or unprotected lithium cell")
        for m in CLAIMS.finditer(t):
            if not NEGATION.search(t[: m.start()]):
                add("DOC013", i, f"claim word {m.group(0)!r} outside a negation")

    if name == "00-read-first.md":
        stripped = {t.strip() for t in lines}
        for need in ("Not for emergency calls. Call the emergency number.", "Status: field test pending"):
            if need not in stripped:
                add("DOC012", 1, f"missing line: {need}")
    if name == "07-test-record.md":
        low = text.lower()
        for fld in RECORD_FIELDS:
            if fld.lower() not in low:
                add("DOC014", 1, f"test record lacks the field '{fld}'")
    return out


def lint_docs(docs_dir, parts):
    files, found, cited = [], [], set()
    for name in sorted(os.listdir(docs_dir)):
        if not name.endswith(".md"):
            continue
        path = docs_dir.rstrip("/\\") + "/" + name
        files.append(path)
        with open(os.path.join(docs_dir, name), encoding="utf-8") as f:
            found += lint_doc(path, name, f.read(), parts, cited)
    return files, found, cited


def run(docs_dir, parts_dir, configs_dir, strict=False):
    """Return (files, findings)."""
    pfiles, pfound, parts = lint_parts(parts_dir)
    dfiles, dfound, cited = lint_docs(docs_dir, parts)
    for pid, (path, line) in sorted(parts.items()):
        if pid not in cited:
            pfound.append(finding("DOC008", "error", path, line, f"part {pid} is cited in no document"))
    cfiles, cfound = lint_configs(configs_dir)
    files = dfiles + pfiles + cfiles
    found = dfound + pfound + cfound
    if strict:
        for f in found:
            f["severity"] = "error"
    found.sort(key=lambda f: (f["file"], f["line"], f["id"]))
    return files, found


def main(argv=None):
    ap = argparse.ArgumentParser(prog="meshlint")
    ap.add_argument("docs_dir")
    ap.add_argument("parts_dir")
    ap.add_argument("configs_dir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args(argv)  # argparse exits with 2 on bad arguments
    for d in (args.docs_dir, args.parts_dir, args.configs_dir):
        if not os.path.isdir(d):
            print(f"meshlint: not a directory: {d}", file=sys.stderr)
            return 2
    files, found = run(args.docs_dir, args.parts_dir, args.configs_dir, args.strict)
    errors = sum(f["severity"] == "error" for f in found)
    warnings = len(found) - errors
    if args.json:
        print(json.dumps(found, indent=2))
    else:
        bad = {f["file"] for f in found}
        for fl in files:
            if fl not in bad:
                print(f"{fl} OK")
        for f in found:
            print(f"{f['file']}:{f['line']} {f['id']} {f['message']}")
        print(f"files={len(files)} findings={len(found)} errors={errors} warnings={warnings}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
