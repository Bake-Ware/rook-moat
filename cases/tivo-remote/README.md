# TiVo remote housing, revision 2.9

How to print and assemble it: [builds/tivo-remote.md](../../builds/tivo-remote.md).

| File | What it is |
|---|---|
| `slab_C.fission` | The design, with its sizes as named parameters |
| `slab_C_top.stl`, `slab_C_bottom.stl` | The halves, turned the way they print |
| `slab_C_top.step`, `slab_C_bottom.step` | The halves for other CAD programs |
| `slab_C_plate.3mf` | Both halves on one plate |
| `fit_test.stl`, `fit_test.fission` | A short test piece for the keys and the screen |
| `gen_slab.py` and the other scripts | The generator of `slab_C.fission`. `gen_plate.py` holds the measured key pattern |
| `tools/` | `export_C.py` writes the files above, `check_C.py` looks for parts that touch. Both need Fission, numpy and shapely |

Not affiliated with TiVo. It holds the parts of a remote you own.
