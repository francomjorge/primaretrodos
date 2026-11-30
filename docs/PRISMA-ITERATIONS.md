# PRISMA stabilization

Baseline: 1.0.6, `6a0da904c92618b33d9e80dc9d69dc160e685703`, run 46351078306 success, artifact 15345983171 (11437354 bytes, metadata verified; hardware not validated).

## Iteration 1 — save path precedence
2026-11-30. Code commit `e41a13af3c66f1ce80d5c6ab9905b400ed8b4e91`. Upstream DefaultSaveFileManager registers a default path but reads effective ConfMan savepath, which can be overridden by target config. Explicitly bind /saves to active target, log target. Preserve monkey1 and SD hashed targets, partitions and existing data. This is a concrete potential cause, not confirmed physical root cause. CI run not yet visible at submission. Next: verify CI for code SHA, inspect mount/write/read diagnostics and add regression tests; do not advance past save regression without evidence. Hardware acceptance: new save, load, reboot, load, independent MI2 target. No old save recovery required.
