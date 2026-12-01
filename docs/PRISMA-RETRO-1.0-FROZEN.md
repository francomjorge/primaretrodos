# PRISMA Retro 1.0 — frozen hardware baseline

Designation: 2026-11-30 (Argentina). Original private image: CLEAN004B PRIVATE.
Source commit: b223ed76699442ac930370a46fd926c2397abf76.
CI run: 46548856336; artifact: 15439354716 (candidate, without private game data).
CI candidate SHA-256: 88f95c73ed81f31fd77a164e2289e731fcd7700244e30aaec0fa4906a6d1ae3b.

## Exact private factory image
- Name: PRISMA-Retro-1.0-factory-16MB.bin
- Bytes: 16777216 (0x1000000)
- Flash address: 0x0
- SHA-256: 0f1f498c5bada031a1b191ae721cecbbfd01fa006bbf95a8b4e649a139e5e09c
- Byte-for-byte copy of PRISMA-CLEAN004B-PRIVATE-factory-16MB.bin; no rebuild.
- Verified first 0x610000 bytes match CI candidate. NES and DOS regions match the private data images.
- Private firmware image and user-supplied game data remain outside repository.

## Partition payloads
| Region | Offset | Length | SHA-256 |
| --- | --- | --- | --- |
| NES storage | 0x610000 | 0x240000 | 90d721a6ed71428cd796896572bac678aaa7b86f1fcaca64b125cf98f2ddae22 |
| DOS data | 0x850000 | 0x7b0000 | 5164da46a25233b90d56d3dd750e31a282f42e3b0854cac46a8d35aae7f2709c |

Monkey Island VGA SD archive: PRISMA-Monkey-Island-VGA-SD.zip, SHA-256 c8e736d132c5cd2a4be277defd1b7d9c421f451951e90841d080c52dbb982041. Extract to SD root (SCUMMVM/Monkey Island/). Saves: /PRISMA/saves/scummvm.

## Hardware validation (user report)
- DOS: Carmen Sandiego, Prince of Persia, Street Rod 2, Wolfenstein 3D all launch.
- NES: 64-in-1, Super Mario Bros., Super Mario Bros. 3, Tetris all launch.
- ScummVM: Monkey Island VGA launches from SD.
- Nine of nine launch successfully. Frequent appliance resets reported. Sustained stability, FPS and save persistence not yet verified.
- No web administration. All controls and future file management on appliance. Serial diagnostics only.

## Freeze policy
Keep this exact source baseline and private binary unchanged. Future fixes belong on development branches and receive new version identifiers. Prioritize reset cause, watchdog/panic diagnostics, resource lifecycle and memory fragmentation, without regressing the nine launch paths or graphics performance. No claim of crash-free release.
