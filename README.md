# civilkit-sand3d-parts

Parts and mechanisms for [CivilKit](https://github.com/civilkit/cadkit-kit), made from the public [Sandflow/sand3d](https://github.com/Sandflow-ai/sand3d) datasets on Hugging Face. Each part is a short Python CAD program (the Sand3D format) rebuilt as a native CivilKit feature history: dimensions are document variables, assemblies carry joints, colours and a stored Motion study. The parts are data only (`.ckpart` JSON); nothing here is ever run as code, and nothing is bundled in the app.

## Add a library in CivilKit
Catalog > Libraries > **+ Add library**, then paste the address of a library below. A repository holds many libraries (the app limits one library to 5000 parts and a 1 MB manifest), each in its own folder. Drag a card onto the model, or Insert / Open as new document. Every part has a thumbnail.

| Library | Parts | With picture | Address to paste |
|---|---:|---:|---|
| Sand3D highlights (CAD) | 133 | 133 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-highlights-cad/library.json` |
| Sand3D articulated objects | 29 | 29 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/library.json` |
| Sand3D CAD parts 01 | 2,524 | 2,524 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-01/library.json` |
| Sand3D CAD parts 02 | 2,533 | 2,533 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-02/library.json` |
| Sand3D CAD parts 03 | 2,519 | 2,519 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-03/library.json` |
| Sand3D CAD parts 04 | 2,494 | 2,494 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-04/library.json` |
| Sand3D CAD parts 05 | 2,523 | 2,523 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-05/library.json` |
| Sand3D CAD parts 06 | 2,514 | 2,514 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-06/library.json` |
| Sand3D CAD parts 07 | 2,530 | 2,530 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-07/library.json` |
| Sand3D CAD parts 08 | 2,514 | 2,514 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-08/library.json` |
| Sand3D CAD parts 09 | 417 | 417 | `https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-cad-parts-09/library.json` |

**20,568 parts in 9 libraries**; the highlights library repeats 133 of those parts.

**Start with the highlights library.** It holds 133 useful, recognisable CAD parts (enclosures, brackets, heat sinks, beams and tubes, gears and pulleys, flanges, clamps), picked by eye from a rule-filtered shortlist. The other libraries hold everything that builds, including many plain or odd parts.

## Articulated objects

**29 objects with hinge joints and a stored Motion study**, from the Articraft data in the Sand3D set (CC-BY-4.0). Use the Open button on its card in the Library browser (or drag the downloaded file into CivilKit) and it opens as its own document with the Motion study working. Inserting one into another document keeps its Motion study from CivilKit 0.8.26 on; older versions add the parts and mates but not the study. Only objects that were checked are published: the ones whose joints did not solve correctly, or that have no hinge, are left out. Of the articraft programs, only these few have been converted and checked so far.

- [Benchtop monocular laboratory microscope](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/95cd3f56865f.ckpart)
- [Camcorder with flipout screen](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/218d0660d266.ckpart)
- [Dj equipment](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/906688ffa252.ckpart)
- [Floodlight mast with tilt head](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/67c222fb95c5.ckpart)
- [Louvered shutter assembly](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/9090c3d32ee1.ckpart)
- [Parabolic dish on azimuth elevation mount](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/77f21b5bf1c0.ckpart)
- [Robotic leg](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/d57343d8277c.ckpart)
- [Simple drying rack](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/4259630107f7.ckpart)
- [Threejoint revolute chain](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/6d2af698fad0.ckpart)
- [Watch winder box with hinged lid](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/dbb0eb593ab6.ckpart)
- [Astronomical telescope on tripod](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/27a0e6fc3ca2.ckpart)
- [Bicycle crankset and pedal assembly](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/e8f21744d52f.ckpart)
- [Internet router](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/fa3eb8997392.ckpart)
- [Offsetaxis rotary stack](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/912a9c30736d.ckpart)
- [Zippo lighter](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/3c063889709c.ckpart)
- [Simple aframe step ladder](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/30f0e2718c5e.ckpart)
- [Conventional oven with dropdown door](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/f4558968c541.ckpart)
- [Drone](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/eeaa8929bab0.ckpart)
- [Ceiling fan](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/fd0005491463.ckpart)
- [Sliding security gate](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/0c012cbd03aa.ckpart)
- [Monitor mount](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/b50472519e76.ckpart)
- [Overear headphones with folding earcups](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/bd2b4d4583b6.ckpart)
- [Hinged window or hatch](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/3ba49a712f48.ckpart)
- [Glasses](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/d92a4a7492ae.ckpart)
- [Desktop pencil sharpener with hand crank and drawer](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/f1d19b4440c6.ckpart)
- [Undershot waterwheel](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/960294f8aab8.ckpart)
- [Film clapperboard with hinged slate](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/d458fc109955.ckpart)
- [Arcade machine](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/1ad6b4004ab9.ckpart)
- [Cctv mast with pantilt camera head](https://raw.githubusercontent.com/civilkit/civilkit-sand3d-parts/main/libraries/sand3d-articulated/p/c36f2d4dc4b6.ckpart)

## Things that move

Articulated objects from the Sand3D datasets, imported by the same converter: each joint becomes a hinge mate and the Motion tab holds a stored study. The animations are posed from the joint data in the programs and drawn in colour from the part colours; the real app shows them with its own shading. These objects are not in the libraries yet.

<table>
<tr>
<td align="center"><img src="gallery/router-antennas.gif" width="380" alt="Router with four antennas"><br>Router with four antennas</td>
<td align="center"><img src="gallery/louvered-shutter.gif" width="380" alt="Louvered shutter, nine hinges"><br>Louvered shutter, nine hinges</td>
</tr>
<tr>
<td align="center"><img src="gallery/dish-tracker.gif" width="380" alt="Dish on an azimuth and elevation mount"><br>Dish on an azimuth and elevation mount</td>
<td align="center"><img src="gallery/drying-rack.gif" width="380" alt="Folding drying rack"><br>Folding drying rack</td>
</tr>
<tr>
<td align="center"><img src="gallery/robot-leg.gif" width="380" alt="Robot leg"><br>Robot leg</td>
<td align="center"><img src="gallery/telescope.gif" width="380" alt="Telescope on a tripod"><br>Telescope on a tripod</td>
</tr>
<tr>
<td align="center"><img src="gallery/robot-arm.gif" width="380" alt="Three-joint arm"><br>Three-joint arm</td>
<td align="center"><img src="gallery/task-lamp.gif" width="380" alt="Wall task lamp"><br>Wall task lamp</td>
</tr>
<tr>
<td align="center"><img src="gallery/step-ladder.gif" width="380" alt="Step ladder, legs and spreaders"><br>Step ladder, legs and spreaders</td>
<td align="center"><img src="gallery/drone.gif" width="380" alt="Drone with folding arms"><br>Drone with folding arms</td>
</tr>
<tr>
<td align="center"><img src="gallery/ceiling-fan.gif" width="380" alt="Ceiling fan"><br>Ceiling fan</td>
<td align="center"><img src="gallery/sliding-gate.gif" width="380" alt="Sliding security gate"><br>Sliding security gate</td>
</tr>
<tr>
<td align="center"><img src="gallery/oven.gif" width="380" alt="Oven with door and knobs"><br>Oven with door and knobs</td>
<td align="center"><img src="gallery/headphones.gif" width="380" alt="Folding headphones"><br>Folding headphones</td>
</tr>
<tr>
<td align="center"><img src="gallery/glasses.gif" width="380" alt="Folding glasses"><br>Folding glasses</td>
<td align="center"><img src="gallery/pencil-sharpener.gif" width="380" alt="Pencil sharpener with crank"><br>Pencil sharpener with crank</td>
</tr>
</table>

## Some of the more intricate parts

Picked by hand from the 20,568 CAD parts; every picture is the part as CivilKit builds it. Click one to open its file.

<table>
<tr>
<td align="center"><a href="libraries/sand3d-cad-parts-06/p/ee60508359b3.ckpart"><img src="libraries/sand3d-cad-parts-06/thumbs/ee60508359b3.webp" width="240" alt="Rack case"></a><br>Rack case</td>
<td align="center"><a href="libraries/sand3d-cad-parts-03/p/9f59a09d296d.ckpart"><img src="libraries/sand3d-cad-parts-03/thumbs/9f59a09d296d.webp" width="240" alt="Vented enclosure"></a><br>Vented enclosure</td>
<td align="center"><a href="libraries/sand3d-cad-parts-05/p/dfa8476c2930.ckpart"><img src="libraries/sand3d-cad-parts-05/thumbs/dfa8476c2930.webp" width="240" alt="Lattice frame"></a><br>Lattice frame</td>
</tr>
<tr>
<td align="center"><a href="libraries/sand3d-cad-parts-02/p/132d7bbec9b8.ckpart"><img src="libraries/sand3d-cad-parts-02/thumbs/132d7bbec9b8.webp" width="240" alt="Finned base"></a><br>Finned base</td>
<td align="center"><a href="libraries/sand3d-cad-parts-06/p/46429f77bd55.ckpart"><img src="libraries/sand3d-cad-parts-06/thumbs/46429f77bd55.webp" width="240" alt="Studded roller"></a><br>Studded roller</td>
<td align="center"><a href="libraries/sand3d-cad-parts-08/p/42211e975828.ckpart"><img src="libraries/sand3d-cad-parts-08/thumbs/42211e975828.webp" width="240" alt="Embossed disc"></a><br>Embossed disc</td>
</tr>
</table>

## What is in it, honestly

| Source set | Programs in the dataset | Converted | Kernel-valid, no errors, after the converter clean-up | Of those: a feature dropped or approximated by the clean-up | Published |
|---|---:|---:|---:|---:|---:|
| CAD parts | 24,495 | 20,795 (85%) | 20,568 | 2,409 (2,004 dropped + 487 approximated, 82 both) | 20,568 |
| Mechanisms (automate) | 3,169 | 1,767 (56%) | 1,733 | 356 (356 dropped + 0 approximated, 0 both) | pending |
| Objects (articraft) | 9,209 | 1,887 (20%) | 1,850 | 22 (22 dropped + 0 approximated, 0 both) | pending |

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

