DRAFT. Not tested with real radios by the build job. Not for emergency calls.

# mesh-radio-kits

[![ci](https://github.com/andrew-myers-collab/mesh-radio-kits/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/mesh-radio-kits/actions/workflows/ci.yml)

When phones and internet fail in an outage, neighbors can still send short text messages over low-power LoRa mesh radios. This repository holds the parts list, three node configuration files, the setup procedure, and the test procedure for a neighborhood Meshtastic kit. It also holds a Python linter that checks the documents, the parts list, and the configuration files.

## Quick start (30 seconds)
Requires Python 3.12 or newer. No packages to install.

```
python tools/meshlint.py docs parts configs
python tools/render_card.py configs/client.yaml
python -m unittest discover -s tests
```

Start with `docs/00-read-first.md`.

## Kit overview
One kit has these part classes. The list names no brands. The full data is in `parts/parts.csv`.

| Part | Class |
|---|---|
| P-001 | LoRa radio board, 915 MHz band |
| P-002 | Antenna, 915 MHz band, standard gain |
| P-003 | USB power bank with protection circuit |
| P-004 | USB cable |
| P-005 | Vented case |
| P-006 | Mounting strips |
| P-007 | Label card |
| P-008 | Resealable bag |

## Node profiles
Each file in `configs/` is a YAML file for the Meshtastic command line `--configure` option.

| File | Role | Use |
|---|---|---|
| `client.yaml` | CLIENT | A kit for one neighbor |
| `fixed-client.yaml` | CLIENT | A kit that stays in one place |
| `fixed-router.yaml` | ROUTER | One per group, at a high point, set by a lead volunteer |

All profiles use region US, preset LONG_FAST, hop limit 3, transmit power 20 dBm, position off, and a random Bluetooth pin. The `channel_url` is the word `PLACEHOLDER`. A lead volunteer sets the real channel on each node.

The channel name on the node card comes from a comment line (`# card-channel: ...`) in the config. A comment keeps the name out of the file that the radio tool reads.

## Linter rules
`python tools/meshlint.py <docs_dir> <parts_dir> <configs_dir> [--json] [--strict]`

Exit code 0: no errors. 1: errors. 2: bad arguments. `--json` prints a list of `id, severity, file, line, message`. `--strict` counts warnings as errors.

| ID | Check |
|---|---|
| CFG001 | Region is not US |
| CFG002 | Preset missing or not in `tools/known_presets.txt` |
| CFG003 | Hop limit not an integer 1 to 7 (warning above 4) |
| CFG004 | Transmit power above 30 dBm or above `tools/limits.json` |
| CFG005 | `channel_url` is not `PLACEHOLDER` |
| CFG006 | Role not allowed, or ROUTER outside `fixed-router.yaml` |
| CFG007 | Bluetooth `NO_PIN`, or `FIXED_PIN` with the default pin |
| CFG008 | Duplicate or too long `owner_short` |
| CFG009 | File does not parse |
| DOC001 | Header keys missing or invalid |
| DOC002 | Status reviewed without reviewer name and date |
| DOC003 | Required sections missing or out of order (docs 03, 04, 05, 06, 08) |
| DOC004 | First line under Safety is not WARNING: or CAUTION: |
| DOC005 | First step does not start with `Safety:` |
| DOC006 | Steps not consecutive |
| DOC007 | `[P-nnn]` not in the parts list |
| DOC008 | Part in the parts list cited in no document |
| DOC009 | Parts list defects (header, duplicate, gap, empty safety note, bad quantity) |
| DOC010 | Forbidden power words outside a WARNING line |
| DOC011 | Step that uses a bare or unprotected lithium cell |
| DOC012 | `00-read-first.md` lacks the two required lines |
| DOC013 | Claim word (compliant, certified, approved, guaranteed) outside a negation |
| DOC014 | Test record lacks a required field |

## Sample output
```
$ python tools/meshlint.py docs parts configs
docs/00-read-first.md OK
...
configs/fixed-router.yaml OK
files=14 findings=0 errors=0 warnings=0

$ python tools/render_card.py configs/client.yaml
Kit 01 (K01)
Role: CLIENT
Region: US
Preset: LONG_FAST
Channel: Demo Mesh
Short text messages only. Not for emergencies.

$ python tools/meshlint.py docs parts samples/bad/configs
samples/bad/configs/CFG001.yaml:10 CFG001 region is 'EU_868'; this kit supports US only
samples/bad/configs/CFG003.yaml:12 CFG003 hop_limit 9 is not an integer from 1 to 7
...
```

## Design notes
- Standard library only. A small parser in `tools/miniyaml.py` reads the YAML subset the configs use. It supports nested blocks, inline maps, quoted strings, numbers, and booleans.
- The preset list and the power limit live in data files, so a reviewer can change them without code changes.
- `samples/bad/configs/` holds one config for each CFG rule. `samples/bad/docs/DOCnnn/` holds one changed document for each of DOC003 to DOC008 and DOC012. The tests copy a bad file into a clean copy of the repository and check that only the planted rule fires.
- The `CFG005` sample holds a fake link on the reserved `example.invalid` domain. It is the only file that breaks the `PLACEHOLDER` rule, by design.
- The tool does not use `--export-config`. The syntax was not confirmed.

## Limits
- Range varies with height, line of sight, weather, and local noise. This repository gives no range figure.
- No guarantee of privacy or encryption. Anyone with the channel setting can read the messages. The repository holds no keys.
- Radio rules differ by country. This kit is set for the US 902 to 928 MHz band. Check your local rules. The text names 47 CFR Part 15 for awareness only and makes no claim about legal status.
- The preset list in `tools/known_presets.txt` holds six presets. Check it against the current Meshtastic documentation.
- The linter checks text and structure. It does not check that the radio tool accepts the config files.
- A person must test the kits with real radios before public use. All documents have `Status: draft`.

All data is synthetic.
