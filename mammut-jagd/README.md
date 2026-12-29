# Die Jagd

3D-Kurzfilm (32 s, 1920×816, 24 fps): Ein Wolfsrudel jagt ein Mammut.
Modelle, Fell, Animation, Landschaft und Ton sind vollständig per Code erzeugt,
gerendert mit Blender/Cycles (`bpy` 5.3, Python 3.13).

Reihenfolge in `quellcode/`: Netze bauen (`test_mesh.py wolf` und `mammoth`; dazu
`wolf.mesh(.0085)` als `cache/wolf_mesh_lo.npz`), `final.sh` (Rendern),
`vis.py` (Sonnensichtbarkeit), `assemble.py` (Nachbearbeitung), `audio.py` (Ton),
danach mit ffmpeg zusammenfügen. Die Skripte erwarten daneben die Ordner `cache/`
und `out/`, eine Python-Umgebung `venv/` und die Titelschrift
`cache/Cinzel.ttf` (Google Fonts, OFL).
