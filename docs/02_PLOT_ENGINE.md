# Plot Engine — Short-Form Narrative System

## 1. Purpose

The Plot Engine transforms creative prompts into 45-60 second story structures. It works for **standalone episodes** (complete stories) and **serialized seasons** (connected fragments).

### Core Principle

| Layer | Question | Without It |
|-------|----------|------------|
| **Plot** | What happens? | No events |
| **Theme** | What does it mean? | Hollow content |
| **Emotion** | How should they feel? | No engagement |
| **Subtext** | What's unsaid? | On-the-nose dialogue |

All four must work together.

## 2. Modes

| Mode | Resolution | Ending | Use Case |
|------|------------|--------|----------|
| **Serial** | Partial | Cliffhanger | Multi-episode series |
| **Standalone** | Complete | Emotional resolution | One-offs, anthology |

**Serial mode:** Episodes are fragments. Each advances one thread, ends with open question.

**Standalone mode:** Complete arc in one episode. Problem introduced AND resolved. Someone changes.

## 3. Format Constraints

| Constraint | Limit | Implication |
|------------|-------|-------------|
| Duration | 45-60 sec | 6-10 scenes max |
| Dialogue | ≤15 words/line | Cut to essence |
| New characters | 0-1 per episode | Use established cast |
| Exposition | ≤3 sec total | Show, never tell |
| Hook window | 1-3 sec | Grab instantly |

## 4. Story Bible

Maintains narrative state across episodes:

```yaml
group: "noir_detective"
mode: "serial"  # serial | standalone

# PLOT — What drives the story?
central_question: "Who killed Senator Morrison?"

# THEME — What does it mean?
theme:
  question: "Can good people survive corrupt systems?"
  answer: "Only by accepting partial complicity"

# POV — Whose perspective?
pov:
  character: "detective"
  mode: "limited"  # limited | omniscient
  dramatic_irony:  # Audience knows, character doesn't
    - "Informant is being followed"

# CHARACTERS — With internal conflict
characters:
  detective:
    signature: "Lights cigarette when lying"
    want: "Solve the case, prove his worth"  # Conscious goal
    need: "Accept that justice isn't clean"   # Must learn
    # Want and Need CONFLICT — that's the engine

# ARC STATE (serial mode)
arc:
  phase: "investigation"  # investigation | confrontation | revelation
  tension: 7  # 1-10
  secrets:
    - id: "captain_corruption"
      known_by: ["detective"]
      revealed: false
```

### Want vs Need

The transformation engine. Without it, characters just get what they want—no arc.

| Genre | Want | Need | Conflict |
|-------|------|------|----------|
| Noir | Find killer | Accept moral ambiguity | Clean justice vs dirty reality |
| Kids | Win the race | Learn teamwork | Solo glory vs collaboration |
| Comedy | Get the date | Accept themselves | Impressing vs authenticity |

## 5. Episode Structure

Five beats, adapting to mode:

### Beat 1: Hook (1-3 sec)

Stop the scroll. Mid-action, provocation, or visual shock.

### Beat 2: Conflict (5-10 sec)

What's at stake NOW. Goal blocked. Time pressure. Threat explicit.

### Beat 3: Complication (10-15 sec)

New information changes everything. Ally becomes obstacle. Lie exposed.

### Beat 4: Decision (10-15 sec)

**Force a choice between competing values.** Not just tension—a dilemma.

| Decision Type | Example | Creates |
|---------------|---------|---------|
| Moral | Expose friend or protect? | Character definition |
| Sacrifice | Give up X to save Y | Emotional weight |
| Trust | Rely on someone despite doubt | Relationship shift |

### Beat 4.5: Pause (1-3 sec) — Optional

Silence amplifies. Hold on face after revelation. Let meaning land.

### Beat 5: Ending (5-10 sec)

| Mode | Purpose | Technique |
|------|---------|-----------|
| Serial | Return incentive | Cliffhanger, open question |
| Standalone | Emotional closure | Transformation, insight |

### Emotional Arc

Each episode targets emotions per beat:

```yaml
emotions:
  hook: "unease"
  conflict: "determination"  
  complication: "dread"
  decision: "anguish"
  ending: "bitter resolve"  # Different from opening
```

## 6. Conflict Layers

Strong episodes have multiple layers active:

| Layer | Question | Example |
|-------|----------|---------|
| **External** | What blocks the goal? | Killer escaping |
| **Relational** | Who can be trusted? | Partner compromised |
| **Internal** | What blocks character from themselves? | Fear of truth |

### Stakes Types

| Type | Creates | Best For |
|------|---------|----------|
| Life/Death | Primal tension | Action, thriller |
| Identity | Meaning | Drama |
| Relational | Investment | Universal |
| Moral | Depth | Noir, drama |

## 7. Characters

### Minimum Viable Character

| Dimension | Question |
|-----------|----------|
| **Signature** | How do we recognize them instantly? |
| **Drive** | What do they want right now? |

Add depth as needed: Fear, Secret, Weakness, Loyalty.

### Relationships Matter More Than Psychology

Viewers grasp dynamics faster than backstories.

| Bond | Creates |
|------|---------|
| Friendship | Warmth, stakes when threatened |
| Rivalry | Energy, competition |
| Distrust | Tension despite necessity |
| Mentorship | Growth potential |

### Character-Driven Scenes

| Collision | Mechanism |
|-----------|-----------|
| Want vs Want | Goals oppose |
| Weakness hits | Flaw causes problem |
| Loyalty tested | Must choose sides |

## 8. Dialogue & Subtext

### Three Layers

| Layer | Example |
|-------|---------|
| **Text** | "I'm fine." |
| **Subtext** | "I'm not fine, but don't trust you." |
| **Context** | Audience sees character hiding pain |

### Techniques

**Contradiction:** Surface vs behavior

```
"I trust you completely." [Hand stays on gun]
```

**Deflection:** Answer different question

```
"Did you know Morrison?"
"Everyone knew Morrison." [Didn't answer if PERSONALLY knew]
```

**Silence:** Where words expected

```
"Tell me you didn't do it."
[Says nothing. Looks away.]
```

### What Characters Avoid

Track what they won't discuss. Reveals when cornered or trusting.

## 9. Motifs

Recurring elements create unconscious continuity:

```yaml
motifs:
  verbal:
    - phrase: "This city never sleeps"
      usage: "When danger looms"
  visual:
    - symbol: "rain on window"
      meaning: "Isolation"
  locations:
    jazz_bar: "Where secrets trade"
```

## 10. Arc Design (Serial Mode)

### Season Structure

| Phase | Episodes | Purpose |
|-------|----------|---------|
| Setup | 1-3 | Question, characters, stakes |
| Development | 4-7 | Complicate, deepen |
| Escalation | 8-10 | Stakes rise, secrets leak |
| Resolution | 11-12+ | Confrontation, closure |

### Tension Wave

```
Ep 1: ████████░░ (8) establish
Ep 2: ██████░░░░ (6) breathe  
Ep 3: ████████░░ (8) escalate
Ep 4: ██████████ (10) peak
Ep 5: ████░░░░░░ (4) aftermath
```

Never stay at 10 (exhaustion) or drop to 0 (no return reason).

### Clues vs Answers

| Phase | Clues | Answers |
|-------|-------|---------|
| Early | High | None |
| Middle | Medium | Minor |
| Late | Low | Major |
| Finale | None | Resolution |

## 11. Anti-Patterns

| Pattern | Problem |
|---------|---------|
| Randomness as mystery | Confusion ≠ intrigue |
| Motivationless action | Arbitrary without goals |
| Info dumps | Kills pacing |
| Cliffhanger abuse | Diminishing returns |
| Stakes inflation | Nowhere to go |
| Plot without theme | Hollow |
| External-only conflict | Shallow |
| On-the-nose dialogue | Artificial |
| Want without Need | No transformation |

## 12. Validation

### All Episodes

| Check | Criteria |
|-------|----------|
| Hook exists | Scene 1 ≤ 4 sec, immediate grab |
| Decision exists | Beat 4 forces meaningful choice |
| Theme connects | Story means something |
| Subtext present | At least one layered line |
| Duration | 45-60 sec total |

### Standalone Only

| Check | Criteria |
|-------|----------|
| Resolution complete | Emotional closure |
| Change happens | Someone different at end |

### Serial Only

| Check | Criteria |
|-------|----------|
| Cliffhanger present | Open question |
| Arc advances | Connects to central question |
| Continuity | Matches story bible |

## 13. Production Workflow

### Pre-Production

1. Define central question (plot)
2. Define thematic question (meaning)
3. Establish POV and knowledge
4. Map character Want/Need
5. Design motifs
6. Choose mode (serial/standalone)

### Episode Development

```
Brief → Beat Outline → Scene Breakdown → Script → Validation
```

### Post-Episode (Serial)

Update story bible: resolved cliffhangers, advanced arcs, shifted relationships.

## 14. Standalone Template

Complete story in one episode:

```yaml
mode: "standalone"
premise: "Detective discovers captain is corrupt"

theme:
  question: "Is loyalty stronger than justice?"
  answer: "Justice requires betraying trust"

characters:
  protagonist:
    signature: "Never removes hat"
    want: "Protect captain's reputation"
    need: "Accept heroes can fall"

emotions:
  opening: "trust"
  peak: "betrayal"  
  closing: "bitter resolve"

beats:
  hook: "Finds evidence that shouldn't exist"
  conflict: "Evidence points inside department"
  complication: "Trail leads to captain's office"
  decision: "Confront captain—expose or destroy evidence?"
  resolution: "Makes the call; lives with the weight"
```

## 15. Summary

The Plot Engine provides:

1. **Dual Mode** — Standalone or serialized
2. **Story Bible** — Narrative state with theme and POV
3. **Five-Beat Structure** — With decision points and optional pause
4. **Want/Need System** — Character transformation engine
5. **Conflict Layers** — External, relational, internal
6. **Subtext Framework** — Dialogue depth
7. **Validation** — Format and dramaturgical checks

### Quick Reference

| Making | Ask |
|--------|-----|
| Standalone | Does it resolve? Does someone change? |
| Serial | Does it hook for next? Does arc advance? |
| Any | Is there theme? Decision? Subtext? Emotion? |
