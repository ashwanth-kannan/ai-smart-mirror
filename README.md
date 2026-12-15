# AI Smart Mirror

A two-way mirror with a display behind it that recognises the person standing in front of it, responds to voice commands and switches smart home devices. It was first built as a student project at VIT (January 2024 to March 2025), and only the presentation survived. This repository rebuilds the software as a Raspberry Pi application.

<!-- Add a photo of the mirror or a short demo GIF here, for example: -->
<!-- ![Smart mirror demo](docs/demo.gif) -->

## Status

The software in this repository is a new starter version, written in December 2026. The voice commands, user profiles, smart home control and display logic run and have unit tests. The camera and microphone parts follow the standard OpenCV and Vosk APIs but have not yet been tested on the mirror hardware.

## What it does

- Recognises enrolled users with OpenCV's YuNet face detector and SFace face recogniser, then shows a personal greeting and that user's widgets. Unknown faces get a guest view.
- Listens for a wake word ("Mirror, ...") with Vosk, which runs offline on the Pi, and answers out loud with text-to-speech.
- Switches lights, fans and other devices by publishing MQTT messages, which Home Assistant, Tasmota and ESP32 boards can all receive.
- Shows the time, the date and the current weather (from Open-Meteo, which needs no API key) as white text on black, so that only the text shows through the mirror glass.

Supported voice commands at present: turn a device on, off or toggle it, ask the time, the date or the weather, ask "who am I", and put the mirror to sleep or wake it.

## Hardware

| Part | Notes |
| --- | --- |
| Raspberry Pi 4 or 5 | Runs everything; no GPU is needed |
| Monitor behind a two-way (spy) mirror | Any HDMI monitor; a black background lets the mirror show through |
| USB or Pi camera | Mounted at the top edge, facing the user |
| USB microphone and small speaker | For voice commands and spoken replies |
| Smart plugs or ESP32 relay boards (optional) | Anything that listens on MQTT |

## How it works

```
camera ──> FaceWatcher (YuNet + SFace) ──┐
                                         ├──> event queue ──> MirrorApp ──> display (Tkinter)
microphone ──> VoskListener ─────────────┘                        │
                                                                   ├──> SmartHome ──> MQTT broker ──> devices
                                                                   └──> Speaker (pyttsx3)
```

The camera and microphone run in background threads and only put events on a queue. The main thread handles each event and updates the display, which keeps the Tkinter window safe from threading problems.

| File | Purpose |
| --- | --- |
| `smart_mirror/app.py` | Handles faces and speech and decides what to show and say |
| `smart_mirror/intents.py` | Rule-based parser that turns a sentence into a command |
| `smart_mirror/face_id.py`, `face_db.py` | Face detection, embeddings and matching |
| `smart_mirror/voice.py` | Vosk speech recognition, keyboard input for demo mode, text-to-speech |
| `smart_mirror/smarthome.py` | MQTT and dry-run backends for devices |
| `smart_mirror/ui.py` | Full-screen mirror display and a terminal version |
| `scripts/enroll_face.py` | Adds a person's face to the database |

## How to run

```bash
git clone https://github.com/ashwanth-kannan/ai-smart-mirror.git
cd ai-smart-mirror
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

**Try it on a laptop first (no camera or microphone needed).** Type sentences as if you were speaking to the mirror:

```bash
python -m smart_mirror --demo            # opens the mirror window
python -m smart_mirror --demo --headless # prints to the terminal instead
```

In demo mode, `/face ashwanth` pretends a user stepped in front of the mirror, `/face` pretends they left, and `/quit` stops the program. The smart home backend is `dry_run` by default, so commands are only logged.

**Run it on the Raspberry Pi:**

```bash
sudo apt install python3-tk espeak-ng portaudio19-dev   # display, speech output, microphone
./scripts/download_models.sh                            # face models and Vosk speech model
python scripts/enroll_face.py ashwanth                  # press SPACE a few times, then Q
python -m smart_mirror
```

Set `smart_home.backend: mqtt` and the broker details in `config.yaml` to control real devices. Press Escape to close the mirror window.

**Tests:**

```bash
pytest
```

## Design choices and assumptions

- OpenCV's YuNet and SFace models were chosen because they are small enough for a Pi CPU and need no dlib build.
- Vosk keeps speech recognition offline, so nothing said in front of the mirror leaves the house.
- Commands are matched with simple rules. A local language model could replace `intents.py` later without changing the rest of the program.
- Face embeddings are stored in `data/faces.npz` on the device and are excluded from git.

## Roadmap

- [ ] Test the camera and microphone pipeline on the Pi and the mirror frame
- [ ] Add a calendar widget and morning reminders per user
- [ ] Gesture control with MediaPipe hand tracking
- [ ] Replace the rule-based parser with a small local language model

## Author

Ashwanth Kannan · [LinkedIn](https://www.linkedin.com/in/ashwanth-kannan)
