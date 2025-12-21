# Issues & Improvement Plan

## 1. Scene Pacing - Too Fast Transitions

**Problem:** Scenes switch too quickly; no breathing room between phrases.

**Solution:** Add configurable silence padding at the end of each scene audio.

### Project Settings

Add these to `Project` schema and `project.yaml`:

```python
class ProjectSettings(BaseModel):
    scene_end_silence_ms: int = Field(default=800, description="Silence after each scene")
    sfx_volume_db: int = Field(default=-6, description="SFX volume relative to dialogue")
    ambient_volume_db: int = Field(default=-12, description="Ambient loop volume")
    runway_duration_buffer: int = Field(default=5, description="Extra seconds for video")
    voice_stability: float = Field(default=0.3, description="Lower = more expressive")
    voice_style: float = Field(default=0.5, description="Higher = more emotional")
```

### Constants to Move to Project Settings

| Current Location | Constant | New Location |
|------------------|----------|--------------|
| `audio/constants.py` | `SFX_VOLUME_DB` | `project.settings.sfx_volume_db` |
| `audio/constants.py` | `FADE_IN_MS`, `FADE_OUT_MS` | Keep as defaults, add overrides |
| `animate/constants.py` | `DURATION_*` | `project.settings.runway_duration_buffer` |
| `export/constants.py` | `TRANSITION_DURATION` | `project.settings.transition_duration` |

### Implementation

Modify `generate_scene_audio()` to append silence:

```python
silence = AudioSegment.silent(duration=project.settings.scene_end_silence_ms)
final_audio = mixed_audio + silence
```

---

## 2. Environment Establishing Shots

**Problem:** No transition scenes showing locations before dialogue.

**Solution:** Handle at script generation level via LLM prompt guidance.

### Script Template Update (`script.j2`)

Add to scene structure rules:

```
ESTABLISHING SHOTS:
- When moving to a NEW location, ALWAYS insert an establishing shot BEFORE dialogue
- Establishing shots use `character: narrator` and `establishing_shot: true`
- Visual prompt shows ONLY the location - NO character references
- Narrator text sets atmosphere: mood, time of day, weather, sounds
- Keep establishing shots short (1-2 sentences)

EXAMPLE - Location change with establishing shot:

- id: 5
  location: waterfront_warehouse
  character: narrator
  establishing_shot: true
  text: "The docks stretched silent under a blood-red sunset. Somewhere, a foghorn moaned."
  visual_prompt: "Abandoned warehouse silhouettes against crimson sky, fog rolling off dark water"
  audio_prompt: "Distant foghorn, water lapping against wooden pilings"
  
- id: 6
  location: waterfront_warehouse
  character: jack_malone
  establishing_shot: false
  text: "This is where they found the body."
  ...
```

### Schema Update

```python
class ScriptScene(BaseModel):
    establishing_shot: bool = Field(
        default=False,
        description="True for location-only scenes with narrator, no character"
    )
```

---

## 3. Background Audio / Ambient Sounds

**Problem:** Per-scene SFX is choppy; locations should have consistent ambient audio.

**Solutions:**

### A. Location-Based Ambient Audio

Add ambient sound field to `Location` schema:

```python
class Location(BaseModel):
    ambient_prompt: str = Field(
        description="Background ambient sound, e.g. 'rain on windows, distant traffic'"
    )
```

Generate long ambient tracks per location (20-30 seconds) once, then loop/crossfade:

```python
def generate_location_ambient(location: Location, duration_seconds: float = 25.0) -> Path:
    client = get_elevenlabs_client()
    ambient_bytes = client.generate_sfx(
        prompt=location.ambient_prompt,
        duration_seconds=duration_seconds,
    )
    # Save to library/{group}/audio/{location_id}_ambient.wav
```

### B. Three-Layer Audio Mix

For each scene, mix three layers:

1. **Dialogue** - character speech
2. **Ambient** - location ambient loop (lower volume, continuous)
3. **Action SFX** - scene-specific sounds (footsteps, door, gunshot)

Update `audio_prompt` field description:

```yaml
audio_prompt: "Action sounds only - footsteps, door creaking"  # NOT ambient
```

### C. Pre-generate All Dialogue First

Refactor audio generation:

1. **Pass 1:** Generate all dialogue for episode, calculate total duration per location
2. **Pass 2:** Generate ambient tracks per location (duration = sum of scene durations in that location)
3. **Pass 3:** Generate action SFX per scene
4. **Pass 4:** Mix all layers

```python
def generate_episode_audio(project_id: str, episode_num: int):
    scenes = load_script(project_id, episode_num).scenes
    
    # Pass 1: Dialogue
    for scene in scenes:
        generate_dialogue(scene)
    
    # Pass 2: Ambient per location
    location_durations = calculate_location_durations(scenes)
    for location_id, duration in location_durations.items():
        generate_ambient(location_id, duration + 5.0)  # buffer
    
    # Pass 3: Action SFX
    for scene in scenes:
        generate_action_sfx(scene)
    
    # Pass 4: Mix
    for scene in scenes:
        mix_scene_audio(scene)
```

---

## 4. Character Reference Noise in Visual Prompts

**Problem:** Including non-focal characters in prompts adds noise: `{vivian_sinclair} silhouetted in {jack_malone}'s doorway`

**Solution:** Comprehensive LLM prompt guidance in `script.j2`.

### Script Template Update (`script.j2`)

```
VISUAL PROMPT RULES:

1. ONE CHARACTER MAXIMUM per visual prompt
   - Include ONLY the focal subject in {brackets}
   - Never include a second character reference
   - Bad: "{vivian_sinclair} silhouetted in {jack_malone}'s doorway"
   - Good: "{vivian_sinclair} silhouetted in a detective's office doorway"

2. SCENE FOCUS vs CHARACTER FOCUS
   - If the scene's meaning is about an OBJECT or ENVIRONMENT, focus on that
   - The speaking character doesn't have to be shown
   - Dead body scene: show the body, not the detective looking at it
   - Evidence scene: show the evidence close-up
   - Bad: "{jack_malone} looking at a dead body on the floor"
   - Good: "Dead man sprawled on rain-soaked alley cobblestones, single bullet wound"

3. WHEN TO USE CHARACTER REFERENCE
   - Character is the emotional focus of the scene
   - Character's expression/reaction is important
   - Introduction of a new character
   - Character doing a significant action

4. WHEN TO SKIP CHARACTER REFERENCE
   - Establishing shots (location-only)
   - Evidence/object focus scenes
   - Narrator describing environment
   - Action that doesn't require character identity

5. DESCRIBING OTHER CHARACTERS WITHOUT REFERENCE
   - Use generic descriptions: "a shadowy figure", "a woman's silhouette"
   - Use relationship: "his partner", "the victim"
   - Use role: "the bartender", "a dock worker"
```

---

## 5. Speech Emotion & Pauses

**Problem:** Speech sounds flat; needs more emotion and natural pauses.

**Solution:** Combination of LLM prompt guidance and ElevenLabs voice settings.

### A. ElevenLabs Syntax Support

| Syntax | Effect | Example |
|--------|--------|---------|
| `...` | Thoughtful pause | `Well... I'm not sure.` |
| `—` | Dramatic pause/interruption | `Listen—I need you to trust me.` |
| `?!` | Shock/disbelief | `What?! You can't be serious!` |
| `!` | Emphasis | `Get out! NOW!` |
| `*sigh*` | Vocalization | `*sigh* I knew this would happen.` |
| `*chuckle*` | Vocalization | `*chuckle* You really thought that would work?` |

### B. Script Template Update (`script.j2`)

```
DIALOGUE WRITING RULES:

PAUSES AND RHYTHM:
- Use "..." for hesitation, thinking, trailing off
  "I saw him last night... or was it Tuesday?"
- Use "—" for interruptions, dramatic reveals, sudden stops
  "The killer was—" (interrupted)
  "I know who did it—your brother."
- Use commas naturally for breath pauses

EMOTION AND INTENSITY:
- Match punctuation to tension level
- High tension: shorter sentences, more exclamations
- Low tension: longer, flowing sentences
- Use ?! for shock: "You're alive?!"

VOCALIZATIONS (use sparingly):
- *sigh* - weariness, resignation
- *chuckle* - dark humor, menace
- *scoff* - disbelief, contempt
- *whisper* - secrecy, intimacy (write in italics context)

NATURAL SPEECH PATTERNS:
- Contractions: "don't", "can't", "won't" (not "do not")
- Fragments: "Not a chance." "Maybe." "Could be."
- Repetition for emphasis: "No. No, no, no."
- Trailing thoughts: "If only I had..."

MATURE CONTENT (when appropriate):
- Mild profanity allowed for noir authenticity: damn, hell, bastard
- Stronger language for high-tension moments if character appropriate
- Slurs and extreme profanity: avoid unless critical to story
- Mark mature scripts in project settings

AVOID:
- Flat declarative sentences: "I am going to the store."
- Overly formal speech (unless character trait)
- Monotonous sentence length
- Telling emotions: "I am angry" → Show through speech pattern
```

### C. Voice Settings (Per-Character with Project Defaults)

Project-level defaults in `Project.voice`:
```python
class VoiceSettings(BaseModel):
    stability: float = Field(default=0.3, description="0-1, lower = more expressive")
    style: float = Field(default=0.5, description="0-1, higher = more emotional")
```

Per-character overrides in `Character.voice_settings`:
```python
class CharacterVoiceSettings(BaseModel):
    stability: float | None = None  # Calm ~0.5, nervous ~0.2
    style: float | None = None      # Stoic ~0.3, dramatic ~0.7
```

Audio generation uses character settings if available, otherwise project defaults.

---

## 6. Background Music

**Problem:** No musical score for the story; feels empty without mood-setting music.

**Solution:** Generate episode-length background music track.

### A. Music Prompt Location

Add to `Group` schema (consistent across all episodes):

```python
class Group(BaseModel):
    music_prompt: str = Field(
        description="Background music style for all content in this group"
    )
```

Or add to `Project` for per-project customization:

```python
class ProjectSettings(BaseModel):
    music_prompt: str | None = Field(
        default=None,
        description="Override group music style for this project"
    )
```

### B. Music Generation

Use ElevenLabs SFX or a dedicated music API (Suno, Udio, etc.):

```python
def generate_episode_music(
    music_prompt: str,
    duration_seconds: float,
    output_path: Path,
) -> Path:
    # Option 1: ElevenLabs SFX (limited music quality)
    # Option 2: Suno API (better for music)
    # Option 3: Pre-made royalty-free loops
    pass
```

### C. Music Prompt Examples

```yaml
# Noir detective
music_prompt: "Slow jazz piano, melancholic saxophone, noir film score, 1940s detective movie"

# Horror
music_prompt: "Dark ambient drone, unsettling strings, horror movie tension, minimal"

# Action
music_prompt: "Driving percussion, synth bass, urgent tempo, action thriller soundtrack"

# Romance
music_prompt: "Soft piano, gentle strings, romantic film score, emotional"
```

### D. Four-Layer Audio Mix

Final audio stack (bottom to top):

1. **Music** - continuous background score (lowest volume, -18dB)
2. **Ambient** - location atmosphere (-12dB)
3. **Action SFX** - scene-specific sounds (-6dB)
4. **Dialogue** - character speech (0dB reference)

```python
# audio/constants.py
MUSIC_VOLUME_DB = -18
AMBIENT_VOLUME_DB = -12
SFX_VOLUME_DB = -6
DIALOGUE_VOLUME_DB = 0
```

### E. Music API Options

| Service | Quality | Cost | API |
|---------|---------|------|-----|
| ElevenLabs SFX | Medium | Included | Yes |
| Suno | High | Paid | Yes |
| Udio | High | Paid | Yes |
| Mubert | Medium | Freemium | Yes |
| Royalty-free loops | Variable | One-time | N/A |

**Recommendation:** Start with ElevenLabs SFX for prototyping, consider Suno for production quality.

---

## Implementation Priority

| Priority | Issue | Effort | Impact |
|----------|-------|--------|--------|
| 1 | Project settings schema | Medium | High |
| 2 | Silence padding (uses project settings) | Low | High |
| 3 | Script template: dialogue rules | Low | High |
| 4 | Script template: visual prompt rules | Low | High |
| 5 | Script template: establishing shots | Low | Medium |
| 6 | Voice settings in ElevenLabs client | Low | Medium |
| 7 | Background music generation | Medium | High |
| 8 | Location ambient audio system | High | High |

## Suggested Implementation Order

### Phase 1: Quick Wins (Template Updates)

1. Update `script.j2` with:
   - Dialogue writing rules (pauses, emotion, profanity)
   - Visual prompt rules (single character, scene focus)
   - Establishing shot guidance
2. Regenerate script for testing

### Phase 2: Project Settings

1. Create `ProjectSettings` schema
2. Add settings to `Project` model
3. Update `project.yaml` template
4. Wire settings to audio generation (silence padding)
5. Wire settings to ElevenLabs client (voice stability/style)

### Phase 3: Audio Improvements

1. Implement silence padding using project settings
2. Add `VoiceSettings` to ElevenLabs client
3. Test with regenerated audio

### Phase 4: Ambient Audio

1. Add `ambient_prompt` to `Location` schema
2. Generate location ambient tracks
3. Implement 3-layer audio mixing

### Phase 5: Background Music

1. Add `music_prompt` to Group or Project schema
2. Generate long music track for episode
3. Mix as lowest layer under all audio
