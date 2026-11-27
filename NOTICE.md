# Licences and credits

The converter in `converter/` is Apache-2.0 (see `LICENSE`).

## The parts
Every part in `libraries/` is generated from a program in the Sandflow Sand3D datasets on Hugging Face ([sand3d-cad](https://huggingface.co/datasets/Sandflow/sand3d-cad), [sand3d-automate](https://huggingface.co/datasets/Sandflow/sand3d-automate), [sand3d-articraft](https://huggingface.co/datasets/Sandflow/sand3d-articraft)), which are licensed **CC-BY-4.0**. Attribution is required: each `.ckpart` carries `attribution`, `license` (the dataset licence), `sourceLicense` (the licence of the underlying source) and `source` (a link to the dataset row), and each library lists the dataset in its description.

Source licences present in the programs (all `license_status: ok`):

- sand3d-articraft: CC-BY-4.0 (9209 programs; the underlying source is CC-BY-4.0)
- sand3d-automate: CC0-1.0 (3169 programs; the underlying source is CC0-1.0)
- sand3d-cad: Apache-2.0 (16766 programs; the underlying source is Apache-2.0)
- sand3d-cad: CC-BY-4.0 (7729 programs; the underlying source is CC-BY-4.0)

## What was left out
Only programs whose dataset row says `license_status: ok` and whose source licence is on a permissive allow-list (Apache-2.0, MIT, BSD, CC0-1.0, CC-BY-3.0/4.0, ISC, Unlicense) are published. Excluded by that gate: **0**. Programs that the converter cannot build, or that fail the kernel check, are also not published (see README for the counts).

## What this is not
The parts are produced by an automatic converter; some approximate the original mesh and a few details (some fillets, chamfers, slide joints) are simplified or left out. They are modified versions of the source material, in the sense of the licences above. The dataset programs, meshes and images are not included in this repository.

## Upstream sources (as named in each part)
- Zero-To-CAD (ADSKAILab/Zero-To-CAD-1m), Apache-2.0: most of the CAD set.
- CADFS (VladPyatov/CADFS), CC BY 4.0: part of the CAD set.
- AutoMate (Jones et al., 2021; Dryad doi:10.5061/dryad.2547d7wvw), CC0-1.0: the mechanisms set.
- Articraft Data (Matt Zhou et al.), CC BY 4.0: the objects set.

Each was rewritten as a Sand3D program by Sandflow ("modified: rewritten as a sand3d program") and then converted here. Thanks to Sandflow for Sand3D and the datasets.

