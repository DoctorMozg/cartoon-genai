# **Vertical Velocity: Computational Dramaturgy and AI-Driven Plot Architectures for Micro-Serialized Drama**

## **Executive Summary**

The global entertainment landscape is witnessing a seismic shift from the horizontal, long-form narratives of traditional cinema and television to the vertical, micro-serialized formats native to mobile devices. Platforms such as TikTok, Reels, YouTube Shorts, and specialized applications like ReelShort and DramaBox have birthed a new medium: the vertical micro-drama. This format, characterized by 9:16 aspect ratios, episodes ranging from 60 to 90 seconds, and seasons spanning nearly 100 episodes, operates on a fundamentally different set of dramaturgical and economic principles than its predecessors.1 It is a medium defined not by the slow accumulation of narrative depth, but by the relentless velocity of emotional "jolts," designed to hack the dopamine reward loops of the modern attention economy.3

This report provides an exhaustive analysis of the dramaturgy specific to vertical micro-drama, synthesizing insights from narrative theory, cognitive psychology, and data-driven engagement metrics. Furthermore, it establishes a comprehensive technical framework for automating the creation of these narratives using Anthropic’s Claude Opus 4.5. By leveraging Opus 4.5’s extended context window (200k+ tokens), advanced reasoning capabilities, and novel "effort" control parameters, creators can architect a "Plot Engine" capable of generating coherent, high-retention seasons that adhere to the rigorous structural demands of the format.5 The following analysis offers a blueprint for the fusion of classical storytelling principles with state-of-the-art large language model (LLM) engineering to dominate the emerging "swipe economy."

## **Part I: The Ecology of the Vertical Screen**

### **1.1 The Medium is the Mechanism**

The transition from the horizontal screen (16:9) to the vertical screen (9:16) is not merely a change in orientation; it is a transformation of the viewer's psychological and physical relationship with the narrative. Marshall McLuhan’s axiom that "the medium is the message" finds its ultimate expression here. The vertical screen is intimate, held in the hand, often inches from the face, creating a "private theatre" experience that demands a specific visual and narrative grammar.7

Unlike the "lean-back" experience of cinema, where the viewer surrenders to the screen's immersion, the vertical drama exists in a "lean-forward" state of active, high-frequency interaction. The viewer holds the power of the "swipe" physically in their hand. This creates a hyper-Darwinian narrative environment where any cessation of stimulation results in immediate abandonment. Consequently, the primary dramaturgical directive of the vertical format is **retention**. Every line of dialogue, every cut, and every camera angle must serve the imperative of preventing the swipe.9

#### **1.1.1 The "One Line, One Arena" Spatial Theory**

The spatial constraints of the vertical frame dictate a reduction in visual complexity. "One Line, One Arena" is the governing principle: stories must thrive on a single plot thread and utilize no more than five recurring locations to maintain viewer orientation on small screens.11 The 9:16 aspect ratio is hostile to wide shots, ensemble blocking, and complex environmental storytelling. Instead, it privileges the human face. The "close-up" becomes the default shot, turning the actor’s face into the primary landscape of the narrative.8

This visual intimacy forces a shift in scriptwriting. Dialogue must be "visual-first," relying on descriptions of depth—foreground, middle ground, and background—rather than horizontal blocking. For instance, a script might describe a text message notification popping up in the foreground while the protagonist weeps in the background, creating immediate, layered dramatic irony without the need for a cut.8 The vertical frame thus demands a dramaturgy of *proximity* rather than *scope*.

#### **1.1.2 Temporal Compression and Velocity**

The temporal structure of vertical drama is defined by extreme compression. A standard season consists of 50 to 100 episodes, each running 1 to 2 minutes.13 This requires a narrative velocity that eschews the "slow burn" of prestige television. There are no "setup episodes" or "breather episodes." Each module must function as a self-contained dramatic unit while advancing the macro-arc.

The pacing metric for this format is the "Beat Per Minute" (BPM) of narrative change. Research indicates that a vertical episode requires a "jolt" or state change every 40 seconds to maintain retention.11 This results in a fractal 3-act structure within a single minute:

* **0–15 Seconds (The Hook Window):** Also known as the "Detonation" or *baodian* (爆点), this segment must contain a moment of high conflict or spectacle—a slap, a crash, a shocking revelation. It functions as an internal trailer to secure the viewer's attention for the remaining 45 seconds.11  
* **15–60 Seconds (Escalation):** The complication phase. The initial state established in the hook is challenged, and the stakes are raised. This is where the narrative "meat" resides, but it must remain lean and devoid of filler.11  
* **60–90 Seconds (The Cliffhanger):** The monetization trigger. The episode must end on an unresolved chord—a "button"—that compels the viewer to pay for the next unlock. This is the physiological "itch" that the platform monetization model exploits.11

### **1.2 The Neuro-Economics of "Candy Crush" Storytelling**

The dramaturgy of vertical series is inextricably linked to their monetization model. Unlike subscription video-on-demand (SVOD) services like Netflix, where retention is measured in months, vertical apps like ReelShort and DramaBox rely on micro-transactions for immediate gratification. This "pay-per-episode" model transforms the narrative goal from *satisfaction* to *suspense*. The viewer is essentially playing a slot machine of narrative beats, paying coins to see if the next spin (episode) yields the jackpot (resolution).1

#### **1.2.1 The Open Loop Imperative (Zeigarnik Effect)**

Every narrative choice must serve the "Open Loop" psychology. The Zeigarnik Effect—the psychological phenomenon where people remember uncompleted or interrupted tasks better than completed ones—is weaponized here. Resolution is the enemy of revenue. A plot engine must be calibrated to *never* resolve a major arc without immediately opening two new minor arcs.2 For example, if the protagonist finally proves her identity as the heiress (Loop A Closed), she must simultaneously discover that her husband has been kidnapped (Loop B Opened).

#### **1.2.2 The Paywall Transition Dynamics**

The most critical narrative junctures occur at the "paywall transition," typically around Episode 5 or 10, where the content shifts from free to paid. The plot engine must engineer a "Hook of No Return" at this specific index. This is often a massive reversal of the premise: the beggar is revealed to be a billionaire, or the submissive wife suddenly slaps the abusive mother-in-law.1 This transition point is where the viewer’s investment shifts from time (passive) to money (active), requiring a commensurate spike in narrative value.

### **1.3 Genre Taxonomy and the "Id" Narrative**

Vertical dramas thrive on high-concept, id-driven fantasies. While often dismissed by critics as "trashy" or "cringe," these narratives are sophisticated delivery systems for emotional catharsis, tapping into primal desires for power, security, validation, and revenge.2 The following table categorizes the dominant genres and their core dramaturgical engines.

| Genre Category | Core Fantasy | Key Tropes & Mechanics | Narrative Engine |
| :---- | :---- | :---- | :---- |
| **The Hidden Billionaire** | Power & Validation | The "Face Slap" (humiliation of the antagonist), The Black Card Reveal, The Underestimated Protagonist | **Status Reversal:** The protagonist is constantly underestimated until a moment of overwhelming power display. The drama stems from the gap between the audience's knowledge and the antagonists' ignorance.17 |
| **The CEO Contract Marriage** | Intimacy & Security | Fake Relationship, Forced Proximity, The Jealous Ex, "Married First, Love Later" | **The "Will They/Won't They":** Tension arises from the contractual constraints versus the biological attraction. External threats (evil mother-in-law) force the couple to unite, deepening the bond.19 |
| **Werewolf / Alpha** | Primal Belonging | Fated Mates, Rejection, The Luna Ceremony, Secret Heirs, The Mate Bond | **Biological Imperative:** The tension between destiny (fated mate) and circumstance (rejection). The "mate bond" provides a non-negotiable narrative stakes—betrayal is not just emotional, it is physical agony.21 |
| **Revenge / Rebirth** | Justice & Control | Time Travel to fix mistakes, Betrayal by spouse, The "Makeover" Montage, The Checklist | **The Checklist:** A systematic dismantling of enemies who wronged the protagonist in a past life. The narrative satisfaction comes from the predictability and thoroughness of the retribution.22 |

These genres share a common trait: they are machines for generating *injustice* and *vindication*. The plot engine acts as a scale, piling indignities onto the protagonist (the "Setup") until the counter-weight of revenge (the "Payoff") is released with explosive force.

## **Part II: Micro-Dramaturgy: Theory & Practice**

To automate the creation of compelling vertical dramas, we must first codify the abstract principles of engagement into programmable logic. We must adapt classical narrative structures, such as Blake Snyder’s *Save the Cat* and Dan Harmon’s *Story Circle*, compressing them to fit the frenetic 60-second attention span of the TikTok generation.

### **2.1 The Micro-Save the Cat: Fractal Beats**

Blake Snyder’s *Save the Cat* beat sheet, typically applied to 110-minute feature films, must be fractally compressed for vertical series. In this format, the 15-beat sheet does not span the entire season but cycles rapidly, often occurring over the course of the first 10 episodes (approx. 15 minutes of runtime), and then repeating in new iterations throughout the season.24

* **The Opening Image (Ep 1, 0:00-0:10):** An immediate visual summary of the protagonist's misery. There is no slow introduction; we see the protagonist cleaning toilets while her step-sister laughs, establishing the status hierarchy instantly.12  
* **The Catalyst (Ep 1, 0:15):** The incitement. The husband demands a divorce; the sister steals the inheritance; the doctor gives a terminal diagnosis. This must happen within the first 15 seconds to hook the viewer.11  
* **The Debate (Ep 1-2):** A brief moment of hesitation. "Should I sign the contract?" "Should I reveal my identity?" This builds tension before the commitment.  
* **The Break into Two (Ep 3):** The protagonist makes a choice that locks them into the new journey (e.g., signing the marriage contract with the billionaire). This often coincides with the first major cliffhanger to drive early retention.25  
* **The Midpoint (Ep 50):** A false victory or defeat that shifts the context (e.g., the identity is revealed, but a new, more dangerous enemy emerges). This serves as the anchor for the middle of the season, reinvigorating the plot when engagement might flag.26

### **2.2 The Harmon Cycle for Episodic Loops**

Dan Harmon’s Story Circle offers a robust framework for the *seasonal* engine because it emphasizes cyclical return and change, which aligns with the serialized nature of vertical drama.27 For a 100-episode season, the Plot Engine should generate multiple nested Harmon circles:

1. **Micro-Circles (1-3 Episodes):** Small, immediate goals. (You \-\> Need \-\> Go \-\> Search \-\> Find \-\> Take \-\> Return \-\> Change).  
   * *Example:* Protagonist needs a dress for the gala (Need) \-\> Goes to store (Go) \-\> Is mocked by rival (Search/Conflict) \-\> Billionaire husband buys the whole store (Find) \-\> Rival is humiliated (Take/Price) \-\> Protagonist attends gala confident (Return/Change).  
2. **Macro-Circle (Season Arc):** The overarching identity shift.  
   * *Example:* The "hidden billionaire" (You) wants to find true love without his money (Need), so he pretends to be poor (Go). He faces humiliation and protects his wife (Search). He finds that she loves him for himself (Find), but revealing his identity threatens their trust (Take/Price). He reveals the truth (Return) and they rule the empire together (Change).

### **2.3 The Dopamine-Retention Loop: Pattern Interrupts**

The engine must integrate "Pattern Interrupts" to combat habituation. TikTok users scroll when the brain predicts the outcome; predictability is the precursor to boredom. The plot engine must insert unpredictability signals, or "interrupts," to reset the viewer's attention span.29

* **Visual Interrupts:** Sudden shifts in color grading (e.g., turning black and white for a flashback), rapid zooms (the "crash zoom"), or split-screen phone conversations that visually overload the frame.  
* **Audio Interrupts:** Silence where noise is expected, or sudden discordant sound effects (a glass shattering, a tire screech) that trigger the brain's orienting reflex.  
* **Narrative Interrupts:** A character acts completely out of established character profile (e.g., the weak protagonist suddenly laughs maniacally), signaling a shift in power dynamics and forcing the viewer to reassess their predictions.30

### **2.4 The "Face-Slapping" Algorithm**

A core trope in Chinese-origin vertical drama is *dǎliǎn* (打脸) or "face-slapping"—metaphorically (and often literally) putting someone in their place.31 This is a high-dopamine narrative device that serves as the primary cathartic engine for many genres.

* **The Setup:** The antagonist humiliates the protagonist in public (e.g., "You can't afford this dress, you beggar"). This phase builds "Potential Energy" in the form of audience indignation.  
* **The Hold:** The protagonist takes the abuse, perhaps offering a weak defense. This stretches the tension band.  
* **The Slap:** The protagonist reveals their power (e.g., buys the mall, reveals they are the CEO, or literally slaps the antagonist). This releases the potential energy as "Kinetic Catharsis."  
* **Best Practice:** The Plot Engine should schedule a "Face Slap" event every 5-8 episodes to release accumulated tension and reward the viewer for enduring the protagonist's suffering.32

## **Part III: The Opus 4.5 Plot Engine Architecture**

This section details the technical implementation of the dramaturgy principles using Anthropic’s Claude Opus 4.5 model. Opus 4.5 is uniquely suited for this task due to its massive context window (200k+ tokens), high reasoning capabilities (scoring \>80% on SWE-bench, indicating strong logical consistency), and the "effort" parameter which allows for deep narrative planning.5

### **3.1 System Architecture: The AI Showrunner**

The Plot Engine is not a single prompt; it is an agentic workflow managed by Opus 4.5. The architecture consists of four distinct modules, each utilizing different aspects of the model's capabilities:

1. **The Architect (Macro-Planner):** Generates the season bible, character webs, and overarching beat sheet. This module utilizes **High Effort** reasoning to ensure logical coherence across the season.6  
2. **The Scribe (Script Generator):** Converts beats into screenplay format, handling dialogue and visual direction. This utilizes **Medium Effort** to balance creativity with formatting constraints.  
3. **The Lorekeeper (Consistency Engine):** Manages the "Series Bible" using the long context window to ensure continuity over 100 episodes. It acts as the memory bank, preventing hallucinations.34  
4. **The Critic (Quality Assurance):** Reviews scripts against the "Hook Window" and "Cliffhanger" criteria, iteratively refining the output using "Chain of Density" prompting.33

### **3.2 The "Series Bible" and Context Engineering**

A major failure mode in AI storytelling is "catastrophic forgetting" or hallucination of facts over long narratives. Opus 4.5’s long context window allows us to load the entire season’s state into memory, but it requires structured data to be effective.34 We utilize an XML-based state machine to structure the prompt context, as Claude models are optimized to parse XML.

**The XML-Based State Machine:**

XML

\<series\_bible\>  
    \<premise\>  
        A downtrodden barista discovers she is the lost heiress to the Dragon Clan but must hide her identity to survive her jealous step-sister.  
    \</premise\>  
    \<characters\>  
        \<character id\="PROTAGONIST"\>  
            \<name\>Elara Vance\</name\>  
            \<archetype\>The Hidden Phoenix\</archetype\>  
            \<current\_status\>Employed at CoffeeShop, unaware of trust fund activation.\</current\_status\>  
            \<secret\>Possesses the Dragon Signet Ring (currently hidden in a shoebox).\</secret\>  
            \<relationships\>  
                \<rel target\="ANTAGONIST"\>Hated step-sister, bullied by her.\</rel\>  
                \<rel target\="LOVE\_INTEREST"\>Thinks he is a poor driver, actually a CEO.\</rel\>  
            \</relationships\>  
        \</character\>  
    \</characters\>  
    \<open\_loops\>  
        \<loop id\="1"\>Who sent the mysterious text in Ep 3?\</loop\>  
        \<loop id\="2"\>Will Elara make it to the gala on time?\</loop\>  
    \</open\_loops\>  
    \<narrative\_velocity\>  
        \<current\_bpm\>High\</current\_bpm\>  
        \<last\_hook\>Elara slapped by step-mother.\</last\_hook\>  
        \<required\_next\_beat\>Reversal/Vindication.\</required\_next\_beat\>  
    \</narrative\_velocity\>  
\</series\_bible\>

This dynamic XML structure is updated after every generated episode, ensuring that the **Lorekeeper** module always feeds the most current state to the **Scribe**.

### **3.3 Prompt Engineering for Opus 4.5**

To extract the highest quality narrative output, we must employ advanced prompt engineering techniques tailored to Opus 4.5's specific features.

#### **3.3.1 The "Effort" Parameter for Plotting**

Opus 4.5 introduces variable effort control. For the **Architect** module (plotting), we utilize **High Effort**. We need the model to reason through 100 episodes of cause-and-effect without generating plot holes. We explicitly ask the model to "think" before generating, activating its extended reasoning chains.6

**Prompt Strategy:**

* **High Effort:** Used for Season outlines, character arc design, solving plot holes, and resolving complex continuity issues.  
* **Medium Effort:** Used for Scene dialogue generation (to maintain flow and avoid over-thinking simple interactions) and formatting tasks.  
* **Low Effort:** Used for generating metadata, titles, and basic summaries.

#### **3.3.2 Chain of Density (CoD) for Beat Sheets**

To create tight, hook-filled episodes, we adapt the "Chain of Density" prompting technique. Instead of asking for a script immediately, we ask Opus to generate a recursive summary that increases in "event density" until the pacing matches the vertical format requirements.36

**System Prompt (The Architect):**

"You are an expert Showrunner for Vertical Micro-Dramas. Your goal is to maximize retention.  
Task: Generate a beat sheet for Episode 1\.  
Constraint: The episode is 90 seconds.  
Method:

1. Draft an initial outline.  
2. Identify moments of low tension (the 'mushy middle').  
3. Compress these moments or replace them with an 'Emotional Jolt' (a reveal, a betrayal, a slap).  
4. Ensure the first 5 seconds contain a 'Detonation' hook.  
5. Ensure the final 5 seconds contain a 'Paywall Cliffhanger'.  
6. Iterate 3 times to increase Event Density.  
7. Output the final, densest version."

### **3.4 The Generative Workflow (Step-by-Step)**

#### **Step 1: The "Engine" Definition**

Before writing scripts, the user defines the "Engine"—the central conflict generator that can sustain 100 episodes.12

* *Input:* "Genre: Contract Marriage. Tropes: Hidden Billionaire, Nasty Mother-in-Law."  
* *Opus Output:* A "Conflict Matrix" listing 50 potential obstacles (e.g., The Fake Pregnancy, The Ex-Girlfriend Returns, The Business Rival, The Kidnapping).

#### **Step 2: The Season Arc Generation**

Using the Conflict Matrix, Opus generates a "Macro-Beat Sheet" for the season, broken into 10-episode blocks.

* *Block 1 (Ep 1-10):* The Setup & The Contract. (Hook the user).  
* *Block 2 (Ep 11-20):* The First Threat (External).  
* *Block 3 (Ep 21-30):* The Deepening Feelings (Internal).  
* *Block X (Ep 90-100):* The Ultimate Climax & Resolution.

#### **Step 3: The Episode Script Generation (The Scribe)**

This module takes the specific beat for Episode X and converts it into a shooting script.

* **Visual Formatting:** The prompt must instruct Opus to use vertical-specific formatting.  
  * *Prompt:* "Write in Vertical Script Format. One line per action. Focus on facial cues. Use 'SPLIT SCREEN' for phone calls. Include 'TEXT OVERLAY' cues for internal thoughts or messages.".8

**Example Output (Opus 4.5 Generated):**

# **EPISODE 12: THE DNA TEST**

SCENE 1  
INT. HOSPITAL HALLWAY \- DAY  
**TEXT OVERLAY:** 3 Hours Until The Results...

CLOSE UP  
ELARA (20s, disheveled) paces. She bites her nail. A nervous twitch.  
**TEXT OVERLAY:** Does he know??

MID SHOT  
DAMIEN (30s, cold, expensive suit) walks around the corner.  
He holds a MANILA ENVELOPE.  
CLOSE UP  
Elara freezes. Her eyes widen.  
DAMIEN  
(Voice low, dangerous)  
You thought you could hide him from me?  
JUMP CUT  
Damien slams the envelope against the wall. WHAM\!  
EXTREME CLOSE UP  
Damien's eyes. Furious.  
DAMIEN  
Open it.  
CLOSE UP \- HANDS  
Elara’s shaking hands reach for the envelope.  
She pulls out the paper.  
POV \- ELARA  
The document reads: PATERNITY CONFIRMED: 99.9%  
CLOSE UP  
Elara looks up, tears in her eyes.  
But Damien is SMIRKING.  
DAMIEN  
Too bad that's not the only secret I found.  
BLACKOUT  
TEXT OVERLAY: UNLOCK EPISODE 13 TO SEE WHAT HE FOUND

## **Part IV: Practical Implementation & Case Studies**

### **4.1 Case Study: Deconstructing "The Double Life of My Billionaire Husband"**

To validate the Plot Engine's parameters, we analyze a market leader: *The Double Life of My Billionaire Husband*, a seminal work in the vertical genre.17

**Episode Analysis:**

* **The Hook (Ep 1):** Immediate crisis. The mother is dying, money is needed. The protagonist kneels to beg. This establishes high emotional stakes instantly.  
* **The Catalyst (Ep 2):** The "Deal with the Devil." The step-sister forces her to marry a "prisoner" (actually the billionaire) in exchange for money. This establishes the central premise and the "Irony Gap."  
* **The Reversal (Ep 3-5):** She meets the "prisoner." He is handsome, not scary. But she still thinks he is poor.  
* **The Engine:** The disparity between his *true status* (Billionaire) and her *perceived status* of him (Poor Convict) drives 50 episodes of dramatic irony. Every time someone mocks him, the audience knows the truth, creating anticipation for the reveal.

Applying the Plot Engine:  
If we were to recreate this using the Opus 4.5 Plot Engine, we would define the Irony Gap in the Series Bible:  
\<irony\_gap\>Protagonist thinks Husband is Poor; Audience knows Husband is Rich.\</irony\_gap\>  
The engine would then be instructed to generate scenes that threaten to close this gap (e.g., he almost uses his Black Card) but then widen it again (e.g., he says he found the card on the ground). This demonstrates the engine's ability to maintain narrative tension through state management.

### **4.2 Scripting for the "Silent Scroll"**

A critical, often overlooked aspect of vertical drama is that many users watch content on mute. The script must be intelligible through visuals and text overlays alone.13 The Plot Engine must therefore include specific instructions for "Silent Storytelling."

* **Text Overlays as Subtext:** Use on-screen text to reveal inner thoughts that contradict spoken dialogue.  
  * *Dialogue:* "I'm fine."  
  * *Overlay:* "I'm pregnant with his brother's baby."  
* **Visual Tells:** Give characters distinct visual props (e.g., a ring that glows, a scar that throbs) to communicate state changes without audio cues.  
* **Visual-First Dialogue:** Dialogue should be short (under 10 words) and visually anchored. Instead of saying "I am angry," the script should direct the actor to *throw a vase*.

### **4.3 Pattern Interrupt Implementation in Scripts**

To keep the "Retention Rate" high, the Plot Engine should inject random "Pattern Interrupts" into the script instructions.29

* *Prompt Instruction:* "In the middle block of the episode (sec 30-45), introduce a sudden visual or tonal shift. Example: The lights go out, a glass shatters, or the genre briefly shifts from romance to horror."  
* *Rationale:* This prevents the viewer from becoming comfortable and predicting the flow of the episode. Comfort leads to scrolling; unease leads to watching.

## **Part V: Future Horizons and Recommendations**

### **5.1 The Multimodal Future**

The Plot Engine described here is text-based, but the future of vertical drama lies in multimodal generation. As models like Opus 4.5 integrate with video generation tools (e.g., Sora, Runway), the "Scribe" module will evolve into a "Director" module, generating not just text scripts but fully realized storyboards, shot lists, and potentially even final video output.40

### **5.2 Interactive and Branching Narratives**

The vertical format is ripe for interactivity. Future iterations of the Plot Engine could generate branching narratives where the audience votes on the outcome of a cliffhanger (e.g., "Should she slap him or kiss him?"). This would require the Series Bible to manage multiple potential timelines, a task well-suited for the massive context window of Opus 4.5.41

### **5.3 Best Practices for Creators**

1. **Start with the Thumbnail:** Before writing the script, generate the "Thumbnail Image" concept for the episode. (e.g., "Wife holding pregnancy test, Husband kissing mistress"). Write the episode to *justify* that image.  
2. **Optimize for the Swipe:** Use Opus 4.5 to simulate the audience reaction. "Read this script. At what second mark would a Gen Z user get bored? Suggest a pattern interrupt for that moment."  
3. **The "3-Episode Rule":** In vertical apps, the first few episodes are free. The hook at the end of the last free episode (usually Ep 5 or 10\) must be the strongest in the series. Structure the macro-beat sheet to peak at this exact moment.

## **Conclusion**

The vertical micro-drama is not a passing fad but a distinct evolution of visual storytelling, optimized for the neurology of the mobile user. It requires a fusion of aggressive retention psychology, rigorous narrative structure, and advanced computational tools. By utilizing the reasoning, context, and effort capabilities of Claude Opus 4.5, creators can build a sophisticated Plot Engine that acts as a tireless showrunner, generating high-velocity, high-retention content at scale. The key to success lies not in the mere generation of text, but in the architecture of suspense—the relentless opening of loops that keeps the world swiping.

## ---

**Appendix A: Opus 4.5 System Prompts**

### **A.1 The Architect (Season Planner)**

**Role:** You are the Lead Showrunner for a top-tier Vertical Drama studio (ReelShort/DramaBox). Your expertise lies in High-Retention Storytelling, Dopamine Loops, and Cliffhanger Economics.

**Current Project:** \[Insert Logline\]

**TASK:** Generate a 10-Episode Block Outline (Ep 1-10).

**CONSTRAINTS:**

1. **Pacing:** Fast. No slow setups. Start *in media res*.  
2. **Structure:** Ep 1 must have a "Detonation Hook" in the first 10 seconds.  
3. **Ending:** Every episode MUST end on a cliffhanger (Revelation, Danger, or Reversal).  
4. **Tropes:** Lean heavily into genre tropes (e.g., The Face Slap, The Secret Identity).

**OUTPUT FORMAT:**

* Episode Number  
* The Hook (0-15s)  
* The Turn (15-60s)  
* The Cliffhanger (60-90s)  
* Key Visual/Text Overlay

### **A.2 The Scribe (Script Writer)**

**Role:** You are a Vertical Script Specialist. You write for the 9:16 screen.

**Input:** Episode Beat Sheet

**GUIDELINES:**

1. **VISUALS FIRST:** Focus on facial expressions (CU, ECU) and physical actions.  
2. **DIALOGUE:** Sparse, punchy, conflict-heavy. No monologues.  
3. **TEXT OVERLAYS:** Use them to show inner thoughts or exposition.  
4. **FORMATTING:** Use Markdown. Bold Scene Headings.  
5. **SPLIT SCREEN:** Use when characters are separated but connected emotionally.

**Task:** Write the script for \[Episode X\].

#### **Источники**

1. Stop Calling Vertical Dramas “TikTok Clips”: Anatomy of a New Medium | by Real Reel, дата последнего обращения: декабря 22, 2025, [https://medium.com/real-reel/stop-calling-vertical-dramas-tiktok-clips-anatomy-of-a-new-medium-f2d7aa049ec9](https://medium.com/real-reel/stop-calling-vertical-dramas-tiktok-clips-anatomy-of-a-new-medium-f2d7aa049ec9)  
2. Clickbait titles and cliffhangers: the mini TV serials capturing phone audiences | Drama | The Guardian, дата последнего обращения: декабря 22, 2025, [https://www.theguardian.com/tv-and-radio/2025/apr/04/tv-serials-vertical-drama-phones-grip-viewers](https://www.theguardian.com/tv-and-radio/2025/apr/04/tv-serials-vertical-drama-phones-grip-viewers)  
3. TikTok Impact on Attention and Memory | Holy Family University, дата последнего обращения: декабря 22, 2025, [https://www.holyfamily.edu/about/news-and-media/hfu-blog-network/tiktok-impact-attention-and-memory](https://www.holyfamily.edu/about/news-and-media/hfu-blog-network/tiktok-impact-attention-and-memory)  
4. TikTok Brain: Understanding the Impact on Modern Attention Spans, дата последнего обращения: декабря 22, 2025, [https://renucounselling.ca/tiktok-brain/](https://renucounselling.ca/tiktok-brain/)  
5. Introducing Claude Opus 4.5 in Microsoft Foundry | Microsoft Azure Blog, дата последнего обращения: декабря 22, 2025, [https://azure.microsoft.com/en-us/blog/introducing-claude-opus-4-5-in-microsoft-foundry/](https://azure.microsoft.com/en-us/blog/introducing-claude-opus-4-5-in-microsoft-foundry/)  
6. What's new in Claude 4.5, дата последнего обращения: декабря 22, 2025, [https://platform.claude.com/docs/en/about-claude/models/whats-new-claude-4-5](https://platform.claude.com/docs/en/about-claude/models/whats-new-claude-4-5)  
7. Vertical Screenwriting by Nikki April Lee \- Stage 32, дата последнего обращения: декабря 22, 2025, [https://new-cdn-origin.stage32.com/lounge/screenwriting/Vertical-Screenwriting](https://new-cdn-origin.stage32.com/lounge/screenwriting/Vertical-Screenwriting)  
8. Verticals, Part 1: Writing Them \- Script Gods Must Die, дата последнего обращения: декабря 22, 2025, [https://www.scriptgodsmustdie.com/2025/01/verticals-part-1-writing-them/](https://www.scriptgodsmustdie.com/2025/01/verticals-part-1-writing-them/)  
9. The TikTok Effect: Have We Lost Our Ability to Pay Attention? \- Media Marketing, дата последнего обращения: декабря 22, 2025, [https://www.media-marketing.com/en/opinion/the-tiktok-effect-have-we-lost-our-ability-to-pay-attention/](https://www.media-marketing.com/en/opinion/the-tiktok-effect-have-we-lost-our-ability-to-pay-attention/)  
10. What is the Best TikTok Video Length? \- Neal Schaffer, дата последнего обращения: декабря 22, 2025, [https://nealschaffer.com/tiktok-video-length/](https://nealschaffer.com/tiktok-video-length/)  
11. The Anatomy of a Vertical Drama Script | by Real Reel \- Medium, дата последнего обращения: декабря 22, 2025, [https://medium.com/real-reel/the-anatomy-of-a-vertical-drama-script-edcb43d139bb](https://medium.com/real-reel/the-anatomy-of-a-vertical-drama-script-edcb43d139bb)  
12. Writing for Verticals: How to Break Into the New Format Producers Want \- InkTip, дата последнего обращения: декабря 22, 2025, [https://www.inktip.com/article\_single.php?a\_id=259](https://www.inktip.com/article_single.php?a_id=259)  
13. дата последнего обращения: декабря 22, 2025, [https://filmthreat.com/features/what-are-the-characteristics-of-vertical-micro-dramas-key-insights-on-length-and-format/\#:\~:text=Vertical%20micro%20dramas%20are%20short,one%20episode%20to%20the%20next.](https://filmthreat.com/features/what-are-the-characteristics-of-vertical-micro-dramas-key-insights-on-length-and-format/#:~:text=Vertical%20micro%20dramas%20are%20short,one%20episode%20to%20the%20next.)  
14. What Are The Characteristics Of Vertical Micro Dramas: Key Insights On Length And Format, дата последнего обращения: декабря 22, 2025, [https://filmthreat.com/features/what-are-the-characteristics-of-vertical-micro-dramas-key-insights-on-length-and-format/](https://filmthreat.com/features/what-are-the-characteristics-of-vertical-micro-dramas-key-insights-on-length-and-format/)  
15. The Rise of Vertical Mini-Dramas: What Marketers and Creators Can Learn \- AI Video Cut, дата последнего обращения: декабря 22, 2025, [https://www.aivideocut.com/blog/the-rise-of-vertical-mini-dramas](https://www.aivideocut.com/blog/the-rise-of-vertical-mini-dramas)  
16. Top 20 Microdrama (Short Drama) Apps Platforms \- Mbrella Films, дата последнего обращения: декабря 22, 2025, [https://mbrellafilms.com/insights/best-microdrama-short-drama-platforms/](https://mbrellafilms.com/insights/best-microdrama-short-drama-platforms/)  
17. The Double Life of My Billionaire Husband Full Episodes | ReelShort, дата последнего обращения: декабря 22, 2025, [https://www.reelshort.com/full-episodes/the-double-life-of-my-billionaire-husband-65a8cec883959aedd8001107](https://www.reelshort.com/full-episodes/the-double-life-of-my-billionaire-husband-65a8cec883959aedd8001107)  
18. The Double Life of My Billionaire Husband Movie Exclusive on ReelShort | Watch Now, дата последнего обращения: декабря 22, 2025, [https://www.youtube.com/watch?v=80RKGfvLr-A](https://www.youtube.com/watch?v=80RKGfvLr-A)  
19. Contract Lovers Movie Collection \- ReelShort, дата последнего обращения: декабря 22, 2025, [https://www.reelshort.com/tags/story-beats/contract-lovers-movies-676d210e4582b53a14081ae7](https://www.reelshort.com/tags/story-beats/contract-lovers-movies-676d210e4582b53a14081ae7)  
20. Love After Marriage Movie Collection | ReelShort, дата последнего обращения: декабря 22, 2025, [https://www.reelshort.com/tags/story-beats/love-after-marriage-movies-676d210e4582b53a14081ae8](https://www.reelshort.com/tags/story-beats/love-after-marriage-movies-676d210e4582b53a14081ae8)  
21. I Watched Over 1200 Episodes of ReelShort Dramas—Here's My Picks for What to Watch, дата последнего обращения: декабря 22, 2025, [https://www.fanficable.com/post/i-watched-over-1200-episodes-of-reelshort-dramas-here-s-my-picks-for-what-to-watch](https://www.fanficable.com/post/i-watched-over-1200-episodes-of-reelshort-dramas-here-s-my-picks-for-what-to-watch)  
22. Reborn to Revenge Rampantly Full Episodes \- ReelShort, дата последнего обращения: декабря 22, 2025, [https://www.reelshort.com/full-episodes/reborn-to-revenge-rampantly-6704fb7ff688b25e4d07839e](https://www.reelshort.com/full-episodes/reborn-to-revenge-rampantly-6704fb7ff688b25e4d07839e)  
23. Plotting Revenge: Using a Masterplot \- WriteOnSisters.com, дата последнего обращения: декабря 22, 2025, [http://writeonsisters.com/writing-craft/plotting-revenge-using-a-masterplot/](http://writeonsisters.com/writing-craft/plotting-revenge-using-a-masterplot/)  
24. Save the Cat Beat Sheet Explained \[with FREE Template\] \- StudioBinder, дата последнего обращения: декабря 22, 2025, [https://www.studiobinder.com/blog/save-the-cat-beat-sheet/](https://www.studiobinder.com/blog/save-the-cat-beat-sheet/)  
25. How do we use "SAVE THE CAT" for a story of a YouTube video, where we have such a short time to show everything? : r/writing \- Reddit, дата последнего обращения: декабря 22, 2025, [https://www.reddit.com/r/writing/comments/1cyx53s/how\_do\_we\_use\_save\_the\_cat\_for\_a\_story\_of\_a/](https://www.reddit.com/r/writing/comments/1cyx53s/how_do_we_use_save_the_cat_for_a_story_of_a/)  
26. Save the Cat Deep Dive: Full Beat Sheet Example \- YouTube, дата последнего обращения: декабря 22, 2025, [https://www.youtube.com/watch?v=gbK04vGjAxs](https://www.youtube.com/watch?v=gbK04vGjAxs)  
27. Dan Harmon Story Circle: The 8-Step Storytelling Shortcut \- Reedsy, дата последнего обращения: декабря 22, 2025, [https://reedsy.com/blog/guide/story-structure/dan-harmon-story-circle/](https://reedsy.com/blog/guide/story-structure/dan-harmon-story-circle/)  
28. Storytelling Guide: Dan Harmon's Story Circle Method Explained \- StudioBinder, дата последнего обращения: декабря 22, 2025, [https://www.studiobinder.com/blog/dan-harmon-story-circle/](https://www.studiobinder.com/blog/dan-harmon-story-circle/)  
29. Pattern interrupts: Simple video tricks that stop the scroll \- Inceptly, дата последнего обращения: декабря 22, 2025, [https://inceptly.com/simple-video-tricks-that-stop-the-scroll/](https://inceptly.com/simple-video-tricks-that-stop-the-scroll/)  
30. Pattern Interrupt Marketing, What Is It? \- Open Source CEO by Bill Kerr, дата последнего обращения: декабря 22, 2025, [https://www.opensourceceo.com/p/pattern-interrupt-marketing](https://www.opensourceceo.com/p/pattern-interrupt-marketing)  
31. Short, Absurd, and Addictive: Welcome to the Micro-Drama Nation | The World of Chinese, дата последнего обращения: декабря 22, 2025, [https://www.theworldofchinese.com/2025/09/welcome-to-the-micro-drama-nation-china/](https://www.theworldofchinese.com/2025/09/welcome-to-the-micro-drama-nation-china/)  
32. Clichés in the apps' short dramas. : r/CDrama \- Reddit, дата последнего обращения: декабря 22, 2025, [https://www.reddit.com/r/CDrama/comments/1d3zr90/clich%C3%A9s\_in\_the\_apps\_short\_dramas/](https://www.reddit.com/r/CDrama/comments/1d3zr90/clich%C3%A9s_in_the_apps_short_dramas/)  
33. Introducing Claude Opus 4.5 \- Anthropic, дата последнего обращения: декабря 22, 2025, [https://www.anthropic.com/news/claude-opus-4-5](https://www.anthropic.com/news/claude-opus-4-5)  
34. Claude Opus 4.5: What Changed and What It Means for Builders | by Generative AI, дата последнего обращения: декабря 22, 2025, [https://medium.com/@genai.works/claude-opus-4-5-what-changed-and-what-it-means-for-builders-9c5ca8f1fd79](https://medium.com/@genai.works/claude-opus-4-5-what-changed-and-what-it-means-for-builders-9c5ca8f1fd79)  
35. Long context prompting tips \- Claude Docs, дата последнего обращения: декабря 22, 2025, [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/long-context-tips](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/long-context-tips)  
36. Chain of Density (CoD) \- Learn Prompting, дата последнего обращения: декабря 22, 2025, [https://learnprompting.org/docs/advanced/self\_criticism/chain-of-density](https://learnprompting.org/docs/advanced/self_criticism/chain-of-density)  
37. Using AI for Series Bibles: How I Finally Keep My Books Straight \- Future Fiction Academy, дата последнего обращения: декабря 22, 2025, [https://futurefictionacademy.com/using-ai-for-series-bibles/](https://futurefictionacademy.com/using-ai-for-series-bibles/)  
38. Prompt engineering techniques and best practices: Learn by doing with Anthropic's Claude 3 on Amazon Bedrock | Artificial Intelligence, дата последнего обращения: декабря 22, 2025, [https://aws.amazon.com/blogs/machine-learning/prompt-engineering-techniques-and-best-practices-learn-by-doing-with-anthropics-claude-3-on-amazon-bedrock/](https://aws.amazon.com/blogs/machine-learning/prompt-engineering-techniques-and-best-practices-learn-by-doing-with-anthropics-claude-3-on-amazon-bedrock/)  
39. Could Chain of Density Prompts be Used for Finding Aids? \- FromThePage Blog, дата последнего обращения: декабря 22, 2025, [https://content.fromthepage.com/could-chain-of-density-prompts-be-used-for-finding-aids/](https://content.fromthepage.com/could-chain-of-density-prompts-be-used-for-finding-aids/)  
40. How I Make Faceless BIBLE ANIMATED Story Videos Using AI TOOLS ONLY\! ($500/Day\!), дата последнего обращения: декабря 22, 2025, [https://www.youtube.com/watch?v=5ZJ3o7FEQvQ](https://www.youtube.com/watch?v=5ZJ3o7FEQvQ)  
41. The 8 Best Short Drama Apps in 2025 \- Tencent EdgeOne, дата последнего обращения: декабря 22, 2025, [https://edgeone.ai/blog/details/best-short-drama-apps](https://edgeone.ai/blog/details/best-short-drama-apps)