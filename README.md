# civilkit-sand3d-parts

Parts and mechanisms for [CivilKit](https://github.com/civilkit/cadkit-kit), made from the public [Sandflow/sand3d](https://github.com/Sandflow-ai/sand3d) datasets on Hugging Face. Each part is a short Python CAD program (the Sand3D format) rebuilt as a native CivilKit feature history: dimensions are document variables, assemblies carry joints, colours and a stored Motion study. The parts are data only (`.ckpart` JSON); nothing here is ever run as code, and nothing is bundled in the app.

## Add a library in CivilKit
Catalog > Libraries > **+ Add library**, then paste the address of a library below. A repository holds many libraries (the app limits one library to 5000 parts and a 1 MB manifest), each in its own folder. Drag a card onto the model, or Insert / Open as new document. Every part has a thumbnail.

| Library | Parts | With picture | Address to paste |
|---|---:|---:|---|
| Sand3D CAD parts 01 | 2,524 | 2,524 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-01/library.json` |
| Sand3D CAD parts 02 | 2,533 | 2,533 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-02/library.json` |
| Sand3D CAD parts 03 | 2,519 | 2,519 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-03/library.json` |
| Sand3D CAD parts 04 | 2,494 | 2,494 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-04/library.json` |
| Sand3D CAD parts 05 | 2,523 | 2,523 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-05/library.json` |
| Sand3D CAD parts 06 | 2,514 | 2,514 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-06/library.json` |
| Sand3D CAD parts 07 | 2,530 | 2,530 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-07/library.json` |
| Sand3D CAD parts 08 | 2,514 | 2,514 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-08/library.json` |
| Sand3D CAD parts 09 | 417 | 417 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-09/library.json` |

**20,568 parts in 9 libraries.**

## A few of them

Picked by hand from the 20,568 CAD parts; every picture is the part as CivilKit builds it. Click one to open its file.

<table>
<tr>
<td align="center"><a href="libraries/sand3d-cad-parts-07/p/a264805b760c.ckpart"><img src="libraries/sand3d-cad-parts-07/thumbs/a264805b760c.webp" width="200" alt="Gear"></a><br>Gear</td>
<td align="center"><a href="libraries/sand3d-cad-parts-04/p/b8681b48b287.ckpart"><img src="libraries/sand3d-cad-parts-04/thumbs/b8681b48b287.webp" width="200" alt="Ribbed housing"></a><br>Ribbed housing</td>
<td align="center"><a href="libraries/sand3d-cad-parts-04/p/76696b377e29.ckpart"><img src="libraries/sand3d-cad-parts-04/thumbs/76696b377e29.webp" width="200" alt="Ventilated cap"></a><br>Ventilated cap</td>
<td align="center"><a href="libraries/sand3d-cad-parts-06/p/46429f77bd55.ckpart"><img src="libraries/sand3d-cad-parts-06/thumbs/46429f77bd55.webp" width="200" alt="Studded roller"></a><br>Studded roller</td>
</tr>
<tr>
<td align="center"><a href="libraries/sand3d-cad-parts-04/p/0fe52a011369.ckpart"><img src="libraries/sand3d-cad-parts-04/thumbs/0fe52a011369.webp" width="200" alt="Finned hub"></a><br>Finned hub</td>
<td align="center"><a href="libraries/sand3d-cad-parts-01/p/5bb29fb27174.ckpart"><img src="libraries/sand3d-cad-parts-01/thumbs/5bb29fb27174.webp" width="200" alt="Slotted plate"></a><br>Slotted plate</td>
<td align="center"><a href="libraries/sand3d-cad-parts-07/p/d7b937f9ad55.ckpart"><img src="libraries/sand3d-cad-parts-07/thumbs/d7b937f9ad55.webp" width="200" alt="Toothed collar"></a><br>Toothed collar</td>
<td align="center"><a href="libraries/sand3d-cad-parts-07/p/8912e7a1b9c2.ckpart"><img src="libraries/sand3d-cad-parts-07/thumbs/8912e7a1b9c2.webp" width="200" alt="Drilled flange"></a><br>Drilled flange</td>
</tr>
<tr>
<td align="center"><a href="libraries/sand3d-cad-parts-06/p/ee60508359b3.ckpart"><img src="libraries/sand3d-cad-parts-06/thumbs/ee60508359b3.webp" width="200" alt="Rack case"></a><br>Rack case</td>
<td align="center"><a href="libraries/sand3d-cad-parts-03/p/57f3cb93fcf6.ckpart"><img src="libraries/sand3d-cad-parts-03/thumbs/57f3cb93fcf6.webp" width="200" alt="Studded grip"></a><br>Studded grip</td>
<td align="center"><a href="libraries/sand3d-cad-parts-02/p/132d7bbec9b8.ckpart"><img src="libraries/sand3d-cad-parts-02/thumbs/132d7bbec9b8.webp" width="200" alt="Finned base"></a><br>Finned base</td>
<td align="center"><a href="libraries/sand3d-cad-parts-08/p/42211e975828.ckpart"><img src="libraries/sand3d-cad-parts-08/thumbs/42211e975828.webp" width="200" alt="Embossed disc"></a><br>Embossed disc</td>
</tr>
</table>

## What is in it, honestly

| Source set | Programs in the dataset | Converted | Kernel-valid, no errors, after the converter clean-up | Of those: a feature dropped or approximated by the clean-up | Published |
|---|---:|---:|---:|---:|---:|
| CAD parts | 24,495 | 20,795 (85%) | 20,568 | 2,409 (2,004 dropped + 487 approximated, 82 both) | 20,568 |
| Mechanisms (automate) | 3,169 | 1,767 (56%) | 1,733 | 356 (356 dropped + 0 approximated, 0 both) | pending |
| Objects (articraft) | 9,209 | 467 (5%) | pending | pending | pending |

**CAD: 20,568 parts published, every one with zero kernel errors; 2,409 of them (12%) had a feature dropped or approximated by the clean-up.**

"Dropped" means the kernel check removed a feature it could not build (the part is still valid, but it lacks that detail); "approximated" means a feature was replaced by a simpler one. A part can be both. Sets marked pending are still being converted or checked and are not in the libraries yet.

The converter reads each program with a parser (it never executes it). Programs that use something it cannot build are skipped, not faked. Main gaps: mirrored copies (`transform(..., mirror=...)`), splines, wires, lofts, `intersect`, tools that are filleted before they are placed, and slide (prismatic) joints, which the kernel cannot drive yet (they are left unmated). The libraries are filled in stages; the table above shows what is converted and checked so far, and the libraries grow as the kernel check finishes.

Quality: agreement with the dataset's reference meshes was measured on a sample only, not on every part: for about 90 of the first 100 CAD programs the overall box is within 0.1 mm and the volume within 1%. No volume comparison was run on the rest. The kernel check above says a part is a valid solid, not that it matches the original. Fillets and chamfers on bodies that were cut or joined first use an approximation for some edges, and a 24-sided circle in the reference mesh is a true circle here, so volumes differ by a fraction of a percent. Treat every part as "close to the original", not as the original.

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

