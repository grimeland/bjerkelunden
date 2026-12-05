# data

Her legges tunge filer som ikke skal i Git:

- `terreng/` DTM og DOM (GeoTIFF) og punktsky (LAZ) fra hoydedata.no
- `ortofoto/` flyfoto
- `teksturer/` egne foto av materialer

Når `terreng/dtm.npy` og `terreng/dtm.json` finnes, bruker byggeskriptet dem. De lages med `tools/terreng_til_npy.py`. Se README i roten.
