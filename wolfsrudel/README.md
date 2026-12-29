# Wolfsrudel

3D-Spiel zum Film „Die Jagd“ (Ordner `mammut-jagd/`): Du bist ein Wolf, lebst in einem Rudel, jagst und verteidigst den Bau.

## Spielen

Das Spiel besteht aus einzelnen Dateien und braucht einen Webserver, zum Beispiel GitHub Pages oder lokal:

    cd wolfsrudel
    python3 -m http.server

Danach im Browser `http://localhost:8000` öffnen.

| Taste | Wirkung |
|---|---|
| W A S D | Laufen |
| Umschalt | Rennen |
| E oder Mausklick | Beißen, fressen |
| Leertaste | Sprung, ausweichen |
| C | Schleichen |
| Q | Heulen, das Rudel greift an |
| P | Pause |

Am Handy läuft der linke Daumen (ganz nach außen: rennen), der rechte sieht sich um. Der Spielstand liegt im Browser.

## Aufbau

- `js/rechnen.js` Gelände und Animationen, übertragen aus den Film-Skripten
- `js/bild.js` Fell, Schnee, Himmel, Schatten, Farblook (three.js, WebGL 2)
- `js/tiere.js`, `js/welt.js` Bewegung und Verhalten
- `js/geschichte.js` die fünf Kapitel und das freie Leben danach
- `js/spiel.js` Steuerung, Kamera, Oberfläche; `js/ton.js` Klang
- `quellcode/` Skripte, die Modelle, Bilder und Klänge aus dem Film erzeugen; sie brauchen zusätzlich die Dateien aus `mammut-jagd/quellcode/`

## Lizenzen

three.js: MIT (`js/three-LICENSE.txt`). Schriften Cinzel und Alegreya Sans: SIL Open Font License (`schrift/`).
