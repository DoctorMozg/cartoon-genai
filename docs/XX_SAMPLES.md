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

## 1. Manage Voices

Voices are used for character dialogue via ElevenLabs TTS.

```bash
# Fetch available voices from ElevenLabs and save to library/voices.yaml
uv run cartoon voice refresh

# List voices from local library
uv run cartoon voice list

# Design a new voice from text description
uv run cartoon voice design -n "Gruff Detective" -d "Deep, raspy male voice with cigarette damage and world-weary tone"
```

**Output structure:**
```
library/
└── voices.yaml    # Available voices with IDs and descriptions
```

**After voice design:**
The new voice is created in your ElevenLabs account. Copy the voice ID and add it to your group's character definition.

## 2. List Available Models

Check which Anthropic models are available for script generation.

```bash
# List all available Anthropic models
uv run cartoon models list
```

## 3. Create a Group

Groups define your universe: characters, locations, and visual style.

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

**Key fields in group.yaml:**
- `music_prompt`: Background music style for the series
- `characters[].voice_id`: ElevenLabs voice ID for character
- `characters[].voice_settings`: Voice tuning (stability, style, similarity_boost)

## 4. Create a Serial Project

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

## 5. Generate Episode Scripts

Scripts contain scene-by-scene breakdown for each episode.

```bash
# Generate episode 1 script
uv run cartoon script generate --project shadows_of_angels --episode 1

# Generate all episodes
for i in {1..6}; do
  uv run cartoon script generate --project shadows_of_angels --episode $i
done

# View generated script details
uv run cartoon script show --project shadows_of_angels --episode 1

# View narrative story (scene descriptions only)
uv run cartoon script story --project shadows_of_angels --episode 1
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

## 6. Create a Standalone Project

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

## 7. Regenerate Individual Assets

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
└── scenes/
    ├── scene_001.png
    ├── scene_002.png
    ├── scene_003.png
    └── ...
```

## 9. Generate Audio

Generate TTS dialogue for each scene.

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
├── scenes/...
└── audio/
    ├── scene_001.wav  # Dialogue audio per scene
    ├── scene_002.wav
    └── ...
```

## 10. Generate Video Clips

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
├── scenes/...
├── audio/...
└── clips/
    ├── scene_001.mp4
    ├── scene_002.mp4
    └── ...
```

## 11. Generate Background Music

Generate background music for the episode using MusicGen.

```bash
# Generate music for episode (auto-detects duration from audio)
uv run cartoon music generate --project shadows_of_angels --episode 1

# Generate with specific duration
uv run cartoon music generate --project shadows_of_angels --episode 1 --duration 180

# Standalone project
uv run cartoon music generate --project the_midnight_caller

# Preview music generation with custom prompt
uv run cartoon music preview --prompt "dark jazz noir with saxophone" --duration 30
```

**Output structure:**
```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
├── scenes/...
├── audio/...
├── clips/...
└── music.wav  # Background music for entire episode
```

## 12. Export Final Video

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
| **Setup** | `cartoon voice refresh` | `library/voices.yaml` |
| Voice List | `cartoon voice list` | Lists available voices |
| Voice Design | `cartoon voice design -n X -d Y` | Creates custom voice |
| Models | `cartoon models list` | Lists Anthropic models |
| Group | `cartoon group create --prompt X` | `library/{group}/` |
| Group Show | `cartoon group show {group}` | Displays group details |
| Group Regen | `cartoon group regenerate --group X --entity Y` | Regenerates asset |
| Serial Project | `cartoon project create --group X --prompt Y` | `output/{project}/series.yaml` |
| Standalone | `cartoon project create --group X --prompt Y --standalone --name Z` | `output/{project}/` |
| Project List | `cartoon project list` | Lists all projects |
| Project Show | `cartoon project show --project X` | Displays project details |
| **Full Episode** | `cartoon episode generate -p X -e N` | `final.mp4` |
| Duration | `cartoon episode duration -p X [-e N]` | Timing report |
| Script | `cartoon script generate --project X [--episode N]` | `script.yaml` |
| Script Show | `cartoon script show --project X [--episode N]` | Displays script |
| Script Story | `cartoon script story --project X [--episode N]` | Displays narrative |
| Scenes | `cartoon scenes generate --project X [--episode N]` | `scenes/*.png` |
| Audio | `cartoon audio generate --project X [--episode N]` | `audio/*.wav` |
| Animate | `cartoon animate generate --project X [--episode N]` | `clips/*.mp4` |
| Music | `cartoon music generate --project X [--episode N]` | `music.wav` |
| Music Preview | `cartoon music preview --prompt X --duration Y` | `preview_music.wav` |
| Export | `cartoon export run --project X [--episode N]` | `final.mp4` |

## Full Pipeline Example

```bash
# 1. Sync voices library (fetches available ElevenLabs voices)
uv run cartoon voice refresh

# Optional: Design custom voices for characters
uv run cartoon voice design -n "Gruff Detective" -d "Deep raspy male voice, world-weary, chain smoker"
uv run cartoon voice design -n "Femme Fatale" -d "Sultry female voice, mysterious, elegant with danger"

# 2. Create universe (group name comes from prompt content)
uv run cartoon group create --prompt prompts/noir_detective.txt
# Creates: library/shadows_of_manhattan/
# Edit group.yaml to set voice_id for each character

# 3. Plan series (project name comes from series title)
uv run cartoon project create --group shadows_of_manhattan --prompt prompts/noir_series.txt
# Creates: output/shadows_of_manhattan/series.yaml

# 4. Generate episode 1 (full pipeline: script → scenes → audio → animate → subtitles → music → export)
uv run cartoon episode generate -p shadows_of_manhattan -e 1

# 5. Generate all remaining episodes
for i in {2..6}; do
  echo "=== Episode $i ==="
  uv run cartoon episode generate -p shadows_of_manhattan -e $i
done
```

## Episode Pipeline Options

```bash
# Full pipeline (default: starts from script)
# Steps: script → scenes → audio → animate → subtitles → music → export
uv run cartoon episode generate -p my_project -e 1

# Resume from specific step (if earlier steps already done)
uv run cartoon episode generate -p my_project -e 1 --from scenes     # Skip script
uv run cartoon episode generate -p my_project -e 1 --from audio      # Skip script+scenes
uv run cartoon episode generate -p my_project -e 1 --from animate    # Skip to video clips
uv run cartoon episode generate -p my_project -e 1 --from subtitles  # Skip to subtitles
uv run cartoon episode generate -p my_project -e 1 --from music      # Skip to music
uv run cartoon episode generate -p my_project -e 1 --from export     # Only export

# Standalone project (no episode number)
uv run cartoon episode generate -p my_standalone_project

# Estimate episode duration (from audio if available, script timing otherwise)
uv run cartoon episode duration -p my_project -e 1
uv run cartoon episode duration -p my_standalone_project
```

## Individual Step Examples

```bash
# Run individual steps manually for more control

# Step 1: Generate script
uv run cartoon script generate --project my_project --episode 1

# Step 2: Generate scene images
uv run cartoon scenes generate --project my_project --episode 1

# Step 3: Generate dialogue audio
uv run cartoon audio generate --project my_project --episode 1

# Step 4: Animate scenes into video clips
uv run cartoon animate generate --project my_project --episode 1

# Step 5: Add subtitles to clips (overlays text on video)
# Note: Subtitles are automatically generated during the episode pipeline
# No separate CLI command needed

# Step 6: Generate background music
uv run cartoon music generate --project my_project --episode 1

# Step 7: Export final video (combines clips + music)
uv run cartoon export run --project my_project --episode 1
```
