# Live Subtitles (Legendas ao Vivo)

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Real-time translated subtitles on top of your screen, for **any sound playing on your PC**: YouTube, other sites, players and calls, even when the video has no subtitles.

![Subtitle styles](imagens/estilos.png)

## Features

- Understands 20 languages and translates to English, Spanish, Portuguese and others.
- Menus in English, Spanish and Portuguese.
- **One color per voice**.
- Speech is recognized **on your PC**: the audio is never sent anywhere.
- Fully customizable subtitle: style, position, size, font, background, border, outline and colors.
- Free offline translator included. Optional, with your own key: DeepL, Google, Claude, ChatGPT, Gemini, Groq, OpenRouter and LibreTranslate. Ollama works without a key.

## Requirements

- Windows 10 or 11 (64-bit)
- NVIDIA graphics card; tested on an RTX 3070 8 GB (it runs on the processor without one, but too slowly for real time)
- About 10 GB of free disk space

## Install

1. Download **LegendasAoVivo.exe** from [Releases](../../releases/latest).
2. Open it. The first time, it asks to download the AI models (3 GB, or 4.3 GB with an NVIDIA card).
3. Play a video.

Windows may warn that the program is unknown, because the file has no paid digital signature. All the code is here for you to check.

## Usage

| To | Do this |
|---|---|
| Move the subtitle | drag it |
| Change its width | pull the sides |
| Change the text size | scroll the mouse wheel over it |
| Open the app | click the icon near the clock |
| See the options | right-click the icon |
| Show or hide | `Ctrl+Alt+L` |
| Pause | `Ctrl+Alt+P` |
| Switch subtitle language | `Ctrl+Alt+T` |
| Bigger or smaller text | `Ctrl+Alt+↑` / `Ctrl+Alt+↓` |

Minimizing or closing the window sends the app to the tray. Use **Quit** to exit.

![Settings](imagens/configuracoes.en.png)

## Limits

- The final sentence usually appears 1 to 3 seconds after it is spoken; long sentences take longer.
- Heavy games use up the graphics card and can stall the subtitles.
- With music or several people talking at once, the text and the colors get less accurate.
- Some exclusive full-screen games hide the subtitle; use "borderless window".

## Privacy

With the free translator, nothing leaves your PC. If you choose an online service, the **text** of what is said is sent to it and it may charge you. Keys are encrypted by Windows.

## Models

Each under its own license: [Whisper large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo), [NLLB-200](https://huggingface.co/OpenNMT/nllb-200-distilled-1.3B-ct2-int8) (**non-commercial use only**), [WeSpeaker](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models).

## Build the .exe from source

```
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt pyinstaller
.venv\Scripts\python app.py
.venv\Scripts\pyinstaller LegendasAoVivo.spec
```
