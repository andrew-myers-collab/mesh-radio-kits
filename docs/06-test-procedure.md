Title: Range and message test
Doc-ID: MRK-06
Revision: A
Status: draft
Hazard-Class: rf
Reviewed-By: none
Reviewed-Date: none
---
# Range and message test

## Purpose
Measure the range between kits at three points, and check that a message crosses three nodes.

## Safety
WARNING: Do not walk into traffic or onto private land while you watch a screen. Test in daylight, with a second person. Keep the antenna fitted on every node.

## Parts and tools
- Three configured kits, called node A, node B, and node C [P-001]
- Three charged power banks [P-003]
- A phone with the Meshtastic app for each kit
- A tape measure, or a map app to read distance
- Copies of the test record, document 07

## Steps
1. Safety: Check that each node has its antenna fitted and that no power bank is hot or damaged.
2. Turn on all three nodes. Put them side by side for one minute.
3. Check that each phone shows the two other nodes.
4. Range test, point 1: Leave node B in place. Move node A about 100 m away with a clear view of node B.
5. Send the text "test 1" from node A. Record the result on the test record.
6. Range test, point 2: Move node A to a spot about 300 m away. Repeat the message and record the result.
7. Range test, point 3: Move node A to a spot with no clear view, for example behind a building. Repeat the message and record the result.
8. Record the distance, the rssi, and the snr for each point.
9. Relay test: Place node A and node C out of direct range, with node B between them.
10. Send the text "relay 1" from node A. Check that node C receives it. Record the result.
11. Turn node B off. Send "relay 2" from node A. Record whether node C receives it.
12. Turn off all nodes. Store each kit in a dry place.

## Check your work
- Every point has a filled row in the test record.
- You recorded the rssi and the snr, or you wrote "not shown".
- The relay test shows if node C received the message with node B on and off.

## If it does not work
- No message at 100 m: check the antenna, the region, and the preset on both nodes. They must match.
- Messages arrive late: wait one minute, then send again.
- Results change between runs: record each run. Range varies with weather and local noise.

## References
- Document 05, Placement.
- Document 07, Test record.
- Meshtastic documentation, "LoRa Configuration" (meshtastic.org/docs).
