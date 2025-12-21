# Plot Engine V2 — Research-Driven Enhancements

Based on analysis of vertical micro-drama research and comparison with current implementation.

## 1. Key Research Insights

### Timing Precision

| Research | Current | Delta |
|----------|---------|-------|
| 60-90 sec episodes | 45-60 sec | Extend range |
| "Jolt" every 40 sec | Not specified | Add beat timing |
| Hook: 0-15 sec | 1-3 sec | Expand hook window |
| Cliffhanger: 60-90 sec | 5-10 sec | Formalize as monetization trigger |

### Fractal Structure

Research identifies a micro 3-act within each episode:

```
0-15 sec:  DETONATION (baodian) — immediate high-conflict grab
15-60 sec: ESCALATION — complication and stakes rise
60-90 sec: CLIFFHANGER — monetization trigger, open question
```

Our five-beat maps but needs explicit timing anchors.

## 2. Gap Analysis

| Capability | Current State | Research Best Practice |
|------------|---------------|------------------------|
| **Open Loops** | Not tracked | Zeigarnik Effect: never close without opening 2 new |
| **Genre Engines** | Generic structure | Specific mechanisms per genre |
| **Pattern Interrupts** | Missing | Visual/audio/narrative interrupts every 40 sec |
| **Face-Slap Cycle** | Not formalized | Setup → Hold → Slap every 5-8 episodes |
| **Prompt Densification** | Single pass | Chain of Density iterative refinement |
| **Irony Gap** | Partial (dramatic_irony) | Systematic audience vs character knowledge |
| **Silent Storytelling** | Not addressed | TEXT_OVERLAY for muted viewing |
| **LLM Effort Control** | Not used | High/Medium/Low for different tasks |

## 3. Proposed Enhancements

### 3.1 Open Loop System

Track unresolved narrative threads. Never close a major loop without opening minor ones.

**Add to Story Bible:**

```yaml
open_loops:
  major:
    - id: "senator_murder"
      opened_in: 1
      closes_in: 6
      status: "open"
  minor:
    - id: "mysterious_text"
      opened_in: 3
      closes_in: 4
      status: "open"
    - id: "captain_alibi"
      opened_in: 4
      closes_in: null  # dangling thread
      status: "open"

loop_rules:
  - "When closing major loop, open 2 minor loops"
  - "Minor loops can dangle for 1-2 episodes"
  - "Never close all loops simultaneously (except finale)"
```

**Validation:**

```python
def validate_loop_balance(episode: int, loops: OpenLoops) -> list[str]:
    closing = [l for l in loops.major if l.closes_in == episode]
    opening = [l for l in loops.minor if l.opened_in == episode]
    
    if closing and len(opening) < 2:
        return [f"Episode {episode}: closing major loop without opening 2 minor loops"]
    return []
```

### 3.2 Genre Engine Templates

Define specific narrative mechanisms per genre type.

```yaml
genre_engines:
  status_reversal:
    name: "Hidden Billionaire"
    mechanism: "Gap between audience knowledge and antagonist ignorance"
    core_loop: "Humiliation → Reveal → Face-slap"
    tropes:
      - "The Black Card Reveal"
      - "Buying the whole store"
      - "Public vindication"
    
  contract_romance:
    name: "CEO Contract Marriage"
    mechanism: "Contractual constraints vs biological attraction"
    core_loop: "Fake → Feelings → Forced proximity → Real"
    tropes:
      - "Jealous ex appears"
      - "Evil mother-in-law"
      - "Contract expires"
    
  fated_bond:
    name: "Werewolf/Alpha"
    mechanism: "Destiny vs circumstance tension"
    core_loop: "Rejection → Recognition → Bond acceptance"
    tropes:
      - "Mate bond pain"
      - "Secret heir"
      - "Luna ceremony"
    
  revenge_rebirth:
    name: "Second Chance Revenge"
    mechanism: "Systematic dismantling of enemies"
    core_loop: "Memory → Target → Takedown → Next"
    tropes:
      - "The checklist"
      - "Makeover montage"
      - "Former allies now enemies"
```

**Usage in prompts:**

```jinja2
{% if group.genre_engine %}
## Genre Engine: {{ group.genre_engine.name }}
Mechanism: {{ group.genre_engine.mechanism }}
Core Loop: {{ group.genre_engine.core_loop }}
Use these tropes naturally:
{% for trope in group.genre_engine.tropes %}
- {{ trope }}
{% endfor %}
{% endif %}
```

### 3.3 Pattern Interrupts

Combat habituation with unexpected shifts. Add to scene spec.

**Add to SceneSpec:**

```python
class SceneSpec(BaseModel):
    # ... existing fields ...
    pattern_interrupt: PatternInterrupt | None = None

class PatternInterrupt(BaseModel):
    type: Literal["visual", "audio", "narrative"]
    description: str
    # Examples:
    # visual: "Color drains to black and white"
    # audio: "Sudden silence where music expected"
    # narrative: "Character laughs maniacally (out of profile)"
```

**Scheduling Rule:**

```yaml
interrupt_schedule:
  frequency: "every 40 seconds OR every 2 scenes"
  types:
    visual:
      - "Color grade shift (B&W for memory)"
      - "Crash zoom on reaction"
      - "Split screen phone call"
    audio:
      - "Silence where noise expected"
      - "Discordant sting"
      - "Orienting reflex trigger (glass shatter, tire screech)"
    narrative:
      - "Character breaks established pattern"
      - "Genre momentarily shifts (romance → horror beat)"
      - "Fourth wall lean (not break)"
```

### 3.4 Face-Slap Algorithm

Formalize the cathartic cycle as a structural element.

```yaml
face_slap_cycle:
  frequency: "Every 5-8 episodes"
  structure:
    setup:
      description: "Antagonist humiliates protagonist publicly"
      duration: "1-2 episodes of accumulation"
      effect: "Builds audience indignation (potential energy)"
    hold:
      description: "Protagonist endures, offers weak defense"
      duration: "Stretches tension band"
      effect: "Maximizes cathartic release"
    slap:
      description: "Power reveal, vindication moment"
      duration: "Single powerful scene"
      effect: "Releases potential energy as kinetic catharsis"

  examples:
    - setup: "Mocked for cheap dress at gala"
      slap: "Billionaire husband buys entire store"
    - setup: "Accused of theft by step-sister"
      slap: "Security footage exonerates, reveals step-sister"
    - setup: "Fired for incompetence"
      slap: "Revealed as secret company owner"
```

**Add to Series Plan:**

```yaml
face_slaps:
  - episode: 4
    setup_starts: 2
    target: "step_sister"
    buildup: "Accused of stealing heirloom"
    payoff: "DNA test proves true heir"
  - episode: 9
    setup_starts: 7
    target: "captain"
    buildup: "Jack framed for corruption"
    payoff: "Captain's own recording exposes him"
```

### 3.5 Chain of Density Prompting

Iterative script densification to eliminate "mushy middle."

**Add to Script Agent workflow:**

```python
async def generate_dense_script(context: ScriptContext) -> ScriptSpec:
    # Pass 1: Initial draft
    draft = await script_agent.run(context, effort="medium")
    
    # Pass 2: Identify low-tension moments
    analysis = await critic_agent.run(
        prompt=f"""
        Analyze this script for pacing issues:
        {draft.model_dump_yaml()}
        
        Identify:
        1. Scenes with no state change
        2. "Mushy middle" sections (predictable, no surprise)
        3. Moments where viewer might scroll away
        
        For each, suggest an "Emotional Jolt":
        - A reveal
        - A betrayal
        - A face-slap
        - A pattern interrupt
        """,
        effort="high"
    )
    
    # Pass 3: Densified version
    dense = await script_agent.run(
        context.with_refinement(analysis),
        effort="medium"
    )
    
    return dense
```

**Prompt Addition:**

```jinja2
## Density Check
Before finalizing, verify:
1. Every scene has a state change
2. No "mushy middle" (predictable stretches)
3. At least one surprise per 30 seconds
4. Hook in first 5 seconds contains DETONATION
5. Final 10 seconds contains PAYWALL CLIFFHANGER
```

### 3.6 Irony Gap Tracking

Systematic tracking of audience vs character knowledge.

**Enhance Story Bible:**

```yaml
irony_gaps:
  - id: "husband_is_billionaire"
    audience_knows: true
    characters_know: []
    protagonist_knows: false
    tension_source: "Every humiliation is charged with dramatic irony"
    reveal_planned: 8
    
  - id: "captain_is_killer"
    audience_knows: false  # revealed with protagonist
    characters_know: ["captain"]
    protagonist_knows: false
    tension_source: "Audience suspects but doesn't know"
    reveal_planned: 6

gap_rules:
  - "Maintain at least one major irony gap per arc"
  - "Widen gaps before closing (near-reveals)"
  - "When gap closes, audience should feel vindication"
```

### 3.7 Effort Parameter Strategy

Leverage Opus 4.5's effort control.

| Task | Effort | Rationale |
|------|--------|-----------|
| Season arc planning | High | 100-episode cause-and-effect coherence |
| Episode beat sheet | High | Complex constraint satisfaction |
| Scene dialogue | Medium | Balance creativity with formatting |
| Prompt expansion | Low | Simple substitution task |
| Validation/critique | High | Thorough analysis required |

**Implementation:**

```python
class AgentEffort(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"  
    LOW = "low"

async def run_with_effort(agent: Agent, prompt: str, effort: AgentEffort):
    # For PydanticAI with Anthropic
    return await agent.run(
        prompt,
        model_settings={"thinking": effort == AgentEffort.HIGH}
    )
```

### 3.8 Silent Storytelling (Future)

> **Deferred:** Requires video overlay capabilities not yet implemented.

Support muted viewing with `TEXT_OVERLAY` for visual subtext:
- Inner thoughts contradicting speech
- Phone/text message notifications
- Time pressure countdowns
- Location establishing text

Will require `TextOverlay` model and scene spec extension when video pipeline supports it.

## 4. Updated Story Bible Schema

```yaml
group: "noir_detective"
mode: "serial"

# PLOT
central_question: "Who killed Senator Morrison?"

# THEME
theme:
  question: "Can good people survive corrupt systems?"
  answer: "Only by accepting partial complicity"

# POV
pov:
  character_id: "detective"
  mode: "limited"

# IRONY GAPS (NEW)
irony_gaps:
  - id: "captain_corruption"
    audience_knows: true
    protagonist_knows: false
    reveal_planned: 5

# OPEN LOOPS (NEW)
open_loops:
  major:
    - id: "senator_murder"
      status: "open"
      closes_in: 6
  minor: []

# GENRE ENGINE (NEW)
genre_engine:
  type: "revenge_rebirth"
  core_loop: "Memory → Target → Takedown → Next"

# FACE SLAPS (NEW)
face_slaps:
  - episode: 4
    target: "captain"
    payoff: "Public exposure of corruption"

# PATTERN INTERRUPT SCHEDULE (NEW)
interrupt_schedule:
  frequency: 40  # seconds
  next_type: "visual"

# CHARACTERS (enhanced)
characters:
  detective:
    signature: "Lights cigarette when lying"
    want: "Solve the case cleanly"
    need: "Accept that justice isn't clean"
    visual_tell: "Scar throbs when he senses danger"
```

## 5. Updated Scene Spec

```python
class SceneSpec(BaseModel):
    id: int
    location: str
    character: str
    text: str  # max 15 words
    visual_prompt: str
    motion_prompt: str
    audio_prompt: str
    transition: Literal["cut", "fade", "dissolve"]
    beat: Literal["hook", "conflict", "complication", "decision", "ending"]
    emotion: str
    
    # V2 ADDITIONS
    timing_sec: tuple[int, int]  # start, end within episode
    pattern_interrupt: PatternInterrupt | None = None
    loop_action: LoopAction | None = None  # opens/closes loop

class LoopAction(BaseModel):
    action: Literal["open", "close", "advance"]
    loop_id: str
```

## 6. Updated Prompt Template Additions

Add to `script.j2`:

```jinja2
## Timing Anchors
- Detonation hook: 0-15 seconds (scene 1)
- Escalation: 15-60 seconds (scenes 2-6)
- Cliffhanger: 60-90 seconds (scenes 7-10)

## Open Loop Management
Currently open loops:
{% for loop in open_loops %}
- {{ loop.id }}: {{ loop.status }}{% if loop.closes_in == episode_number %} (CLOSE THIS EPISODE){% endif %}
{% endfor %}

Rule: If closing a major loop, open 2 minor loops.

## Pattern Interrupt Requirement
Include at least ONE pattern interrupt:
- Visual: color shift, crash zoom, split screen
- Audio: silence, discordant sting, orienting reflex
- Narrative: character breaks pattern, genre shift

{% if face_slap_due %}
## Face-Slap This Episode
Setup from episode {{ face_slap.setup_starts }}: {{ face_slap.buildup }}
Payoff required: {{ face_slap.payoff }}
Target: {{ face_slap.target }}
{% endif %}

## Irony Gap Awareness
{% for gap in irony_gaps %}
{% if gap.audience_knows and not gap.protagonist_knows %}
AUDIENCE KNOWS: {{ gap.id }}
Use this for dramatic tension. Scenes where this almost gets revealed increase engagement.
{% endif %}
{% endfor %}
```

## 7. Implementation Priorities

### Phase 1: Core Loop Mechanics (High Impact)

1. **Open Loop Tracker** — Add to story bible, validation
2. **Face-Slap Scheduler** — Add to series plan
3. **Timing Anchors** — Add `timing_sec` to scene spec

### Phase 2: Engagement Optimizations

4. **Pattern Interrupts** — Add to scene spec, prompt guidance
5. **Chain of Density** — Add critic pass to script workflow
6. **Irony Gap Tracking** — Enhance story bible

### Phase 3: Format Polish

7. **Genre Engine Templates** — Predefined mechanisms
8. **Effort Parameter** — Configure per agent task

### Phase 4: Multi-Agent Architecture

9. **Architect Agent** — Season planning (high effort)
10. **Scribe Agent** — Scene writing (medium effort)
11. **Lorekeeper Agent** — Continuity validation
12. **Critic Agent** — Density and pacing checks

### Phase 5: Future Enhancements

13. **Silent Storytelling** — TEXT_OVERLAY support for muted viewing

## 8. Validation Enhancements

```python
def validate_v2(script: ScriptSpec, context: ScriptContext) -> list[str]:
    errors = []
    
    # Existing validations...
    
    # V2: Timing validation
    if script.scenes[0].timing_sec[0] > 15:
        errors.append("Hook must be in first 15 seconds")
    
    # V2: Pattern interrupt check
    has_interrupt = any(s.pattern_interrupt for s in script.scenes)
    if not has_interrupt:
        errors.append("Episode requires at least one pattern interrupt")
    
    # V2: Loop balance
    closing_major = [s for s in script.scenes 
                     if s.loop_action and s.loop_action.action == "close"
                     and s.loop_action.loop_id in context.major_loops]
    opening_minor = [s for s in script.scenes
                     if s.loop_action and s.loop_action.action == "open"]
    
    if closing_major and len(opening_minor) < 2:
        errors.append("Closing major loop requires opening 2 minor loops")
    
    return errors
```

## 9. Summary

Key improvements from research:

| Enhancement | Benefit | Status |
|-------------|---------|--------|
| Open Loop System | Sustained engagement via Zeigarnik Effect | Planned |
| Genre Engines | Targeted mechanisms for genre expectations | Planned |
| Pattern Interrupts | Prevent habituation, reset attention | Planned |
| Face-Slap Scheduling | Predictable cathartic rewards | Planned |
| Chain of Density | Eliminate pacing dead zones | Planned |
| Irony Gap Tracking | Systematic dramatic tension | Planned |
| Effort Parameter | Optimal LLM resource allocation | Planned |
| Multi-Agent Architecture | Specialized agents (Architect/Scribe/Lorekeeper/Critic) | Planned |
| Silent Storytelling | Muted viewer support (TEXT_OVERLAY) | Future |

These changes align our Plot Engine with proven vertical micro-drama best practices while maintaining the clean architecture of the existing system.

