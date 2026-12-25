# Construction Integrity Audit

**Audit Date:** 2026-12-13  
**Working Copy Audited (Read-Only):** `analysis/phase6_working_game/`  
**Active Pointer:** [active_construction_receipt.json](../analysis/active_construction_receipt.json)  
**SHA-256 Baseline Output:** [working_copy_sha256_baseline.json](../analysis/working_copy_sha256_baseline.json) & `working_copy_sha256_baseline` table in [whole_world_gap_audit.sqlite](../analysis/whole_world_gap_audit.sqlite)

---

## 1. Active Receipt Chain & Working-Copy Verification
- **Active Pointer:** `manifest_sha256 = f2b1dc60c476bb203df81d5bf59e5f2917d95c5caeeeb5175da22f7ee3802a1a` → [installation_receipt.json](../analysis/phase9c_block_ground/5d9c87bce11cdcb50ec88d8fbbe29571c848372657391aee947ca5becbe46513/85376/between-4d13d29f5c75/cumulative/installation_receipt.json) (`batch: blocks-9812a3526622`).
- **Parent Chain:** Verified unbroken across **36 cumulative steps** (`0`: `blocks-9812a3526622` back to `35`: `land-274691-east`).
- **Disk Presence Check:** All **730** file paths listed in `rec['files']` exist in `analysis/phase6_working_game/` (`missing = 0`). The working copy contains **37 `pew_*` directories** under `data/` and **1,388 lines** in `data/gta.dat` (`744` `pew_`/pilot lines).

---

## 2. Legacy `"prototype"` Sentinel Finding & New SHA-256 Baseline
- **Finding:** All **730** entries in `rec['files']` inside the active `installation_receipt.json` store the literal sentinel string `"prototype"` instead of SHA-256 digests, and no `package/manifest.json` exists adjacent to the `cumulative/` receipt. Additionally, `audit_world_readiness.py` compares `data/gta.dat` against an older prototype snapshot rather than the cumulative build.
- **Resolution (Non-Destructive):**
  - Historical receipts and packages were preserved untouched (no historical receipt was overwritten or silently repaired).
  - A new checkpoint baseline of all **730** installed receipt files in `analysis/phase6_working_game/` was computed and recorded in [working_copy_sha256_baseline.json](../analysis/working_copy_sha256_baseline.json) (`730/730` hashed, `0` missing). **This baseline is a newly established checkpoint, not retrospective proof of the historical receipt chain.**
  - **Coverage & Exclusions:** Covers all `730` files tracked by the active `installation_receipt.json` (`data/gta.dat` + `37` `pew_*` / cumulative batch archives, IDEs, and IPLs). Unmodified base `game/` files outside the receipt and runtime logs/save slots are excluded from this list.
  - **Verification & Enforcement:** [pe_baseline_verify.py](../tools/pe_baseline_verify.py) (`verify_working_copy_baseline`) verifies all 730 SHA-256 digests against `analysis/phase6_working_game/` and rejects `"prototype"` sentinels. [pe_prototype_patch.py](../tools/pe_prototype_patch.py) (`execute(..., construction=True)`) now enforces `verify_working_copy_baseline` before any `apply` on `analysis/phase6_working_game/`. Subsequent construction batches must call `update_working_copy_baseline` after a verified `apply` or `rollback`.

---

## 3. Statistical Discrepancy Resolution
1. **Terrain (`72,825,195.31` vs `72,861,394.54` vs `72,864,823.92` vs `72,866,612.66` vs `71,794.87`):**
   - `72,825,195.31`: `interiors` only (17,706 full + 3,749 quarter cells).
   - `72,864,823.92`: `interiors` + 9 `block_ground` models (`39,628.61`). `PROGRESS.md` wrote `72,861,394.54` (`72,864,823.92 - 3,429.385` for `pe7f744f31e553e476e`), omitting the latest block's area from its prose sum.
   - `72,866,612.66`: `construction_backlog.json` sum of `generated_terrain_xy` across all 24 region entries.
   - `71,794.87`: `coverage.union_xy` in `installation_receipt.json` — measures **only** RDREG03 corridor + block ground union, excluding the `72.83M` `interiors` layer.
2. **Roads (`3,023.58` vs `119,115.68` vs `1,873,879.19`):**
   - `3,023.58`: Constructed RDREG03 road length (177 graph pairs).
   - `119,115.68`: Unique primary-route target length (`8,478` pairs in `primary_road_survey.json`, `170` installed).
   - `1,873,879.19`: Total published graph length (`150,370` pairs in `construction_backlog.json`).
3. **Railways (`591` placements / `125` `road`-category):**
   - `rail-inventory.json` confirms `125` of `591` exterior rail-textured placements carry the `road` category in `project_eagle_world.sqlite` (`144,294` triangles total). Earlier surveys counted some rail faces as vehicle roads; rail intervals are now isolated from vehicle road coverage.

---

## 4. Regression Test Suite Diagnosis
Running `C:\msys64\ucrt64\bin\python.exe -B -m unittest discover -s tests` executed **98 tests in 36.344s**: **96 passed, 2 errored**:
- `test_installed_inputs_rebuild_combined_stage` ([tests/test_anne_argal_trial.py:73](file:///C:/Users/Asus/Desktop/Project%20Cleanup/tests/test_anne_argal_trial.py#L73))
- `test_surveyed_cm03_building_and_access_round_trip` ([tests/test_urban_field.py:76](file:///C:/Users/Asus/Desktop/Project%20Cleanup/tests/test_urban_field.py#L76))

**Root Cause:** Both tests call `pe_anne_argal_trial.source_package(...)` → `pe_prototype_patch.verified_package(...)` on `analysis\prototype_anne_argal\0dc91757489a530ee5b4864d7015aa1e5ae92a6963422153b2df3949073990f1\manifest.json`. `icacls` and `Get-Item` confirm **OS-level `Access is denied`** (`PermissionError: [Errno 13]`) on that specific `manifest.json` file. Restoring read permissions on that file (or re-staging the read-only fixture with owner consent) is required to return the suite to 98/98 passing.
