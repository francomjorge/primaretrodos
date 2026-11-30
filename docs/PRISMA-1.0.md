# PRISMA RETRO 1.0

Release only after cumulative SC047/048 integration and CI checks. Factory image exactly 16777216 bytes. Preserve working 480x480 LCD/touch, existing SCUMMVM and existing demo only; no additional bundled games. Preserve existing SD games, saves and resources. Never format SD during initialization.

## SD initialization
Create /PRISMA/{engines,packages,catalog,cache,updates,backups,diagnostics,quarantine} and /INBOX, /DOS, /SCUMMVM, /NES, /NATIVE if absent. Existing directories are authoritative until inventory and reversible migration succeed. No destructive renames, no overwrite, no automatic deletion. Record schema version only after successful initialization. Run on first boot and expose repair in touchscreen Admin SD. Inventory paths, sizes, engine availability and package versions; upload private state, never credentials or game content by default.

## Package lifecycle
GitHub manifest -> authenticated download -> SD staging -> size/hash/signature and board/ABI validation -> atomic activation -> health check -> rollback if failure. Source archives are not executable engines. Native engines require compiled compatible app or integrated runtime. OTA requires verified partition layout and rollback support. Keep previous working version. Private uploads for user-provided files only with appropriate distribution rights.

## Iterations
1. SD schema and idempotent initialization with host tests.
2. Inventory and catalog, reversible migration, safe import.
3. Manifest and package download, integrity, retry and state sync.
4. OTA and engine lifecycle, touchscreen management, CPU/BIOS fixes.
5. Regression gates, factory/app artifacts and hardware acceptance.

No release is hardware validated until tested on appliance. Do not advertise unimplemented engines as installed.
