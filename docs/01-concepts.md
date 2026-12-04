Title: Concepts
Doc-ID: MRK-01
Revision: A
Status: draft
Hazard-Class: rf
Reviewed-By: none
Reviewed-Date: none
---
# Concepts

## What LoRa is
LoRa is a radio method for low-power, long-distance, low-speed links. It sends small packets of data. It cannot send voice, photos, or video.

## What a mesh is
Each node (one radio kit) can repeat messages from other nodes. A message can then travel from node to node. The hop limit sets how many repeats are allowed.

A low hop limit reduces radio traffic. The profiles in this repository use a hop limit of 3.

## Range
Range depends on height and line of sight. A radio on a high window can reach farther than a radio in a basement. Trees, hills, metal, and buildings reduce range.

No range is guaranteed. Measure range at your own sites with the test in document 06.

## Node roles
| Role | Use |
|---|---|
| CLIENT | A kit for one neighbor. It sends and receives messages. |
| fixed-client | The same role, but the kit stays in one place. |
| ROUTER | A kit at a high point that repeats messages. Only a lead volunteer sets this role. |

## Antenna rules
- Use the antenna supplied with the board, or a matched antenna of standard gain.
- Never transmit with no antenna fitted. This can damage the radio.
- Do not add an amplifier or a high-gain antenna. These can break the power limits.

## Privacy
The node profiles turn position sharing off. Node names must not hold a real name or an address. Use "Kit 01" style names.

## Regional rules
In the United States, low-power unlicensed radio use falls under 47 CFR Part 15. This guide names the rule for awareness. It makes no claim about legal status.

## References
- Meshtastic documentation, "LoRa Configuration" and "Initial Configuration" (meshtastic.org/docs).
- 47 CFR Part 15 (FCC).
