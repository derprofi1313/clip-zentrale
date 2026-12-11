# Clip-Zentrale – aus Twitch-Streams automatisch virale Clips

Lange Stream-Aufnahme oder Twitch-/YouTube-Link rein → fertige **9:16-Clips** für TikTok, YouTube
Shorts und Reels raus: **Facecam oben** (mit Untertiteln), **Spiel bzw. das, was der Streamer
schaut, unten** – ohne Chat-Overlay, so groß wie möglich. Alles über eine Browser-Oberfläche,
läuft lokal auf **Windows und Linux** (macOS ohne GPU-Beschleunigung).

*English summary below.*

## Was es kann

- **KI-Auswahl mit Szenenverständnis** (Gemini): Die KI teilt den Stream in Szenen, schlägt
  Clips mit Setup + Pointe vor und prüft jeden Kandidaten in einem zweiten Durchgang mit dem
  Kontext davor und danach – Clips beginnen dort, wo ein Fremder einsteigen muss, und enden
  erst nach Pointe und Reaktion. Clips, die nur mit Stream-Kontext funktionieren, fliegen raus.
- **Wortgenaue Schnitte**: nie mitten im Satz, nicht mit „und/weil/ja…“, Lacher direkt
  danach werden mitgenommen.
- **Hype-Erkennung**: laute Momente (Schreien, Lachflashs, Rage) helfen der KI.
- **Facecam-Erkennung** automatisch, im Editor per Maus/Pixel anpassbar, mit Zoom und
  Ausschnitt; Live-Vorschau im Handy-Rahmen.
- **Untertitel** Wort für Wort (Schrift, Farben, Größe einstellbar), in einem einzigen
  Encode-Durchgang mit dem Layout gerendert (NVENC, wenn vorhanden).
- **Clip-Studio**: Clips ansehen, Titel ändern, Schnitt im Stream nachziehen, herunterladen.
- **Schonend-Modus**: CPU und GPU nachrangig, wenig Grafikspeicher – nebenbei zocken geht.

## Voraussetzungen

| | |
|---|---|
| Betriebssystem | Windows 10/11 oder Linux (getestet: Ubuntu/Debian) |
| Grafikkarte | NVIDIA mit ≥ 6 GB empfohlen (ohne läuft die Transkription auf der CPU, viel langsamer) |
| ffmpeg | Windows: `winget install Gyan.FFmpeg` · Linux: `sudo apt install ffmpeg` |
| KI | kostenloser Gemini-API-Key: <https://aistudio.google.com/apikey> |
| Speicher | ~10 GB für Programme/Modelle + Platz für die Videos |

Python musst du nicht selbst installieren – das Installationsskript holt Python 3.12 über
[uv](https://docs.astral.sh/uv/).

## Installation

**Windows**

```bat
git clone https://github.com/derprofi1313/clip-zentrale.git
cd clip-zentrale
install.bat
start.bat
```

**Linux**

```bash
sudo apt install ffmpeg git          # Fedora: sudo dnf install ffmpeg git
git clone https://github.com/derprofi1313/clip-zentrale.git
cd clip-zentrale
./install.sh                         # erkennt NVIDIA automatisch, sonst CPU (--cpu erzwingt CPU)
./start.sh
```

Der Browser öffnet `http://127.0.0.1:7870` (nur auf deinem Rechner erreichbar). Dort unter
**⚙ Einstellungen** den Gemini-Key eintragen – fertig.

> Linux-Tipp: Für die Standardschrift der Untertitel (Arial Black) `sudo apt install
> ttf-mscorefonts-installer`, oder im Editor eine installierte Schrift wählen.

## Benutzung

1. **Quelle** – Datei auswählen oder Twitch-/YouTube-Link einfügen, optional nur einen
   Zeitbereich (z. B. `1:00:00-2:00:00`; bei Links wird dann nur dieser Teil geladen).
2. **Facecam & Layout** – „Erkennen“, bei Bedarf Boxen ziehen; Aufteilung, Zoom, Untertitel-Stil.
3. **Highlights** – Lautstärke-Zeitleiste mit Hype-Momenten.
4. **Produktion** – Anzahl und Länge der Clips, Start. „Nur neu rendern“ nach Layout-Änderungen.
5. **Clips** – Galerie und Clip-Studio, Download.

Ohne Browser (Kommandozeile):

```bash
./clip.sh https://www.twitch.tv/videos/123456789 --range 1:00:00-2:00:00 --clips 10 -y
clip.bat "D:\Streams\stream.mp4" --clips 15 -y          # Windows
```

Ergebnis: `ViralCutter/VIRALS/<Projekt>/burned_sub/`.

Dauer (RTX 4060, 1 h Stream, 10 Clips): ca. 12–15 Minuten.

## Anpassen

- Layout-/Untertitel-Standard: `ViralCutter/layouts/stream_default.json`
  (`top_ratio`, `content_fill`, `cam_zoom`, `cam_pan_x/y`, `subtitle`, …)
- Erkennung liegt daneben? Im Editor Boxen setzen oder `layouts/manual_example.json` kopieren.
- KI-Modell/Key: `ViralCutter/api_config.json` (wird bei der Installation aus
  `api_config.example.json` angelegt und nie eingecheckt).
- Alte KI-Auswahl erzwingen: Umgebungsvariable `VC_BRAIN=0`.

## Projektaufbau

```
control_center/      Browser-Oberfläche (FastAPI + Vanilla-JS), Aufträge, Leistungsmodi
clip_stream.py       Kommandozeile, Download (yt-dlp), Zeitbereiche
ViralCutter/         Clip-Engine (Fork von ViralCutter, GPL-3.0)
  scripts/clip_brain.py       KI-Auswahl mit Szenen-Check + Schnittpunkte
  scripts/stream_facecam.py   Facecam-Erkennung
  scripts/stream_layout.py    9:16-Layout, Rendering in einem Durchgang
  scripts/stream_signals.py   Hype-Erkennung (Lautstärke)
tests/               Tests (laufen ohne GPU/Modelle, auch in der CI auf Linux + Windows)
```

## Hinweise

- Nur Inhalte schneiden und veröffentlichen, an denen du die Rechte hast bzw. die der
  Streamer freigibt; Plattformregeln beachten. Kein offizielles Projekt von Twitch oder
  einzelnen Streamern.
- Die KI-Prompts sind auf deutschsprachige Streams ausgelegt; andere Sprachen funktionieren,
  Titel kommen aber auf Deutsch.

## Lizenz und Danksagung

GPL-3.0 (siehe `LICENSE`), weil die Engine auf
[ViralCutter](https://github.com/RafaelGodoyEbert/ViralCutter) von Rafael Godoy Ebert (GPL-3.0)
aufbaut. Änderungen an der Engine: `ViralCutter/MODIFICATIONS.md`. Details: `CREDITS.md`.

---

## English summary

Clip-Zentrale turns long Twitch/YouTube stream recordings into vertical 9:16 short clips:
facecam with word-by-word subtitles on top, gameplay / watched content below (overlays and chat
cropped away). A two-pass Gemini selection maps the stream into scenes, proposes clips with setup
and payoff, then re-checks each candidate with its surrounding context so clips start where a
stranger needs to start and end after the punchline. Runs locally on Windows and Linux with a
browser UI (`install.bat`/`start.bat` or `./install.sh`/`./start.sh`), NVIDIA GPU recommended,
ffmpeg and a free Gemini API key required. Prompts and UI are German. License: GPL-3.0.
