# Image Generation Guide

Comprehensive reference for AI image generation prompts. This document is the source of truth; the template `static_shared_image_generation.j2` is a condensed version for LLM prompts.

## 1. Prompt Structure

**Format:** `[SHOT TYPE], [SUBJECT]. [Style suffix].`

**Word limits:**

- Core description: 12-15 words max
- Style suffix: 5-8 words max
- Total: 20 words max

**Shorter prompts = better results.**

## 2. Character Identity (Critical Issues)

### Ethnicity/Age/Gender Randomness

AI IGNORES ethnicity descriptors and randomly assigns features.

| What You Write | What AI Shows |
|----------------|---------------|
| "Slavic man" | East Asian, African, or Western European (random) |
| "Eastern European woman" | Any ethnicity (AI doesn't understand) |
| "middle-aged man" | 20s-40s (AI rarely shows 40+) |
| "young woman" | Sometimes shows man instead |

**Rules for character identity:**

1. Ethnicity words don't work: "Russian", "Slavic", "Asian", "European" - all ignored
2. Age is unreliable: "middle-aged" often shows 30s, "50s" shows 40s
3. Gender sometimes flips: "young woman" can show young man

**Fix strategy:**

- Use character reference with adequate `char_ref_power` (0.55 default)
- For background characters: accept whatever AI generates, don't specify ethnicity
- If validation fails on ethnicity: switch to environment-only shot (no character)

### One Character Per Scene

AI CANNOT reliably generate multiple people in one shot.

| Attempt | Result |
|---------|--------|
| "Two people talking" | Wrong faces, merged bodies, extra limbs |
| "Man and woman arguing" | Face swap, wrong genders, anatomical errors |

**ALWAYS split multi-character scenes:**

- Scene A: Character 1 speaks (close-up)
- Scene B: Character 2 responds (close-up)
- Never: Both characters in same frame

**Exception:** Silhouettes/distant figures only (no faces visible).

### Actions That Work

| Action | Example |
|--------|---------|
| Standing | "man standing by window" |
| Sitting | "woman sitting on chair" |
| Walking | "figure walking on road" |
| Holding object | "man holding knife" |
| Looking at camera | "woman looking at camera" |
| Profile view | "man in profile" |
| Back view | "woman from behind" |

### Actions That NEVER Work

| Failed Action | Use Instead |
|---------------|-------------|
| "mouth open shouting" | "intense expression" |
| "crouched behind X" | "sitting" or just "crouching" |
| "touching back of neck" | Remove gesture entirely |
| "hand in hair" | No hands near head |
| "hand touching face/ear" | Face only, no hands |
| "fingers intertwined" | One hand only |
| "pointing toward camera" | Causes giant hands - avoid |

**Open mouth = 90% failure rate.** AI defaults to neutral closed mouth.

### Words AI Misinterprets

| Word | AI Shows | Use Instead |
|------|----------|-------------|
| "glasses" | Drinking glasses | "eyeglasses" or "spectacles" |
| "silhouette" alone | Fully-lit subject | "silhouette, backlit by X" |
| "no people" / "empty" | People appear anyway | Remove all human words |

## 3. Shot Types

| Shot Type | Reliability | Notes |
|-----------|-------------|-------|
| Wide shot (no people) | ★★★★★ | Best for environments |
| Extreme close-up (object) | ★★★★★ | Objects without hands |
| Medium shot | ★★★★☆ | Default for characters |
| Close-up | ★★★★☆ | Use sparingly |
| Back view | ★★★★☆ | Good for mystery |
| Full body | ★☆☆☆☆ | Almost always crops at waist |

**Full body shots fail.** AI crops at mid-thigh. Accept medium shot after 2 attempts.

## 4. Camera Angles

### Angle Reliability by Shot Type

| Angle | Wide Shot | Close-up/Medium |
|-------|-----------|-----------------|
| Eye-level | ★★★★★ | ★★★★★ |
| High angle | ★★★★☆ | ★★☆☆☆ |
| Low angle | ★★★☆☆ | ★☆☆☆☆ |
| Dutch angle | ★★★☆☆ | ★☆☆☆☆ |

**Why angles fail on close-ups:** Close-ups use portrait photography as reference. Portraits are always eye-level. AI ignores angle instructions for face shots.

**Rule:** Only use dramatic angles with wide shots.

## 5. Silhouettes

**"Silhouette" alone fails 100%.** Must include "backlit by [light source]".

| Wrong | Correct |
|-------|---------|
| "Silhouette of woman" | "Silhouette of woman, backlit by sunset" |
| "Silhouette at window" | "Silhouette at window, backlit by bright sky" |

## 6. Environment/Location Context

**Style reference doesn't capture location. Specify environment details in prompt.**

| Setting | Include in Prompt |
|---------|-------------------|
| Russia/Eastern Europe | "Soviet-era architecture", "Cyrillic signage", "concrete apartment blocks" |
| American Southwest | "desert highway", "red rock formations" |
| Urban decay | "graffiti walls", "chain-link fence", "boarded windows" |

**Rules:**

- Add 1-2 location markers per outdoor/establishing shot
- Indoor shots: furniture style, window views, wall decorations
- Don't over-describe - pick ONE distinctive element

## 7. Empty Scenes (No People)

**AI ignores negative instructions.** These do nothing:

- "no people", "empty", "uninhabited", "abandoned", "deserted"

**What works:**

1. Remove ALL human-related words from prompt
2. Never combine "guards at entrance" + "no people" (contradictory)
3. Keep under 10 words, describe only visible objects

## 8. Words That Cause Artifacts

### Banned for Human Faces

| Category | Avoid | Use Instead |
|----------|-------|-------------|
| Texture | weathered, gritty, rough | Put in style suffix only |
| Dirt | dust, dirt, grime, dirty | "worn" or omit |
| Blood | blood, stained, splatter | "dark stains" |
| Eyes | hollow, sunken, shadowed, dead | "tired eyes", "weary gaze" |
| Light | "catching light", "light in eyes" | "warm light" |

### Exception: Creatures/Horror

For zombies, monsters, undead - these words are CORRECT:

- hollow eyes, sunken eyes, dead eyes
- weathered, decayed, pallid, gaunt, withered

## 9. Fashion Photography Override

AI defaults to polished fashion style even when "post-apocalyptic" requested.

**Trigger words:**

- Jewelry + close-up
- "profile" + woman
- Eye descriptions

**Fix:**

1. Put style after period: "Woman in profile. Muted harsh shadows."
2. Add "worn clothing", "harsh shadows"
3. Remove jewelry from prompt
4. Use shorter prompt (under 15 words)

## 10. High-Risk Elements

### Jewelry & Small Objects (90% Failure Rate)

AI cannot show jewelry worn on characters.

**Solutions:**

1. Extreme close-up of object alone on surface (no character)
2. Accept that jewelry won't be visible in character shots
3. Use "hand touching chest" (implies jewelry without showing it)

**Ring on necklace is IMPOSSIBLE - never succeeds even after 10 attempts.**

### Hands (Avoid When Possible)

| Instead of | Use |
|------------|-----|
| "hands holding ring" | "ring on surface" (extreme close-up, no hands) |
| "hand gripping knife" | "knife in dramatic lighting" |
| "hands clasped" | Skip or show silhouettes |

**Rules:**

- Show objects alone, not hands holding them
- One hand only, never two interacting
- For emotion: show faces, not hands

### Bones/Skeletons

AI cannot render correct bone anatomy.

| Instead of | Use |
|------------|-----|
| "scattered bones" | "scattered debris", "remains" |
| "skeleton" | "dark silhouette", "fallen figure" |

### Foreground Objects (Floating/Hovering Fix)

**AI makes objects hover unless you specify their position.**

| Wrong (causes hovering) | Correct |
|-------------------------|---------|
| "knife in foreground" | "knife lying on table" |
| "bottle in foreground" | "bottle standing on counter" |

**Always specify:** lying, standing, resting, hanging, mounted, leaning against, placed on [surface].

## 11. Lighting & Color Grading

### Sepia Tones (Flashbacks) - FAILS 80% of the Time

"Sepia tones" in prompt = AI shows cool blue/grey tones instead.

**Fix strategy:**

1. Accept cool tones on first attempt if composition is correct
2. Use "warm golden hour light" instead (50% success rate)
3. Consider post-processing for consistent sepia flashbacks

### Night Scenes - AI Defaults to Daytime

"Night" + "forest/outdoor" = AI shows daytime with fog.

**Fix:**

- Add "darkness" + "single light source"
- After 2 failed attempts, switch to "dusk" or accept daytime

### Lighting Options That Work

| Lighting | Effect | Example |
|----------|--------|---------|
| Backlit | Silhouette | "Backlit silhouette in doorway" |
| Rim light | Separation | "Rim lit figure, dark background" |
| Split lighting | Duality | "Half face in shadow, half lit" |
| Golden hour | Warmth | "Golden hour warm light" |
| Blue hour | Melancholy | "Blue hour cold light" |

## 12. Weather/Atmosphere

**Use static elements only:**

- Fog, mist, haze, overcast, storm clouds

**Avoid moving particles:** rain, snow, dust, leaves, sparks (cause video artifacts)

## 13. Vehicle/Road Scenes (High Risk)

Car interiors, roads, highways = MAXIMUM animation risk. I2V models ALWAYS try to animate road moving.

**AVOID THESE COMPOSITIONS:**

- POV looking through windshield at road ahead
- Dashboard with road visible through windshield
- Any shot with vanishing point on road

**SAFER ALTERNATIVES:**

- Side window view (no forward motion implied)
- Close-up on dashboard object
- Character face inside car (no road visible)

## 14. Character Positioning & Object Visibility

### "Beside" / "Next to" Object = Character Blocks Object

AI centers character in frame, even if you say "beside".

**Fix:**

- Objects in background: "woman, rusted sedan behind her"
- Objects visible: "woman with cracked windshield prominent in frame"

## 15. Horror/Creature Content

**API-blocked words:**

| Blocked | Use Instead |
|---------|-------------|
| zombie | "gaunt figure", "shambler" |
| zombie horde | "crowd of pale silhouettes" |
| undead, corpse | "motionless figure" |
| rotting, decaying | "withered", "pallid" |
| gore, blood | "dark stains" |

**For creatures:** hollow, sunken, dead, weathered, decayed are ALLOWED.

## 16. Fixing Common Failures

### Face Marks

1. Remove: dirty, hollow, gritty, weathered
2. Use "blonde hair" not "dirty blonde"
3. Use "tired eyes" not "hollow eyes"
4. Keep under 15 words
5. Style after period only

### Wrong Action/Pose

After 2 failures, action is impossible. Replace with simpler action.

### Glowing Eyes

1. Remove: hollow, sunken, shadowed, empty, dead, catching light
2. Use: "tired eyes", "warm light"

### People in Empty Scenes

1. Remove all human words
2. Describe only objects
3. Under 10 words
