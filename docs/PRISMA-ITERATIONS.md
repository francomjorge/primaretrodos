# PRISMA stabilization

Baseline: 1.0.6, `6a0da904c92618b33d9e80dc9d69dc160e685703`, run 46351078306 success, artifact 15345983171 (11437354 bytes, metadata verified; hardware not validated).

## Iteration 1 — save path precedence
2026-11-30. Code commit `e41a13af3c66f1ce80d5c6ab9905b400ed8b4e91`. Upstream DefaultSaveFileManager registers a default path but reads effective ConfMan savepath, which can be overridden by target config. Explicitly bind /saves to active target, log target. Preserve monkey1 and SD hashed targets, partitions and existing data. This is a concrete potential cause, not confirmed physical root cause. CI run not yet visible at submission. Next: verify CI for code SHA, inspect mount/write/read diagnostics and add regression tests; do not advance past save regression without evidence. Hardware acceptance: new save, load, reboot, load, independent MI2 target. No old save recovery required.


- R42: `231806e249ab22db722548f7c8a682f2025d5b33`, run [46460324872](https://github.com/francomjorge/primaretrodos/actions/runs/46460324872), FAILED: platform_library025.py GameInfo literal anchor absent in generated source. No artifact accepted.
- R43 corrective attempt: `823f49ad88bfb82377cb2497fb6a633e2d6f6047`, CI pending. Scope GameInfo layout anchor only; no partition or DOS changes. Physical validation pending.

- R57: `394afc26e29f8ede3965ebc39a9635dc4a634833`, run 46498809692 SUCCESS; artifact 15417640660 metadata verified; hardware pending.
- P0 correction `47b0cea5f24029513540bfc22e90e84d154cdde9`: flash Monkey1 previously selected SD saves when mounted. Explicitly retain /saves and log target. CI pending visibility. Test new save/load/reboot with SD inserted and removed. No migration or partition changes.

- R58: run 46517426586 SUCCESS, artifact 15425064124 downloaded; both BIN checksums verified, app 4973792 bytes SHA256 7b7846fafe895ab15cc2843d116fec3965dffe785c84c88a03bdc8515b7b6c72. Hardware pending.
- R59 correction: `c2e75d52ac782fdcb3db913bc2668b613f883d8d`: unique exclusive SD write probe avoids stale probe after reset blocking SD save routing. CI pending; no game/save migration or DOS changes.
