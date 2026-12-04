# motor-microdramas

[![Microdrama engine: your vertical short drama, with no actors and no camera](https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/)](https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## What it is

You want to publish microdramas, those short, addictive soap-style series, with no actors, no camera
and no rewriting everything for each episode. **motor-microdramas** writes an original story using
the retention formula, stores everything in a **narrative memory** (who knows each secret, what has
already happened) and produces the vertical film and the episodes: images with the same face in every
scene, a voice for each character, thoughts that the audience hears and the family doesn't, subtitles
and a soundtrack.

The method has a name: **narrative memory**. The AI never writes the whole story in one go. Each
scene reads the memory, and a verifier blocks any character who acts on a secret they don't know
yet. That is why you can redo one scene without breaking the others and grow from 5 to 60 minutes.

## 📖 User guide

**https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/en/**

🛠️ Build it from scratch: **[PLAYBOOK.md](PLAYBOOK.md) (in Portuguese)** (from an empty folder to the film, with commands, prompts and checks).

## Getting started (no coding)

Open Claude Code in a new folder and paste:

> Read the repository https://github.com/linnoff88-dev/arckhe-motor-microdramas (the README and AGENTS.md). Then ask me what kind of short drama I want (theme, period, tone) and check what I already have: Claude Code, an Agnes key, a local voice generator, a Kling account. In plain language, tell me what's missing and what it costs. Don't install or spend anything before I say yes. Once I say yes: set up the engine, generate three premises and wait for me to choose; then create the cast and show me the portraits before producing the scenes. For Kling, first show me the number of clips, the credits and my balance, and only generate after my OK.

The pilot "O Patriarca Pisca" ("The Patriarch Blinks"; 8 min, 4 episodes, Agnes and Kling versions) is in the guide.

**What moves in the pilot.** In about 116 of the 128 shots, the Agnes image stays still and a program moves the camera (zoom in, pull out, pan, shake): free, and the face does not change. Real AI video only in the 6 key scenes, on the reaction shot with no dialogue (5 s each): 6 clips on Agnes (free) and the same 6 on Kling (180 credits). Only the reactions, because the lines are dubbed and an animated mouth would not match the voice. The same film comes out in three versions: camera only, Agnes and Kling.

---

## Based on

The project grew out of the architecture document **[Microdrama engine (PDF)](guia/assets/motor_microdrama.pdf) (in Portuguese)**: the microdrama narrative formula, the engine's 8 steps (premise → control), the file-based narrative memory and the scene as the unit of production.

## The process, from start to finish

🧠 session with Nei · ⚙️ script · 🤖 `claude -p` (subscription)

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Generate 3 original premises with the formula (underestimated protagonist, secret advantage, information asymmetry, escalating villain) | `python3 motor.py premissas --n 3` | 🤖 |
| 2 | Choose a premise | `python3 motor.py escolher <premissa> --id <hid>` | 🧠 |
| 3 | Cast, universe, rules, secrets and relationships → narrative memory | `python3 motor.py personagens <hid>` | 🤖 |
| 4 | Arc in N scenes: trap → reaction → reward + new threat cycles, key scenes and episode endings | `python3 motor.py historia <hid>` | 🤖 |
| 5 | Dialogue and thoughts, one scene at a time, reading the memory | `python3 motor.py cenas <hid>` | 🤖 |
| 6 | Check continuity, secrets, universe rules and retention (0 errors to proceed) | `python3 motor.py verificar <hid>` | ⚙️ |
| 7 | Directing: each scene becomes shots with framing, movement and visual prompt | `python3 motor.py dirigir <hid>` | 🤖 |
| 8 | New voices (Edge → chatterbox ref) and reference portraits/sets; check the faces | `python3 motor.py vozes` · `python3 motor.py fichas <hid>` | ⚙️ 🧠 |
| 9 | Kling price and OK | `python3 motor.py produzir <hid> --video kling --seco` | 🧠 |
| 10 | Production: images (Agnes), voices (arckhevox), animation of key scenes (Agnes and/or Kling) | `python3 motor.py produzir <hid> --video ambos --aprovado "<OK>"` | ⚙️ |
| 11 | Background music (arckhevox) | `python3 motor.py trilha <hid> --busca "suspense piano"` | ⚙️ |
| 12 | Render: 9:16 film + episodes, one version per engine for comparison | `python3 motor.py renderizar <hid> --variantes camera,agnes,kling` | ⚙️ |
| 13 | Redo just one scene, if needed | `python3 motor.py refazer <hid> --cena N` | ⚙️ |
| 14 | Publish (yt-pubx; Spanish goes through the ES channel queue) | `yt-pubx publicar …` | 🧠 |

Resuming: `python3 motor.py tudo <hid>` continues from the first pending step (`historias/<hid>/estado.json`);
everything that already exists is skipped, so a crash only costs the item in progress.

### Studio mode (after step 12): pick, annotate and redo only what's needed

A local panel for directing the story shot by shot. It uses only the engines above (Agnes, local chatterbox): nothing paid, no new model.

| # | Step | Command | Who |
|---|---|---|---|
| 15 | Open the panel: stories, episodes, cast, each shot with its versions, lines with their tones, queue, GPU and memory (installs as an app through the browser) | `python3 motor.py painel` → http://127.0.0.1:8790 | 🧠 |
| 16 | Versions: +2 images of a shot, +2 animations of a shot that animates, the same line in 2 tones (polite, restrained, intense…) | panel buttons, or `motor.py estudio <hid> takes c07p03` · `video c07p03` · `vozes c07f02 --modos educada,contida` | ⚙️ |
| 17 | Pick the version (the old one is kept in `takes/`), approve the shot, write the director's note ("darker", "holding back tears") | click in the panel, or `motor.py estudio <hid> escolher c07p03 img-2.png` · `nota c07p03 "…"` · `aprovar c07p03` | 🧠 |
| 18 | Redo only what has a note (the note rewrites the prompt through the subscription; for a line it becomes the tone) | `motor.py estudio <hid> notas` | ⚙️ |
| 19 | Night queue: versions of the approved shots (or of all of them), animations and notes, one item at a time, progress in the panel | `motor.py estudio <hid> noite` (preview first with `--seco`) | ⚙️ |
| 20 | Render only the scenes that had a new choice | `motor.py estudio <hid> render` | ⚙️ |

Studio files, in `~/projetos/output/arckhe-motor-microdramas/<hid>/`: `takes/<shot|line>/` (versions; `img-0.png` and `voz-original.wav` are the ones that already existed) and `estudio.json` (choices, notes, approvals, scenes to render, queue).
On the ARCKHÉ AI machine, the night queue takes the GPU slot: `~/projetos/wifi/scripts/fila-vaga gpu microdrama-noite -- python3 motor.py estudio <hid> noite`.

## Architecture

```
StoryEngine  01 premise → 02 characters → 03 arc → 04 dialogue            (historias/<id>/*.json)
SceneEngine  05 directing: shots, camera, visual prompt                   (historias/<id>/cenas/)
DramaEngine  06 images · voices · animation → 07 render → 08 verification (~/projetos/output/arckhe-motor-microdramas/<id>/)
```

| Memory (`historias/<id>/`) | Contents |
|---|---|
| `universo.json` | universe rules and sets |
| `personagens.json` | appearance, clothing, visual prompt, voice, `mudo` (mute) |
| `segredos.json` | who knows each piece of information from the start |
| `relacionamentos.json` | how relationships evolve |
| `arco.json` / `conflitos.json` | beats, key scenes, episode endings; open and resolved problems |
| `timeline.json` | what happened and what was revealed to whom, scene by scene |
| `cenas.json` | lines, thoughts, `usa_segredos`, `revela`, hook |
| `estado.json` | step-by-step production state (for resuming) |

The engines can be swapped in `config.yaml` without touching the story: image `agnes`; video `camera`
(code-driven movement over the image, free), `agnes` (agnes-video-2.5-flash, free) or `kling`
(official CLI via subscription, spends credits); voice `arckhevox` (local chatterbox).

## Technical installation

Requires Python 3.12 with `pyyaml` and `pytest`, FFmpeg, `uvx`, Claude Code logged in (`claude -p`),
arckhevox (ARCKHÉ AI local TTS, NVIDIA card) at `config.yaml › vozes.url` (default `localhost:8010`), the free Agnes key ([agnes-ai.com/campaign](https://agnes-ai.com/campaign)) in the `AGNES_API_KEY` variable or a `.env` at the root (template: `.env.exemplo`) and, for Kling,
the `kling` CLI logged in (`kling login`). This version runs in the ARCKHÉ AI environment; adjust the paths for another machine.

```bash
python3 -m pytest tests -q          # 14 tests, no network and no GPU
python3 motor.py premissas --n 3
```

## Roadmap

- 5-min pilot (done) → 15, 30 and 60 min with the same memory.
- Other languages through the central translator (`arckhe-traduz`) and the Spanish channel queue.
- Cast with its own LoRA so faces don't vary, even in wide shots.
- AL4/AL5 autonomy: the engine produces on its own, you verify; retries, post-change quarantine and
  a weekly improvement proposal.
- Full animation (all shots), depending on cost.

## License

MIT. The stories and characters generated here are original; the engine reproduces the narrative
structure of the genre, not an existing series.
