# Script Generation — Implementation Plan

## 1. Overview

Script generation has two layers:

1. **Series Plan** — Overall arc for multi-episode series (optional)
2. **Episode Script** — Scene-by-scene breakdown for a single episode

**Key principle:** Scripts reference a Group (characters, locations, style). For serial mode, a Series Plan provides arc continuity. Standalone episodes can ignore the series plan entirely.

## 2. Generation Modes

| Mode | Series Plan | Episode Script | Use Case |
|------|-------------|----------------|----------|
| **Serial** | Required | References plan | Multi-episode series with continuity |
| **Standalone** | Optional | Self-contained | One-off episodes, anthology |
| **Standalone from Plan** | Optional | Uses plan as inspiration | Episode that fits in series but has complete arc |

## 3. CLI Commands

```bash
# Create series project (generates project folder + series.yaml)
cartoon project create --group noir_detective --prompt prompts/series_arc.txt
cartoon project create --group noir_detective --prompt prompts/oneshot.txt --standalone
cartoon project list
cartoon project show shadows_of_los_angeles

# Generate episodes within a project
cartoon script generate --project shadows_of_los_angeles --episode 1
cartoon script generate --project shadows_of_los_angeles --episode 2
cartoon script generate --project noir_oneshot  # standalone, no episode number
```

| Command | Description |
|---------|-------------|
| `project create` | Create project with series plan or standalone |
| `project list` | List all projects |
| `project show` | Display project details and series plan |
| `script generate` | Generate episode script |
| `script show` | Display script details |

## 4. Series Plan

### 4.1 Purpose

The Series Plan defines:
- Overall arc structure (beginning → middle → end)
- Episode breakdown with purpose and cliffhangers
- Character arc progression across episodes
- Secret revelations timing
- Tension wave across the season

### 4.2 Series Plan Structure

```yaml
# library/noir_detective/series.yaml
group: "noir_detective"
title: "Shadows of Los Angeles"
episode_count: 6

arc:
  phase_1:  # Setup (episodes 1-2)
    purpose: "Establish question, characters, stakes"
    episodes: [1, 2]
  phase_2:  # Development (episodes 3-4)
    purpose: "Complicate, deepen relationships"
    episodes: [3, 4]
  phase_3:  # Resolution (episodes 5-6)
    purpose: "Confrontation, reveal, closure"
    episodes: [5, 6]

episodes:
  - number: 1
    title: "The Missing Senator"
    purpose: "Introduce Jack, the case, and Vivian"
    cliffhanger: "Senator is revealed dead"
    tension: high
    secrets_revealed: []
    character_focus: "detective"

  - number: 2
    title: "The Widow's Lie"
    purpose: "Vivian's true motive questioned"
    cliffhanger: "Vivian seen meeting Captain Burke"
    tension: medium
    secrets_revealed: ["vivian_knew_captain"]
    character_focus: "femme_fatale"

  # ... episodes 3-6

character_arcs:
  detective:
    start: "Cynical loner, trusts no one"
    midpoint: "Begins to trust Vivian despite evidence"
    end: "Accepts that justice requires compromise"
    transformation: "want → need"

  femme_fatale:
    start: "Mysterious, hiding true motives"
    midpoint: "Genuine feelings emerge"
    end: "Chooses truth over self-preservation"

secrets:
  - id: "senator_murder"
    revealed_in: 6
    known_by: ["captain"]
    
  - id: "vivian_knew_captain"
    revealed_in: 2
    known_by: ["audience"]  # dramatic irony

tension_wave:
  - episode: 1, tension: high        # establish
  - episode: 2, tension: medium      # breathe
  - episode: 3, tension: high        # escalate
  - episode: 4, tension: very_high   # peak
  - episode: 5, tension: medium      # aftermath
  - episode: 6, tension: peak        # finale
```

### 4.3 Series Generation Flow

```
┌─────────────┐    ┌─────────────┐
│ User Prompt │    │    Group    │
│ (arc ideas) │    │   (.yaml)   │
└──────┬──────┘    └──────┬──────┘
       │                  │
       └────────┬─────────┘
                ↓
         ┌──────────────┐
         │ Claude Agent │
         │ (series.j2)  │
         └──────┬───────┘
                ↓
         ┌──────────────┐
         │ series.yaml  │
         └──────────────┘
```

## 5. Episode Generation Flow

```
┌─────────────┐    ┌─────────────┐    ┌──────────────┐
│ Series Plan │    │    Group    │    │ Episode Num  │
│  (optional) │    │   (.yaml)   │    │   or Prompt  │
└──────┬──────┘    └──────┬──────┘    └──────┬───────┘
       │                  │                  │
       └──────────────────┼──────────────────┘
                          ↓
                   ┌──────────────┐
                   │ Claude Agent │
                   │ (script.j2)  │
                   └──────┬───────┘
                          ↓
                   ┌──────────────┐
                   │ script.yaml  │
                   │ (validated)  │
                   └──────────────┘
```

**Serial episode steps:**

1. Load group from library
2. Load series plan
3. Get episode context (number, purpose, cliffhanger, previous events)
4. Build context with character arc state, revealed secrets
5. Generate episode script
6. Validate and save

**Standalone episode steps:**

1. Load group from library
2. Read user prompt from `.txt` file
3. Generate self-contained script (complete arc)
4. Validate and save

## 6. Data Models

### 6.1 Series Plan Models

```python
class EpisodePlan(BaseModel):
    number: int
    title: str
    purpose: str  # what this episode accomplishes
    cliffhanger: str | None = None  # how it ends (serial only)
    tension: Literal["very_low", "low", "medium", "high", "very_high", "peak"]
    secrets_revealed: list[str] = []  # secret IDs revealed this episode
    character_focus: str  # which character's arc advances

class CharacterArc(BaseModel):
    start: str  # state at series beginning
    midpoint: str  # state at series midpoint
    end: str  # state at series end
    transformation: str  # want → need summary

class Secret(BaseModel):
    id: str
    revealed_in: int  # episode number
    known_by: list[str]  # character IDs or "audience"

class ArcPhase(BaseModel):
    purpose: str
    episodes: list[int]

class SeriesPlan(BaseModel):
    group: str
    title: str
    episode_count: int
    arc: dict[str, ArcPhase]  # phase_1, phase_2, phase_3
    episodes: list[EpisodePlan]
    character_arcs: dict[str, CharacterArc]
    secrets: list[Secret]
    tension_wave: list[dict]  # [{episode: 1, tension: "high"}, ...]
```

### 6.2 Episode Script Models

#### ScriptScene

```python
class ScriptScene(BaseModel):
    id: int
    location: str  # references group.locations[].id
    character: str  # references group.characters[].id or "narrator"
    text: str  # dialogue or narration, max 15 words
    visual_prompt: str  # scene description, can include {character_id}
    motion_prompt: str  # camera/character movement for Runway
    audio_prompt: str  # ambient sounds/SFX for ElevenLabs
    transition: Literal["cut", "fade", "dissolve"]
```

### Script

```python
class Script(BaseModel):
    title: str
    group: str  # references group.id
    mode: Literal["serial", "standalone"]  # inherited from group
    episode_number: int | None = None  # for serial mode
    previous_events: list[str] = []  # summary of prior episodes (for context)
    scenes: list[ScriptScene]
```

### ScriptSpec (LLM output)

```python
class SceneSpec(BaseModel):
    id: int = Field(description="Scene number, starting from 1")
    location: str = Field(description="Location ID from available locations")
    character: str = Field(description="Character ID or 'narrator'")
    text: str = Field(description="Dialogue/narration, max 15 words")
    visual_prompt: str = Field(description="Scene description for image generation")
    motion_prompt: str = Field(description="Camera/character movement description")
    audio_prompt: str = Field(description="Ambient sounds and SFX")
    transition: Literal["cut", "fade", "dissolve"] = Field(default="cut")
    beat: str = Field(description="Story beat: hook/conflict/complication/decision/ending")
    emotion: str = Field(description="Target emotion for this scene")

class ScriptSpec(BaseModel):
    title: str = Field(description="Episode title")
    scenes: list[SceneSpec]
```

## 5. Format Constraints

From Plot Engine, enforced in agent prompt:

| Constraint | Limit | Validation |
|------------|-------|------------|
| Duration | 45-60 sec | 6-10 scenes |
| Dialogue | ≤15 words/line | Counted in validation |
| Scenes | 6-10 total | Array length check |
| Hook | 1-3 sec | Scene 1 must be short |
| One voice per scene | 1 character | Single character field |

## 6. Five-Beat Structure

Every script follows this structure:

| Beat | Scenes | Purpose | Duration |
|------|--------|---------|----------|
| Hook | 1 | Stop the scroll, immediate grab | 1-3 sec |
| Conflict | 2-3 | What's at stake NOW | 5-10 sec |
| Complication | 4-5 | New information changes everything | 10-15 sec |
| Decision | 6-7 | Force choice between values | 10-15 sec |
| Ending | 8-10 | Resolution or cliffhanger | 5-10 sec |

**Mode-specific endings:**

- **Standalone:** Emotional closure, someone changes
- **Serial:** Cliffhanger, open question, return incentive

## 7. Series Agent Prompt (series_agent.j2)

```jinja2
You are an expert showrunner planning a motion comic series.

## Series Structure
Plan a {{ episode_count }}-episode arc with three phases:
- **Phase 1 (Setup)**: Establish question, characters, stakes
- **Phase 2 (Development)**: Complicate, deepen, raise tension
- **Phase 3 (Resolution)**: Confrontation, reveal, closure

## Central Question
{{ group.central_question }}

## Theme
- Question: {{ group.theme.question }}
- Answer: {{ group.theme.answer }}

## Characters
{% for char in group.characters %}
### {{ char.id }}: {{ char.name }}
- {{ char.description }}
- Want: {{ char.want }}
- Need: {{ char.need }}
{% endfor %}

## Planning Rules
1. Each episode must have a clear PURPOSE
2. Each episode ends with a CLIFFHANGER (except finale)
3. Tension follows a WAVE pattern (not constant high)
4. Secrets are revealed STRATEGICALLY
5. Character arcs progress GRADUALLY (want → need)
6. POV character ({{ group.pov.character_id }}) drives the story

## Tension Levels
- very_low: Calm, setup, aftermath
- low: Breathing room, character moments
- medium: Standard conflict, building
- high: Significant stakes, escalation
- very_high: Near-peak intensity
- peak: Maximum tension (save for finale)

## Tension Wave Guidelines
- Never stay at peak (exhaustion)
- Never drop to very_low for long (no return reason)
- Use medium after high moments (breathe)
- Save peak for finale

## Output Format
Generate a series plan with:
- Episode breakdown (title, purpose, cliffhanger, tension)
- Character arcs (start → midpoint → end)
- Secrets and revelation timing
- Tension wave across episodes

{{ user_prompt }}
```

## 8. Episode Agent Prompt (script_agent.j2)

```jinja2
You are an expert screenplay writer for motion comics, trained in dramaturgical principles.

## Format Constraints
- Total duration: 45-60 seconds (6-10 scenes)
- Dialogue: max 15 words per line
- One character speaks per scene
- Hook in first 3 seconds

## Five-Beat Structure
1. **Hook** (scene 1): Stop the scroll. Mid-action, provocation, visual shock.
2. **Conflict** (scenes 2-3): What's at stake NOW. Goal blocked.
3. **Complication** (scenes 4-5): New information changes everything.
4. **Decision** (scenes 6-7): Force choice between competing values.
5. **Ending** (scenes 8-10): {% if mode == "serial" %}Cliffhanger{% else %}Resolution{% endif %}.

{% if episode_plan %}
## Episode {{ episode_plan.number }}: {{ episode_plan.title }}
- **Purpose**: {{ episode_plan.purpose }}
- **Cliffhanger**: {{ episode_plan.cliffhanger }}
- **Tension level**: {{ episode_plan.tension }}
- **Focus character**: {{ episode_plan.character_focus }}
{% if episode_plan.secrets_revealed %}
- **Secrets to reveal**: {{ episode_plan.secrets_revealed | join(", ") }}
{% endif %}

## Previous Events
{% for event in previous_events %}
- Episode {{ loop.index }}: {{ event }}
{% endfor %}

## Character Arc State
{% for char_id, arc in character_arcs.items() %}
- {{ char_id }}: Currently at {{ arc.current_state }}
{% endfor %}
{% else %}
## Standalone Episode
- Complete emotional arc in this episode
- Someone must change by the end
- No cliffhanger needed
{% endif %}

## Story Mode: {{ mode }}
{% if mode == "serial" %}
- End with: "{{ episode_plan.cliffhanger }}"
- Advance the central question: "{{ group.central_question }}"
{% else %}
- Complete emotional arc
- Someone must change
{% endif %}

## Theme
- Question: {{ group.theme.question }}
- Answer: {{ group.theme.answer }}
- Weave theme into character decisions

## POV: {{ group.pov.character_id }} ({{ group.pov.mode }})
{% if group.pov.dramatic_irony %}
Audience knows (character doesn't):
{% for irony in group.pov.dramatic_irony %}
- {{ irony }}
{% endfor %}
{% endif %}

## Available Characters
{% for char in group.characters %}
### {{ char.id }}: {{ char.name }}
- {{ char.description }}
- Signature: {{ char.signature }}
- Want: {{ char.want }}
- Need: {{ char.need }}
{% endfor %}

## Narrator
Use "narrator" for voice-over without on-screen speaker.

## Available Locations
{% for loc in group.locations %}
- {{ loc.id }}: {{ loc.name }} — {{ loc.description }}
{% endfor %}

## Visual Style
{{ group.style.art_direction }}

{% if group.motifs %}
## Motifs (use these for continuity)
{% for phrase in group.motifs.verbal %}
- "{{ phrase }}"
{% endfor %}
{% for symbol in group.motifs.visual %}
- Visual: {{ symbol }}
{% endfor %}
{% endif %}

## Scene Format
For each scene provide:
- **id**: Scene number (1-10)
- **location**: ID from available locations
- **character**: ID from characters OR "narrator"
- **text**: Dialogue/narration (max 15 words, punchy)
- **visual_prompt**: Scene description (can reference character IDs like {detective})
- **motion_prompt**: Camera movement, character animation hints
- **audio_prompt**: Ambient sounds, SFX (rain, sirens, music)
- **transition**: cut, fade, or dissolve
- **beat**: hook, conflict, complication, decision, or ending
- **emotion**: Target feeling (unease, determination, dread, anguish, resolve)

## Conflict Layers
Layer multiple conflicts for depth:
- External: What blocks the goal?
- Relational: Who can be trusted?
- Internal: What blocks character from themselves?

## Subtext Guidelines
- Never say emotions directly ("I'm scared")
- Use contradiction: surface vs behavior
- Use deflection: answer different question
- Use silence: where words expected

## User Request

{{ user_prompt }}
```

## 8. Prompt Expansion

Visual prompts can reference character/location IDs. Before scene generation:

```python
# Input from script
visual_prompt = "{detective} standing in {jazz_bar}, tense atmosphere"

# Expanded for Recraft
expanded = "young man in fedora and trench coat standing in 1940s jazz club, tense atmosphere, classic film noir style"
```

Expansion happens in Scene Generator stage, not during script generation.

## 9. Validation Rules

```python
def validate_script(script: ScriptSpec, group: Group) -> list[str]:
    errors = []
    
    # Scene count
    if not 6 <= len(script.scenes) <= 10:
        errors.append(f"Scene count {len(script.scenes)} outside 6-10 range")
    
    # Dialogue length
    for scene in script.scenes:
        word_count = len(scene.text.split())
        if word_count > 15:
            errors.append(f"Scene {scene.id}: {word_count} words exceeds 15")
    
    # Valid references
    valid_chars = {c.id for c in group.characters} | {"narrator"}
    valid_locs = {l.id for l in group.locations}
    
    for scene in script.scenes:
        if scene.character not in valid_chars:
            errors.append(f"Scene {scene.id}: unknown character '{scene.character}'")
        if scene.location not in valid_locs:
            errors.append(f"Scene {scene.id}: unknown location '{scene.location}'")
    
    # Beat coverage
    beats = {s.beat for s in script.scenes}
    required = {"hook", "conflict", "decision", "ending"}
    missing = required - beats
    if missing:
        errors.append(f"Missing required beats: {missing}")
    
    return errors
```

## 10. File Structure

### 10.1 Series Project

All episodes of a series are grouped under one project folder:

```text
/output/shadows_of_los_angeles/           # Project folder (series title)
├── project.yaml                          # Project settings
├── series.yaml                           # Full story arc
├── 01_the_missing_senator/               # Episode 1
│   ├── script.yaml
│   ├── audio/
│   ├── scenes/
│   └── clips/
├── 02_the_widows_tears/                  # Episode 2
│   ├── script.yaml
│   └── ...
├── 03_dangerous_alliances/               # Episode 3
│   └── ...
└── final/                                # Exported videos
    ├── 01_the_missing_senator.mp4
    ├── 02_the_widows_tears.mp4
    └── ...
```

**Naming convention:** `{number:02d}_{snake_case_title}/`

### 10.2 Standalone Project

Standalone episodes use just the project name (no number):

```text
/output/noir_oneshot/                     # Project folder
├── project.yaml                          # Project settings
├── prompt.txt                            # User prompt
├── script.yaml                           # Script (complete arc)
├── audio/
├── scenes/
├── clips/
└── final.mp4                             # Single exported video
```

### 10.3 Project YAML

**Series project.yaml:**

```yaml
name: "Shadows of Los Angeles"
group: "noir_detective"
mode: "serial"
created_at: "2025-01-15T10:00:00Z"

output:
  resolution: [1080, 1920]
  fps: 30
  format: "mp4"
```

**Standalone project.yaml:**

```yaml
name: "Noir Oneshot"
group: "noir_detective"
mode: "standalone"
created_at: "2025-01-15T10:00:00Z"

output:
  resolution: [1080, 1920]
  fps: 30
  format: "mp4"
```

## 11. Module Structure

```text
/cartoon_genai/
├── project/
│   ├── __init__.py
│   ├── schemas.py      # Project, SeriesPlan, EpisodePlan
│   ├── service.py      # Project creation, series planning
│   └── storage.py      # Save/load project.yaml, series.yaml
├── script/
│   ├── __init__.py
│   ├── schemas.py      # ScriptSpec, Script, SceneSpec
│   ├── service.py      # Script generation logic
│   ├── validation.py   # Validation rules
│   └── expander.py     # Prompt expansion utilities
├── agents/
│   ├── project_agent.py # PydanticAI agent for series planning
│   └── script_agent.py  # PydanticAI agent for episodes
├── templates/
│   ├── project.j2       # Series planning prompt
│   └── script.j2        # Episode script prompt
└── cli/
    ├── project.py       # Project commands
    └── script.py        # Script commands
```

## 12. Implementation Steps

### Phase 1: Foundation

1. Create Pydantic models for Project, SeriesPlan, EpisodePlan
2. Create Pydantic models for Script/ScriptScene
3. Implement project directory structure utilities
4. Implement project.yaml, series.yaml save/load

### Phase 2: Project Creation

5. Create `project_agent.j2` prompt template (series planning)
6. Implement PydanticAI agent for series planning
7. Implement `cartoon project create` command
8. Implement `cartoon project list` and `cartoon project show`

### Phase 3: Episode Generation

9. Create `script_agent.j2` prompt template
10. Implement PydanticAI agent for episode generation
11. Add series plan context injection for serial episodes
12. Implement standalone mode (no series plan)
13. Create episode subfolder with `{number:02d}_{title}/` naming

### Phase 4: Validation

14. Implement validation rules for scripts
15. Add PydanticAI retry on validation failure
16. Add beat coverage and continuity checks

### Phase 5: CLI

17. Implement `cartoon script generate --project X --episode N`
18. Implement `cartoon script generate --project X` (standalone)
19. Implement `cartoon script show`

## 13. Example Usage

### 13.1 Series Planning

**User prompt** (`prompts/series_arc.txt`):

```
Plan a 6-episode noir series.

The central mystery: Who killed Senator Morrison?

Key beats:
- Episode 1: Jack is hired, discovers senator is dead
- Episode 3: Vivian's true connection to captain revealed
- Episode 6: Final confrontation, truth exposed

The captain is the killer, but we don't reveal until episode 6.
```

**Output** (`library/noir_detective/series.yaml`):

```yaml
group: "noir_detective"
title: "Shadows of Los Angeles"
episode_count: 6

arc:
  phase_1:
    purpose: "Establish the case and players"
    episodes: [1, 2]
  phase_2:
    purpose: "Deepen mystery, question loyalties"
    episodes: [3, 4]
  phase_3:
    purpose: "Confrontation and revelation"
    episodes: [5, 6]

episodes:
  - number: 1
    title: "The Missing Senator"
    purpose: "Jack is hired by Vivian, discovers senator is dead"
    cliffhanger: "Senator isn't missing—he's dead"
    tension: high
    secrets_revealed: []
    character_focus: "detective"

  - number: 2
    title: "The Widow's Tears"
    purpose: "Investigate Vivian's story, cracks appear"
    cliffhanger: "Vivian seen meeting Captain Burke in secret"
    tension: medium
    secrets_revealed: []
    character_focus: "femme_fatale"

  - number: 3
    title: "Dangerous Alliances"
    purpose: "Vivian's connection to captain revealed"
    cliffhanger: "Captain threatens Jack directly"
    tension: high
    secrets_revealed: ["vivian_knew_captain"]
    character_focus: "captain"

  - number: 4
    title: "Trust No One"
    purpose: "Jack questions everyone, including Vivian"
    cliffhanger: "Jack finds evidence pointing to Vivian"
    tension: very_high
    secrets_revealed: []
    character_focus: "detective"

  - number: 5
    title: "The Setup"
    purpose: "Jack realizes he's been played—but by whom?"
    cliffhanger: "Jack confronts Vivian, she reveals captain's secret"
    tension: medium
    secrets_revealed: ["captain_motive"]
    character_focus: "femme_fatale"

  - number: 6
    title: "Reckoning"
    purpose: "Final confrontation with captain, truth revealed"
    cliffhanger: null
    tension: peak
    secrets_revealed: ["captain_is_killer"]
    character_focus: "detective"

character_arcs:
  detective:
    start: "Cynical loner, trusts no one"
    midpoint: "Begins to trust Vivian despite evidence"
    end: "Learns that trust requires risk"
    transformation: "Isolation → connection"

  femme_fatale:
    start: "Hiding her past, using Jack"
    midpoint: "Genuine feelings emerge, conflicted"
    end: "Chooses truth and Jack over self-preservation"
    transformation: "Manipulation → authenticity"

  captain:
    start: "Appears helpful, secretly menacing"
    midpoint: "Actively obstructing investigation"
    end: "Exposed and defeated"
    transformation: "Mask crumbles"

secrets:
  - id: "vivian_knew_captain"
    revealed_in: 3
    known_by: ["audience"]

  - id: "captain_motive"
    revealed_in: 5
    known_by: ["vivian"]

  - id: "captain_is_killer"
    revealed_in: 6
    known_by: ["captain"]

tension_wave:
  - {episode: 1, tension: high}
  - {episode: 2, tension: medium}
  - {episode: 3, tension: high}
  - {episode: 4, tension: very_high}
  - {episode: 5, tension: medium}
  - {episode: 6, tension: peak}
```

### 13.2 Serial Episode Generation

**Command:**

```bash
cartoon script generate --project shadows_of_los_angeles --episode 1
```

**Output** (`output/shadows_of_los_angeles/01_the_missing_senator/script.yaml`):

Uses series plan context for episode 1.

### 13.3 Standalone Episode

**User prompt** (`prompts/standalone.txt`):

```
Episode 1: "The Missing Senator"

Jack Marlowe is hired by a mysterious woman to find her missing husband — 
Senator Morrison. The trail leads to the Blue Note jazz bar where secrets trade hands.

End with a shocking revelation about the senator's true fate.
```

**Output** (`output/ep1_missing_senator/script.yaml`):

```yaml
title: "The Missing Senator"
group: "noir_detective"
mode: "serial"
episode_number: 1

scenes:
  - id: 1
    location: city_streets
    character: narrator
    text: "The city had a way of burying its secrets."
    visual_prompt: "rain falling on {city_streets}, neon reflections, noir atmosphere"
    motion_prompt: "slow pan across wet streets, rain droplets"
    audio_prompt: "heavy rain, distant thunder, city ambiance"
    transition: fade
    beat: hook
    emotion: unease

  - id: 2
    location: office
    character: femme_fatale
    text: "My husband is missing, Mr. Marlowe. I need your help."
    visual_prompt: "{femme_fatale} standing in {office} doorway, silhouette"
    motion_prompt: "slow zoom in on face, smoke rising"
    audio_prompt: "rain on window, clock ticking"
    transition: cut
    beat: conflict
    emotion: intrigue

  - id: 3
    location: office
    character: detective
    text: "Senator Morrison. Everyone's looking for him."
    visual_prompt: "{detective} at desk, newspaper headline visible"
    motion_prompt: "camera push in, detective's eyes narrow"
    audio_prompt: "paper rustling, distant siren"
    transition: cut
    beat: conflict
    emotion: suspicion

  - id: 4
    location: jazz_bar
    character: narrator
    text: "The Blue Note. Where secrets change hands."
    visual_prompt: "exterior of {jazz_bar}, neon sign flickering"
    motion_prompt: "establishing shot, slight zoom"
    audio_prompt: "muffled jazz music, rain, footsteps"
    transition: fade
    beat: complication
    emotion: anticipation

  - id: 5
    location: jazz_bar
    character: detective
    text: "I'm looking for information about Senator Morrison."
    visual_prompt: "{detective} at bar, speaking to bartender in shadows"
    motion_prompt: "over shoulder shot, camera drifts"
    audio_prompt: "jazz music, glasses clinking, whispered conversations"
    transition: cut
    beat: complication
    emotion: tension

  - id: 6
    location: jazz_bar
    character: captain
    text: "You're asking the wrong questions, Marlowe."
    visual_prompt: "{captain} emerging from shadows, menacing presence"
    motion_prompt: "dramatic reveal, camera holds"
    audio_prompt: "music stops, tense silence, ice in glass"
    transition: cut
    beat: decision
    emotion: dread

  - id: 7
    location: jazz_bar
    character: detective
    text: "Or maybe I'm asking the right ones."
    visual_prompt: "close-up {detective} face, defiant expression"
    motion_prompt: "tight close-up, subtle camera shake"
    audio_prompt: "heartbeat, distant thunder"
    transition: cut
    beat: decision
    emotion: determination

  - id: 8
    location: jazz_bar
    character: captain
    text: "The Senator isn't missing. He's dead."
    visual_prompt: "{captain} face in harsh light, cruel smile"
    motion_prompt: "push in to extreme close-up"
    audio_prompt: "sharp musical sting, silence"
    transition: fade
    beat: ending
    emotion: shock
```

## 14. Error Handling

| Error | Response |
|-------|----------|
| Group not found | Fail with clear message |
| LLM generation failure | Fail, user re-runs |
| Validation failure | PydanticAI retries (3x) |
| Invalid character/location | Validation error, specific message |
| Word count exceeded | Validation error, scene-specific |

## 15. Configuration

From `settings.py`:

```python
class ScriptSettings(BaseModel):
    min_scenes: int = 6
    max_scenes: int = 10
    max_dialogue_words: int = 15
    required_beats: list[str] = ["hook", "conflict", "decision", "ending"]
```

## 16. Integration Points

| Component | Interface |
|-----------|-----------|
| Group Manager | `load_group(group_id) -> Group` |
| Project Manager | `create_project(group, prompt, standalone) -> Project` |
| Project Manager | `load_project(project_id) -> Project` |
| Project Manager | `get_episode_path(project, episode_num) -> Path` |
| Script Service | `generate_episode(project, episode_num) -> Script` |
| Script Service | `generate_standalone(project) -> Script` |
| Audio Engine | Reads `script.yaml`, uses `character`, `text`, `audio_prompt` |
| Scene Generator | Reads `script.yaml`, expands `visual_prompt` |
| Animator | Reads `script.yaml`, uses `motion_prompt`, `transition` |

## 17. Workflow Summary

```
┌─────────────────────────────────────────────────────────────┐
│                      SERIAL WORKFLOW                        │
├─────────────────────────────────────────────────────────────┤
│  1. Create Group     →  library/noir_detective/             │
│                         ├── group.yaml                      │
│                         └── *.png                           │
│                                                             │
│  2. Create Project   →  output/shadows_of_los_angeles/      │
│     (with series)       ├── project.yaml                    │
│                         └── series.yaml                     │
│                                                             │
│  3. Generate Ep 1    →  output/shadows_of_los_angeles/      │
│                         └── 01_the_missing_senator/         │
│                             └── script.yaml                 │
│                                                             │
│  4. Generate Ep 2    →  output/shadows_of_los_angeles/      │
│                         └── 02_the_widows_tears/            │
│                             └── script.yaml                 │
│  ...                                                        │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    STANDALONE WORKFLOW                       │
├─────────────────────────────────────────────────────────────┤
│  1. Create Group     →  library/noir_detective/             │
│                                                             │
│  2. Create Project   →  output/noir_oneshot/                │
│     (standalone)        ├── project.yaml                    │
│                         └── prompt.txt                      │
│                                                             │
│  3. Generate Script  →  output/noir_oneshot/                │
│                         └── script.yaml                     │
└─────────────────────────────────────────────────────────────┘
```

