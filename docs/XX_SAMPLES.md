# Samples — Complete Workflow Examples

## Prerequisites

```bash
# Install dependencies
uv sync

# Set up environment variables (.env file)
ANTHROPIC_API_KEY=your_key
RECRAFT_API_KEY=your_key
ELEVENLABS_API_KEY=your_key
```

## 1. Create an SFX Library

SFX libraries contain reusable sound effects that can be shared across groups.

```bash
# Create library with 45+ default effects
uv run cartoon sfx create -i zombie_sfx -n "Zombie Apocalypse SFX" -s "dark horror atmospheric"

# Create library without defaults
uv run cartoon sfx create -i noir_sfx -n "Noir Detective SFX" -s "1940s film noir" --no-defaults

# List available libraries
uv run cartoon sfx list

# Show library details
uv run cartoon sfx show -i zombie_sfx

# Add custom effect
uv run cartoon sfx add -i zombie_sfx -e bone_crack -p "bone cracking, gruesome" -s impact

# Generate all audio SFX (calls ElevenLabs API)
uv run cartoon sfx generate -i zombie_sfx

# Generate visual bubble images (calls Leonardo.AI Phoenix)
uv run cartoon sfx bubbles -i zombie_sfx

# Force regenerate (overwrite existing)
uv run cartoon sfx generate -i zombie_sfx --force
uv run cartoon sfx bubbles -i zombie_sfx --force
```

**Output structure:**
```
library/zombie_sfx/
├── sfx_library.yaml    # Library manifest with effects list
├── boom.wav            # Generated audio files
├── boom_bubble.png     # Generated bubble images
├── crash.wav
├── crash_bubble.png
├── thud.wav
├── thud_bubble.png
└── ...
```

**Default effects include:**
- **Explosion**: boom, kaboom, crash, bang, blam
- **Impact**: thud, wham, pow, smash, crunch, clink, scrape
- **Whoosh**: swoosh, whoosh, zoom
- **Scream**: aaah, nooo, growl
- **Electric**: bzzt, zap, crackle
- **Splash**: splash, splat, drip
- **Crack**: crack, snap
- **Thud**: thump, clunk, stomp
- **Creak**: creak, squeak, groan
- **Ambient**: wind, rain, thunder, rustle, whisper

## 2. Create a Group

Groups define your universe: characters, locations, visual style, and link to an SFX library.

```bash
# Create prompt file
cat > prompts/noir_detective.txt << 'EOF'
Create a noir detective universe set in 1940s Los Angeles.

Main character: A 40-year-old veteran private detective, cynical but has a heart of gold.
Wears a weathered fedora and trench coat. Chain smoker with tired eyes.

Supporting: A mysterious femme fatale with secrets. Elegant, always in
a black dress with red lipstick. Knows more than she lets on.

Villain: A corrupt police captain. Overweight, sweaty, with a menacing
smile. Uses his badge to cover his crimes.

Locations:
- Rainy city streets at night with neon signs reflecting in puddles
- A smoky jazz bar with dim lighting and dangerous clientele
- The detective's shabby office with venetian blinds and a whiskey bottle

Style: Dark and moody with high contrast like classic film noir,
but more like a comic book with advanced lighting.
EOF

# Generate the group (name/ID comes from LLM based on prompt content)
uv run cartoon group create --prompt prompts/noir_detective.txt

# List available groups
uv run cartoon group list

# View group details
uv run cartoon group show shadows_of_los_angeles
```

**Output structure:**
```
library/shadows_of_los_angeles/
├── group.yaml              # Group manifest with characters, locations, music_prompt
├── character_style.png     # Style reference for characters
├── location_style.png      # Style reference for locations/establishing shots
├── jack_malone.png         # Character images
├── vivian_cross.png
├── captain_briggs.png
├── rain_slicked_streets.png  # Location images
├── blue_moon_lounge.png
└── malone_office.png
```

**New in group.yaml:**
- `music_prompt`: Background music style for the series
- `sfx_library`: Reference to an SFX library (e.g., `zombie_sfx`)
- `locations[].ambient_prompt`: Ambient sound per location
- `characters[].voice_settings`: Per-character voice tuning (stability, style)

## 3. Create a Serial Project

Projects contain the series plan and episode scripts.

```bash
# Create series prompt
cat > prompts/noir_series.txt << 'EOF'
Plan a 6-episode noir series called "Shadows of Angels".

Central mystery: Who killed Senator Morrison, and why?

The senator was found dead in the underground tunnels. Everyone has a motive.
The detective is hired by the femme fatale to find the truth, but she's hiding
something too. The captain is actively obstructing the investigation.

Key plot beats:
- Episode 1: Detective is hired, discovers the senator is dead (not missing)
- Episode 2: Investigation leads to the jazz bar, where secrets are traded
- Episode 3: Femme fatale's connection to the captain is revealed
- Episode 4: Detective finds evidence in the tunnels, gets attacked
- Episode 5: All paths lead back to one night, years ago
- Episode 6: Final confrontation at the metro station, truth exposed

The captain is the killer - but the reason connects to all characters.
Tension should build gradually with a breather after episode 4's climax.
EOF

# Create the project (generates series.yaml with full arc)
uv run cartoon project create --group shadows_of_angels --prompt prompts/noir_series.txt

# List projects
uv run cartoon project list

# View series plan
uv run cartoon project show --project shadows_of_angels
```

**Output structure:**
```
output/shadows_of_angels/
├── project.yaml    # Project settings (voice, mix settings)
├── prompt.txt      # Copy of user prompt
└── series.yaml     # Full 6-episode arc plan
```

**project.yaml includes:**
```yaml
voice:
  stability: 0.3  # Default voice expressiveness (0-1, lower=more expressive)
  style: 0.5      # Default emotional delivery (0-1, higher=more emotional)
mix:
  scene_end_silence_ms: 800  # Pause between scenes
  sfx_volume_db: -6          # Action SFX volume
  ambient_volume_db: -12     # Location ambient volume
  music_volume_db: -18       # Background music volume
```

## 4. Generate Episode Scripts

Scripts contain scene-by-scene breakdown for each episode.

```bash
# Generate episode 1 script
uv run cartoon script generate --project shadows_of_angels --episode 1

# Generate all episodes
for i in {1..6}; do
  uv run cartoon script generate --project shadows_of_angels --episode $i
done

# View generated script
uv run cartoon script show --project shadows_of_angels --episode 1
```

**Output structure:**
```
output/shadows_of_angels/
├── project.yaml
├── series.yaml
├── 01_the_missing_senator/
│   └── script.yaml
├── 02_the_widows_tears/
│   └── script.yaml
└── ...
```

**Script features:**
- **Establishing shots**: Location-only scenes inserted before location changes
- **Dialogue rules**: Natural pauses (`...`), dramatic stops (`—`), vocalizations (`*sigh*`)
- **Visual prompt rules**: Single character focus, scene-focused when object matters

## 5. Create a Standalone Project

For one-off episodes with complete story arcs.

```bash
# Create standalone prompt
cat > prompts/noir_oneshot.txt << 'EOF'
A standalone noir episode: "The Midnight Caller"

The detective receives a mysterious phone call at midnight. A woman's voice,
trembling: "He's going to kill me. The Blue Moon. Come alone."

He goes to the jazz bar. The femme fatale is there, but claims she never called.
Someone is setting them both up. The captain arrives with his men.

A chase through the rainy streets. The detective must choose: save the woman
or catch the real killer who's been watching from the shadows.

Complete emotional arc: starts with suspicion, builds through betrayal,
ends with bitter understanding. One night. One choice. No easy answers.
EOF

# Create standalone project
uv run cartoon project create \
  --group shadows_of_angels \
  --prompt prompts/noir_oneshot.txt \
  --standalone \
  --name "The Midnight Caller"

# Generate script
uv run cartoon script generate --project the_midnight_caller

# View script
uv run cartoon script show --project the_midnight_caller
```

**Output structure:**
```
output/the_midnight_caller/
├── project.yaml
├── prompt.txt
└── script.yaml
```

## 6. Regenerate Individual Assets

Fix or improve specific images without regenerating everything.

```bash
# Regenerate a character image
uv run cartoon group regenerate --group shadows_of_angels --entity jack_malone

# Regenerate style reference (affects future generations)
uv run cartoon group regenerate --group shadows_of_angels --entity character_style

# Regenerate location style (uses character_style as base)
uv run cartoon group regenerate --group shadows_of_angels --entity location_style

# Regenerate without style reference
uv run cartoon group regenerate --group shadows_of_angels --entity jack_malone --no-style
```

## 7. Generate Audio

Generate TTS dialogue and SFX for each scene.

```bash
# Generate audio for episode
uv run cartoon audio generate --project shadows_of_angels --episode 1

# Regenerate single scene audio
uv run cartoon audio generate --project shadows_of_angels --episode 1 --scene 3

# Standalone project
uv run cartoon audio generate --project the_midnight_caller
```

**Output structure:**
```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
└── audio/
    ├── scene_001.wav           # Mixed (dialogue + sfx)
    ├── scene_001_dialogue.wav  # TTS only
    ├── scene_001_sfx.wav       # SFX only
    ├── scene_002.wav
    └── ...
```

## 8. Generate Scene Images

Generate visual frames for each scene using Recraft.

```bash
# Generate all scene images for episode
uv run cartoon scenes generate --project the_last_light --episode 1

# Regenerate single scene image
uv run cartoon scenes generate --project the_last_light --episode 1 --scene 3

# Standalone project
uv run cartoon scenes generate --project the_last_light
```

**Output structure:**
```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
├── audio/
│   └── ...
└── scenes/
    ├── scene_001.png
    ├── scene_002.png
    ├── scene_003.png
    └── ...
```

## 9. Generate Video Clips

Animate scene images into video clips using SVD-XT with RIFE interpolation.

```bash
# Generate all video clips for episode
uv run cartoon animate generate --project shadows_of_angels --episode 1

# Regenerate single scene clip
uv run cartoon animate generate --project shadows_of_angels --episode 1 --scene 3

# Standalone project
uv run cartoon animate generate --project the_midnight_caller
```

**Output structure:**
```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
├── audio/
│   └── ...
├── scenes/
│   └── ...
└── clips/
    ├── scene_001.mp4
    ├── scene_002.mp4
    └── ...
```

## 10. Export Final Video

Combine clips with audio and transitions into final video.

```bash
# Export episode to final.mp4
uv run cartoon export run --project shadows_of_angels --episode 1

# Standalone project
uv run cartoon export run --project the_midnight_caller
```

**Output structure:**
```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
├── audio/
├── scenes/
├── clips/
└── final.mp4   # Ready to upload!
```

## Quick Reference

| Stage | Command | Output |
|-------|---------|--------|
| Voices | `cartoon voice refresh` | `library/voices.yaml` |
| **SFX Library** | `cartoon sfx create -i X -n Y` | `library/{id}/sfx_library.yaml` |
| SFX Audio | `cartoon sfx generate -i X` | `library/{id}/*.wav` |
| SFX Bubbles | `cartoon sfx bubbles -i X` | `library/{id}/*_bubble.png` |
| Group | `cartoon group create --prompt X` | `library/{group}/` |
| Serial Project | `cartoon project create --group X --prompt Y` | `output/{project}/series.yaml` |
| Standalone | `cartoon project create --group X --prompt Y --standalone --name Z` | `output/{project}/` |
| **Full Episode** | `cartoon episode generate -p X -e N` | `final.mp4` |
| Duration | `cartoon episode duration -p X [-e N]` | timing report |
| Script | `cartoon script generate --project X [--episode N]` | `script.yaml` |
| Audio | `cartoon audio generate --project X [--episode N]` | `audio/*.wav` |
| Scenes | `cartoon scenes generate --project X [--episode N]` | `scenes/*.png` |
| Animate | `cartoon animate generate --project X [--episode N]` | `clips/*.mp4` |
| Export | `cartoon export run --project X [--episode N]` | `final.mp4` |

## Full Pipeline Example

```bash
# 1. Refresh voices library (fetches available ElevenLabs voices)
uv run cartoon voice refresh

# 2. Create SFX library (with 45+ default effects)
uv run cartoon sfx create -i noir_sfx -n "Noir SFX" -s "1940s film noir"
uv run cartoon sfx generate -i noir_sfx   # Audio files
uv run cartoon sfx bubbles -i noir_sfx    # Visual bubble images
# Creates: library/noir_sfx/

# 3. Create universe (group name comes from prompt content)
uv run cartoon group create --prompt prompts/noir_detective.txt
# Creates: library/shadows_of_manhattan/
# Edit group.yaml to add: sfx_library: noir_sfx

# 4. Plan series (project name comes from series title)
uv run cartoon project create --group shadows_of_manhattan --prompt prompts/noir_series.txt
# Creates: output/shadows_of_manhattan/

# 5. Generate episode 1 (full pipeline: script → audio → scenes → animate → export)
uv run cartoon episode generate -p shadows_of_manhattan -e 1

# 6. Generate all remaining episodes
for i in {2..6}; do
  echo "=== Episode $i ==="
  uv run cartoon episode generate -p shadows_of_manhattan -e $i
done
```

## Episode Pipeline Options

```bash
# Full pipeline (default: starts from script)
uv run cartoon episode generate -p my_project -e 1

# Resume from specific step (if earlier steps already done)
uv run cartoon episode generate -p my_project -e 1 --from audio    # Skip script
uv run cartoon episode generate -p my_project -e 1 --from scenes   # Skip script+audio
uv run cartoon episode generate -p my_project -e 1 --from animate  # Skip to video clips
uv run cartoon episode generate -p my_project -e 1 --from export   # Only export

# Standalone project (no episode number)
uv run cartoon episode generate -p my_standalone_project

# Estimate episode duration (from audio if available, script timing otherwise)
uv run cartoon episode duration -p my_project -e 1
uv run cartoon episode duration -p my_standalone_project
```
