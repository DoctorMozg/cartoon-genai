<p align="center">
  <img src="props/neon-sheep-stories.png" alt="Neon Sheep Stories" width="100%">
</p>

# Neon Sheep Stories

<p align="center">
  <a href="https://github.com/DoctorMozg/cartoon-genai/releases"><img src="https://img.shields.io/github/v/release/DoctorMozg/cartoon-genai?sort=semver&amp;logo=github&amp;label=release&amp;style=flat" alt="GitHub release" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.13%2B-1D5EAA?style=flat&amp;logo=python" alt="Python: 3.13+" /></a>
  <a href="#architecture"><img src="https://img.shields.io/badge/video-9%3A16-6445A3?style=flat" alt="video: 9:16" /></a>
  <a href="#highlights"><img src="https://img.shields.io/badge/Local%20visuals-126B67?style=flat" alt="Local image + video" /></a>
  <a href="https://www.youtube.com/@NeonSheepStories"><img src="https://img.shields.io/badge/Watch-A92D3B?style=flat&amp;logo=youtube" alt="Watch examples" /></a>
  <a href="#license"><img src="https://img.shields.io/badge/license-MIT-1D5EAA?style=flat" alt="Code license: MIT" /></a>
</p>

Examples of generated content can be seen here: [Neon Sheep Stories](https://www.youtube.com/@NeonSheepStories)

> A research project exploring whether a single-workstation AI pipeline, orchestrated by Claude, can produce short-form animated stories that are actually *interesting* to watch.

`cartoon-genai` takes a single-paragraph creative prompt and returns a finished 9:16 "motion comic" video — roughly 50–90 seconds long, in the shape you'd publish to TikTok, Reels, or Shorts. The narrative is written by Claude; characters, scenes, and style references are generated locally with FLUX.1 and kept consistent via IP-Adapter; shots are animated with Wan2.2 image-to-video; dialogue is voiced by ElevenLabs; music is scored by MusicGen; the final cut is assembled with FFmpeg.

This is not a product. It is an experiment log that happens to be runnable code.

## Highlights

- **Claude-driven storytelling** — narrative planning, character bibles, scripts, shot descriptions, and revisions all pass through the Claude 4.5 family via `pydantic-ai`.
- **Local image + video generation** — FLUX.1 [dev] for frames, Wan2.2 I2V for motion. No cloud image/video APIs required once weights are cached.
- **Character & style consistency** — InstantX IP-Adapter with SigLIP conditioning keeps the same faces and aesthetic across a whole episode.
- **Voice and music** — ElevenLabs v3 for dialogue and sound effects; MusicGen for background score.
- **Finishing pass** — EDSR 4× upscaling and RIFE frame interpolation before FFmpeg export.
- **Reusable "groups"** — characters, locations, and visual style are self-contained assets you can reuse across many episodes.

<p align="center">
  <img src="assets/gifs/universe.gif" alt="cartoon group create reads a prompt, writes the story bible, draws the mood, character and location style references, then draws and checks every character and location image so later episodes reuse them" width="100%">
</p>

## Architecture

<p align="center">
  <img src="assets/gifs/episode.gif" alt="cartoon episode generate runs script, scenes, audio, animate, subtitles, music and export in one command, and each step writes its artifact on the way to the final 9:16 video" width="100%">
</p>

```mermaid
flowchart TD
    P[Prompt]
    G[Group<br/>Claude + FLUX.1 + IP-Adapter]
    PR[Project]
    S[Script<br/>Claude]
    SC[Scenes<br/>FLUX.1 + IP-Adapter]
    A[Audio<br/>ElevenLabs v3]
    AN[Animate<br/>Wan2.2 I2V]
    SB[Subtitles]
    M[Music<br/>MusicGen]
    EX[Export<br/>EDSR 4x + RIFE + FFmpeg]
    V[9:16 Video]

    P --> G --> PR --> S --> SC --> A --> AN --> SB --> M --> EX --> V
```

Each stage writes its artifacts and metadata to disk, so any stage can be re-run in isolation. `cartoon episode generate --from <stage>` resumes the pipeline from wherever you left off.

<p align="center">
  <img src="assets/gifs/script.gif" alt="cartoon script generate drafts the scenes with beats, the lorekeeper checks them against the story bible, the critic asks for a pacing score of 8 or more, and the accepted script is saved to script.yaml" width="100%">
</p>

<p align="center">
  <img src="assets/gifs/scenes.gif" alt="cartoon scenes generate makes a title card, then the cameraman agent picks a shot and references for each scene and FLUX.1 with IP-Adapter draws it as an 832×1472 frame that Claude checks" width="100%">
</p>

## Requirements

- **Python 3.13** and [`uv`](https://docs.astral.sh/uv/)
- **FFmpeg** on `PATH`
- **CUDA GPU** strongly recommended — the full FLUX.1 + Wan2.2 stack is happiest with ≥24 GB of VRAM
- **API keys** for [Anthropic](https://www.anthropic.com/) and [ElevenLabs](https://elevenlabs.io/)
- **HuggingFace account** — FLUX.1 [dev] is gated; other models may require acceptance of upstream licenses

## Quickstart

```bash
# 1. install
uv sync

# 2. configure
cp .env.example .env
# fill in ANTHROPIC_API_KEY and ELEVENLABS_API_KEY

# 3. create a reusable "group" (characters, locations, art style)
uv run cartoon group create --prompt prompts/noir_detective.txt

# 4. generate an episode end to end
uv run cartoon project create --group noir_detective --prompt prompts/noir_oneshot.txt
uv run cartoon episode generate --project <project_name>
```

The final `.mp4` lands under `./output/<project_name>/`.

<p align="center">
  <img src="assets/gifs/audio.gif" alt="cartoon audio generate voices each character with its own ElevenLabs voice and adds sound effects, the audio sets each scene's length, and cartoon music generate adds ambience per location and a MusicGen bed" width="100%">
</p>

## CLI

Top-level subcommands (see `uv run cartoon <cmd> --help` for details):

| Command    | Purpose                                                          |
| ---------- | ---------------------------------------------------------------- |
| `group`    | Create, list, show, or regenerate character/location/style groups |
| `project`  | Create, list, or inspect projects (episodes) attached to a group |
| `script`   | Generate or inspect the scene-by-scene script                    |
| `scenes`   | Render scene keyframes with FLUX.1 + IP-Adapter                  |
| `audio`    | Synthesize dialogue and sound effects with ElevenLabs            |
| `voice`    | Manage the cached ElevenLabs voice catalogue                     |
| `animate`  | Animate scene keyframes with Wan2.2 image-to-video               |
| `music`    | Generate or preview a MusicGen background track                  |
| `export`   | Upscale, interpolate, and assemble the final 9:16 `.mp4`         |
| `episode`  | Run the full pipeline (`--from <stage>` to resume)               |
| `models`   | List available Anthropic Claude models                           |

## Repository layout

```
cartoon_genai/
├── agents/       # pydantic-ai agents (script, critic, cameraman, ...)
├── cli/          # Typer subcommands, one module per top-level command
├── flux/         # vendored FLUX.1 + IP-Adapter pipeline (Apache-2.0, see NOTICE)
├── diffusion/    # shared diffusion helpers and upscaling
├── animate/      # Wan2.2 image-to-video driver
├── audio/        # ElevenLabs TTS + SFX + mixing
├── scenes/       # scene image generation
├── script/       # script IO and structure
├── music/        # MusicGen integration
├── subtitles/    # subtitle rendering
├── export/       # EDSR upscale, RIFE interpolation, FFmpeg assembly
├── project/      # project and episode state
├── groups/       # character / location / style "group" state
├── cameraman/    # shot framing utilities
├── templates/    # Jinja2 prompt templates for each agent
├── fonts/        # font-loading helpers
└── commons/      # shared utilities
prompts/          # example creative prompts
props/            # banner image, avatar (add your own fonts here — see below)
```

## Fonts

The caption and sound-effect typography uses **Komika** (by Vigilante Typeface) and **Bangers** (by Vernon Adams, OFL). These fonts are **not bundled** with this repository — please obtain them yourself:

- Komika family — available from [dafont.com](https://www.dafont.com/komika.font)
- Bangers — available from [Google Fonts](https://fonts.google.com/specimen/Bangers)

Drop the `.ttf` (or `.otf`) files into `props/` (or wherever your local font config points) before running the subtitle and SFX stages. `.gitignore` already excludes font files in `props/` so you won't accidentally commit them.

## Status & contributions

This is a personal research project and evolves in bursts. Issues are welcome as conversation starters; pull requests are considered case-by-case.

## Acknowledgements

Standing on the shoulders of some remarkable work:

- **Anthropic** — Claude, the narrative brain of the pipeline.
- **Black Forest Labs** and the **HuggingFace `diffusers`** team — FLUX.1 and the pipeline foundation.
- **InstantX** — IP-Adapter for FLUX, which makes character consistency possible.
- **Disty0** — the SDNQ-quantized Wan2.2 I2V weights that make local video generation tractable.
- **ElevenLabs** — voice synthesis.
- **Meta AI** — MusicGen.
- **RIFE** and **EDSR** authors — frame interpolation and super-resolution.

See [`NOTICE`](NOTICE) for full third-party attribution.

## License

[MIT](LICENSE) © 2026 Stanislav Gonorovskii. Files vendored in `cartoon_genai/flux/` stay under [Apache-2.0](cartoon_genai/flux/LICENSE).

Model weights loaded at runtime carry their own licenses — in particular, FLUX.1 [dev] and MusicGen are released under non-commercial terms. You are responsible for reviewing and complying with each model's license for your use case.
