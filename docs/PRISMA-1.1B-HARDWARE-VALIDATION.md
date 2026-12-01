# PRISMA Retro 1.1B — hardware validation

Source commit: 3cc5fa50faa533faa29e738feaaa02aa666c61fe
CI: 46556468446 SUCCESS, artifact 15444445159.
Tested private image: PRISMA-Retro-1.1B-CARMEN-ES-factory-16MB.bin (user report).

20/25 passed, 5 failed per subsequent user clarification. Wolfenstein 3D is particularly slow. No measured FPS or sustained stability claim.

## Passed
- Cold boot, 486 SD catalog, three menu round trips, rescan.
- Monkey Island stationary 30s, walking on static background, scene transitions, horizontal scrolling, overlay open/close, no cursor trails or flicker observed.
- ScummVM save, load, power-cycle save persistence, Day of the Tentacle, Sam & Max.
- DOS Carmen Spanish language, Prince of Persia speed check.
- NES 64-in-1, Tetris, game exit and menu return.

## Failed acceptance checks (exact symptoms other than Wolfenstein not yet supplied)
- 10-minute continuous ScummVM session.
- Street Rod 2 driving.
- Wolfenstein 3D smoothness/colors: very slow per user; color correctness not separately confirmed.
- Super Mario Bros.
- Super Mario Bros. 3.

## Preservation
Treat 1.1B as candidate recovery baseline. Preserve R58 renderer and six native backend files, LCD settings, SD-only saves, Carmen ES and all existing games. No web. Do not apply experimental 1.1A renderer. Do not modify the frozen 1.0 release. Quantitative FPS and reset-free long-run tests remain open. Prioritize Wolfenstein CPU/VGA profiling and ScummVM long-run reset analysis; isolate NES Mario failures and Street Rod 2 symptoms. Do not repeat already completed acceptance checks without a relevant fix.
