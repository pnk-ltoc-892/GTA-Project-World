# Urban generation

Open **City generation** in World Inspector. The city selector displays read-only authored-zone observations. The calibration layers show blocks, parcels, street frontages, setbacks, before and after footprints, reservations and validation. Select a parcel to see its model, support probes and rejected candidates. Change the district style, seed, density, height cap or model repetition cap and regenerate. Lock a placed parcel before regenerating to preserve its transform and stock model. Stage the result to keep a reproducible local preview.

## Pilot scope

The residential calibration uses local coordinates, a four-edge street block, a protected reserve and a low-relief terrain mesh from the Phase 7 generator. Phase 8 street cross sections establish the street and sidewalk reservations. The buildings are existing Cottonmouth stock from measured CM03 styles. Their positions in the calibration are synthetic. The stock catalogue does not establish door direction, so the preview aligns the models to the plot axis and marks the facade orientation as a design assumption.

The real CM02 lead covers X 9330–9375 and Y −4470 to −4425. The five-unit survey uses transformed DFF and COL faces alongside protected vegetation footprints. Among 100 samples, 45 had matched ground contact, 49 hit road collision and six intersected protected placements. No indexed water polygon was found in the selected rectangle. No screened 20-by-20-unit ground window passed the calibration relief limit of 0.16 game units. An approved city land-use boundary or frontage is still needed before construction on a real block.

The expanded read-only CM02 screen tested 2,337 points and again found zero windows within the relief cap. The sampled CM04 candidate spans indexed water and yielded zero windows. The CM05 lead includes six flat ground windows, with the closest sampled road 21.21 units away and 4.88 units different in elevation. The sampled distance and height do not establish usable access. [Expanded CM02 screen](../analysis/phase9_cm02_expanded_screen.json) · [CM04 screen](../analysis/phase9_cm04_screen.json) · [CM05 screen](../analysis/phase9_cm05_screen.json)

District styles combine measured height, footprint, density, vegetation and recurrence data with design defaults for lot dimensions, setbacks, street spacing and appearance. Styles may produce unresolved parcels when their asset palette cannot meet the hard constraints. Existing developed areas, wet areas and deliberate open land stay protected. Unresolved LOD or texture-parent assemblies stay outside the stock-placement shortlist. The pattern library reserves access or open land. Placing associated detail objects and verifying actual doorways remain later work.

## Reproduce the preview

```powershell
$python = 'C:\msys64\ucrt64\bin\python.exe'
& $python -B tools/world_inspector.py urban-survey CM02
& $python -B tools/world_inspector.py urban-preview --dry-run
& $python -B tools/world_inspector.py urban-preview
& $python -B tools/world_inspector.py view --urban-smoke
```

The staged directory under `analysis/urban_cottonmouth` includes `scene.json`, `validation.json`, verified source fingerprints, the resolved configuration and a text IPL preview. The manifest marks it as a calibration and contains no registration delta. The package works as a review artifact. Its synthetic coordinates require selecting and qualifying an actual site before a working-copy package can be prepared.

Use `--previous PATH_TO_SCENE_JSON --lock PARCEL_ID` to reproduce a review with a locked placement. The prior scene must come from a content-addressed stage whose file hashes match. It must match the current index and parcel geometry. A conflict with the exact building height limit, placement transform or ground checks stops regeneration and keeps the prior staged result. Preview locks remain provisional. Stages remain selectable by their manifest hash.

## In-world acceptance

Survey a small frontage adjacent to known physical roads. Confirm approved land use, pedestrian access and absence of protected or water conflicts. Check the stock model, dictionary, collision, LOD and doorway before staging. After exact plan and manifest approval, use a disposable working copy and verify the approach, curb and entry on foot. Examine foundation contact around the perimeter, walk against collision, stream away and return, then repeat after save and reload. Verify that rollback restores the baseline by checksum. [Regional configuration](../config/urban_cottonmouth.json)

## CM03 field trial

The Phase 9 field package places one existing Cottonmouth model, `cms_oldh26` (111261), in the CM03 parcel at **X 10910–10930, Y −5915 to −5895**. Its asset pivot is at (10919.637, −5905.000, 13.390). The ground sits near Z 9.19. The existing road and the retained wires remain outside the parcel and the surveyed foot approach. The field package adds one text IPL entry. It keeps the combined Anne–Argal scene and uses the exact Phase 6–8 game resources as prerequisites. [Field configuration](../config/urban_cm03_trial.json)

Five two-sided render/COL traces from the east parcel edge to the existing sidewalk measured continuous support. Peak vertical separation was 0.00255 game units. The sampled road center is a separate 0.133 units below the sidewalk at the existing curb. Its FLA4 edge is present in the published Phase 5 graph. The stock footprint fits the setback envelope, and measured foundation relief beneath it is 0.0143 units. Runtime exterior appearance, doorway orientation, collision, and streaming remain part of the trial.

Use the tested working copy at `analysis/phase6_working_game`. Start near the existing sidewalk at **(10936, −5905, approximately 9.20)** and walk west to the site. Check how the model sits at its corners, whether its exterior and textures load, and how collision behaves when you walk around it. Check the visible doorway from the sidewalk. Stream away and return, then reload a test save and inspect the building again. Record any crash time and the point where the behavior changed. [Locator](../analysis/Cottonmouth-CM03-Phase9-map.png)

The owner approved manifest `db1d8c0e8cb104cd463c3a1c48bcfda3a47c7e9b000628f0f9aba715620cdb2a`. It is installed on the disposable copy, and the working-copy registration contains both the CM03 and combined Anne–Argal IPL entries. The owner confirmed the CM03 site worked in game on 2026-12-02. The loader recorded model 111261. The report covers this one placement. Detailed doorway, streaming and save/reload observations remain open. [Apply receipt](../analysis/phase9_cm03_field_apply_receipt.json) · [Gameplay evidence](../TEST_RESULTS.md#phase-79-gameplay-confirmation--2026-12-02) · [Gameplay map](../analysis/Cottonmouth-Phase9-Gameplay-Test-Map.png)

`urban-field-patch rollback` restores the exact combined Phase 6–8 registration. Use `--approval` for the approved manifest and `--approved-target` for the approved disposable copy. Scratch rollback passed. Rollback on the installed copy remains open.
