# civilkit-sand3d-parts

Parts and mechanisms for [CivilKit](https://github.com/civilkit/cadkit-kit), made from the public [Sandflow/sand3d](https://github.com/Sandflow-ai/sand3d) datasets on Hugging Face. Each part is a short Python CAD program (the Sand3D format) rebuilt as a native CivilKit feature history: dimensions are document variables, assemblies carry joints, colours and a stored Motion study. The parts are data only (`.ckpart` JSON); nothing here is ever run as code, and nothing is bundled in the app.

## Add a library in CivilKit
Catalog > Libraries > **+ Add library**, then paste the address of a library below. A repository holds many libraries (the app limits one library to 5000 parts and a 1 MB manifest), each in its own folder. Drag a card onto the model, or Insert / Open as new document. Every part has a thumbnail.

| Library | Parts | With picture | Address to paste |
|---|---:|---:|---|

**0 parts published in 0 libraries.**

## What is in it, honestly

| Source set | Programs in the dataset | Converted | Valid in the kernel (no errors) | Published |
|---|---:|---:|---:|---:|
| CAD parts | 24495 | 20795 (85%) | 6089 | 0 |
| Mechanisms (automate) | 3169 | 1767 (56%) | 245 | 0 |
| Objects (articraft) | 9209 | 467 (5%) | 0 | 0 |

The converter reads each program with a parser (it never executes it). Programs that use something it cannot build are skipped, not faked. Main gaps: mirrored copies (`transform(..., mirror=...)`), splines, wires, lofts, `intersect`, tools that are filleted before they are placed, and slide (prismatic) joints, which the kernel cannot drive yet (they are left unmated). The libraries are filled in stages; the table above shows what is converted and checked so far, and the libraries grow as the kernel check finishes.

Quality: the converter was measured against the dataset's own reference meshes on a sample (overall box within 0.1 mm and volume within 1% for 90 of the first 100 CAD programs; articulated objects match their reference meshes and physics joints). Fillets and chamfers on bodies that were cut or joined first use an approximation for some edges, and a 24-sided circle in the reference mesh is a true circle here, so volumes differ by a fraction of a percent. Treat every part as "close to the original", not as the original.

Assemblies: joints become hinge mates (with tiny marker pins) and the Motion tab shows a stored study. Where one joint sits behind another (a lamp arm, a robot arm) there is one study per joint, because a combined study needs a kernel fix (chained hinges) that is not released yet.

## Licence
The converter code in `converter/` is Apache-2.0 (`LICENSE`). The parts come from the Sandflow datasets (CC-BY-4.0) and keep their source licences and attribution inside each file; see `NOTICE.md`.

## Rebuild
```
export CK_WASM=<path to the CivilKit kernel ck_wasm.wasm>
python3 converter/rows_from_parquet.py        # raw/ from the dataset parquet files (download them from Hugging Face; never commit them)
python3 converter/convert_all.py sand3d-cad   # also sand3d-automate, sand3d-articraft
python3 converter/run_kernel.py sand3d-cad 3  # kernel check with clean-up; writes final/
python3 converter/build_library.py            # hub-out/<library>/ with library.json
node <kit checkout>/tools/library_thumbs.mjs hub-out/<library> --size 240x180
```
See `converter/` for the scripts; they expect a `hub/` working folder with `raw/`, `stage/`, `final/`.
