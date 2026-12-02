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
