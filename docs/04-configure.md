Title: Configure and name the node
Doc-ID: MRK-04
Revision: A
Status: draft
Hazard-Class: rf
Reviewed-By: none
Reviewed-Date: none
---
# Configure and name the node

## Purpose
Apply one node profile to a kit, and give the node a name that carries no real name.

## Safety
CAUTION: Keep the antenna fitted while the board is on. Use only the profiles in the `configs` folder. A wrong setting can break radio rules or cause traffic that blocks the mesh.

## Parts and tools
- An assembled kit from document 03 [P-001]
- A smartphone with the Meshtastic app
- Optional: a computer with the Meshtastic command line tool and the USB cable [P-004]
- The profile files `client.yaml`, `fixed-client.yaml`, and `fixed-router.yaml`

## Steps
1. Safety: Check that the antenna is fitted and that the board is on [P-002].
2. Pick the profile. Use `client` for a neighbor. Use `fixed-client` for a kit that stays in one place.
3. Use `fixed-router` only when a lead volunteer tells you to. Set one per group.
4. Run `python tools/meshlint.py docs parts configs` and check that it shows no errors.
5. Connect the board to the computer with the USB cable. Run `meshtastic --configure configs/client.yaml`. Use your profile file name.
6. Or enter the same values in the phone app: region US, the preset from the profile, and the role from the profile.
7. Set the node name to "Kit NN". Set the short name to "KNN". Use a number, not a real name.
8. Set the channel to the value your lead volunteer gives you. This repository holds only the word PLACEHOLDER.
9. Check that position sharing is off. The profile sets `gps_mode: NOT_PRESENT`.
10. Check that the Bluetooth setting uses a random pin. Do not use "no pin" or the default pin.
11. Run `python tools/render_card.py configs/client.yaml`. Print the card and tape it to the kit.

## Check your work
- The app shows region US and the preset from the profile.
- The node name and short name are right, and short names are unique in your group.
- The Bluetooth pairing asks for a pin.
- The card text matches the kit.

## If it does not work
- The command rejects the file: update the Meshtastic tool, then read the error text. The key names can change between releases.
- The app does not find the node: turn Bluetooth off and on, then try again.
- Two nodes have the same short name: rename one of them.

## References
- Meshtastic documentation, "Initial Configuration" and "LoRa Configuration" (meshtastic.org/docs).
- Document 01, Concepts.
