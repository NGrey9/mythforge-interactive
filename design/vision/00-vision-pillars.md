# Project: Iron Staff — Creative Vision & Design Pillars (Milestone 0)

> **Document Owner:** `game-director` (Creative & Game Director — MythForge Interactive)  
> **Document Path:** `design/vision/00-vision-pillars.md`  
> **Status:** `LOCKED — MILESTONE 0 SOURCE OF TRUTH (v1.0)`  
> **Target Year 1 Deliverable:** One AAA-caliber **10–15 Minute Playable Vertical Slice** (Unreal Engine 5, PC Windows / Steam Demo & Epic MegaGrants `$5,000–$75,000` Submission)  
> **Hard Constraints:** **$0 Out-of-Pocket Budget** · **100% Cloud-First Workflow** · **60 FPS Precision Combat Target**

---

## 1. Studio North Star & Non-Negotiable Production Guardrails

**MythForge Interactive** is building **Project: Iron Staff**, a mythological dark-fantasy third-person Action RPG vertical slice in the mechanical lineage of *Black Myth: Wukong* and *Sekiro: Shadows Die Twice*.

To survive as a lean bootstrapped studio and win **Epic MegaGrants** + **Steam Demo** traction within **12 months**, every creative and technical decision obeys four studio laws:

1. **Vertical Slice Discipline:** Year 1 ships **ONE unforgettable 10–15 minute slice** (1 Mountain Shrine Approach + 1 Core Iron Staff Martial System + 1 Two-Phase Guardian Boss). We choose 15 minutes of AAA polish over 40 hours of mediocre sprawl.
2. **Hard `$0` Out-of-Pocket Rule:** Zero paid plugins, zero paid asset packs, zero paid mocap, zero paid cloud upgrades. Approved free stack only: **Unreal Engine 5**, **GitHub Codespaces (`$0` cap)**, **GitHub Pages**, **Diversion (100 GB Free UE5 VCS)**, **Kaggle Notebooks (30 hrs/week NVIDIA T4 x2)**, **AWS Free Plan (`$100` credits + `ue5-zero-overage-guardrails` — never upgrade to Paid Plan)**, **Blender**, **Fab / Quixel Megascans / Paragon Free**, **MetaHuman**, **Mixamo / Cascadeur Free**, **FMOD Indie Free / UE5 MetaSounds**, **Sonniss GDC & CC0 Audio**.
3. **Protect the Local Workstation:** Heavy 3D rendering, Cycles baking, mesh/texture processing, and batch builds run exclusively in the Cloud (Kaggle GPU / Codespaces / guardrailed Free AWS), protecting the thin-and-light local laptop (Ryzen 7 8845H, 16 GB RAM, iGPU 780M).
4. **Precision 60 FPS Baseline:** All combat timing is authored at `60 FPS` (`1 frame = 16.67 ms`) with strict Gamepad + Mouse/Keyboard input parity.

---

## 2. High Concept & Player Fantasy (100% Original, Commercially Safe IP)

### 2.1 Elevator Pitch
> **Project: Iron Staff** is a high-stakes Eastern dark-fantasy Action RPG where you wield a soul-quenched **Iron Staff** to breach a forsaken mountain sanctuary—mastering stance-shifting martial cadence, split-second Perfect Dodges, and posture-breaking finishers against an ancient bronze-and-cinder Temple Guardian.

### 2.2 Original Mythic Identity (Commercial IP Safety Charter)
To guarantee **100% commercial safety** for Steam release, Epic MegaGrants, and publisher pitches, all lore, character names, symbols, and iconography are **strictly original**—inspired by classical Eastern/Southeast Asian mountain-spirit folklore, ancient bronze bell-casting rituals, and monastic martial discipline, with **zero copyrighted elements or direct character copies** from *Journey to the West*, *Black Myth: Wukong*, or *Sekiro*.

| IP Element | Original Concept (Vertical Slice Seed) | Visual & Tone Anchors |
| :--- | :--- | :--- |
| **World Seed** | **The Sundered Kiln (*Sơn Linh Cổ Tự*):** Centuries ago, the Furnace Monks forged resonant Spirit-Iron relics to seal volcanic mountain calamities beneath cliffside bronze shrines. Now the ancient seal cracks, leaking blackened **Cinder Blight (*Hắc Hỏa*)** that warps silent temple wardens into wrathful colossi. | Weathered volcanic basalt, oxidized verdigris bronze, crimson lacquer seals, drifting mountain mist, glowing ash embers. |
| **Protagonist** | **The Ashen Disciple (*Tàn Đồ*):** A masked, nameless pilgrim-martialist entrusted with an ancestral **Quenched Iron Staff (*Thiết Côn*)** bound with bronze resonance rings. Grounded, disciplined, agile—wins through poise and timing, never flashy superhero excess. | Torn dark indigo/ash monastic wraps, lacquered wood/iron vambraces, weighted iron staff with glowing ember-etched seams when Focus charges. |
| **Vertical Slice Boss** | **The Cinder-Bell Warden (*Chung Linh Hộ Pháp*):** A towering ancient temple guardian armored in cracked basalt slabs and oxidized bronze, wielding a massive **Ritual Bell-Halberd / Censer-Mace**. Bound to guard the fractured sanctuary seal even in corruption. | **Phase 1:** Disciplined ceremonial swings, deep bronze resonance shockwaves. **Phase 2:** Shatters stone faceplate to unseal blazing Cinder Flame within its hollow torso, adding delayed feints and ash-ember floor hazards. |
| **Regular Enemies (Strict Cap = 2)** | 1. **Stone-Ash Footman (*Thạch Binh*):** Rigid melee sentinel teaching spacing, Light chains, and Poise Break.<br>2. **Ember-Chanter (*Hỏa Chú Sư*):** Ranged ash-bolt acolyte teaching target priority and Perfect Dodge timing under pressure. | Modular weathered bronze/stone silhouettes readable at 15+ meters against foggy shrine stonework. |

### 2.3 Core Player Fantasy (3 Emotions We Deliver in 15 Minutes)
1. **Weighted Martial Poise (*Uy Lực Võ Đạo*):** Every staff strike has audible iron heft, brief tactile hitstop, dust/spark impact, and deliberate animation commitment.
2. **Razor-Edge Defiance (*Lưỡi Dao Sinh Tử*):** Slipping past a giant bronze sweep on the exact impact frame to trigger an **Ink-Ember Afterimage Perfect Dodge**—or cracking a colossus's guard with a fully charged **Breaker Stance Finisher**—turns dread into intoxicating mastery.
3. **Sacred Dread (*Uy Nghiêm Cổ Tự*):** Climbing a silent, mist-drenched mountain sanctuary where cracked bells, burnt incense, and colossal stone silhouettes tell a tragic myth without a single bloated exposition dump.

---

## 3. The 4 Unbreakable Design Pillars

Every mechanic, asset, encounter, sound cue, and UI element **MUST** reinforce at least one Pillar below. If a proposed feature fails the Pillar test, it is **CUT**.

### Pillar 1 — Weighted Martial Rhythm (*Nhịp Điệu Võ Đạo Có Sức Nặng*)
*Combat is a crisp, rhythmic dialogue of stance switching, deliberate spacing, and decisive counters locked at 60 FPS—never floaty hack-and-slash.*

| Department | Mandatory **DO** Test | Mandatory **DON'T** Test |
| :--- | :--- | :--- |
| **Combat** | Cap kit to **1 iconic Iron Staff** with **2 distinct Stances** (*Swift Stance* for rapid Focus gain; *Breaker Stance* for heavy Poise-shattering finishers), Light Combo, Heavy Focus Spender, Perfect Dodge (Afterimage + Stamina refund + Focus burst), and timed Staff Deflect. | Don't add multiple weapon classes, ranged bows, stealth backstab systems, or bloated magic spell wheels. |
| **Gameplay / AI** | Enforce 60 FPS frame-accurate hitboxes, `150–200 ms` input buffering, `40–90 ms` hitstop scaling, clean Dodge/Heavy cancel windows, and fair anti-gank enemy attack tokens. | Don't allow mushy animation locks without cancel rules, rubber-banding boss tracking, or zero-telegraph instant hits. |
| **Level** | Calibrate every combat space to UE5 cm metrics (`Player 180 cm`, `Dodge 350 cm`, `Corridor >= 400 × 450 cm`, `Boss Arena 3400–4000 cm` diameter) with zero camera-clipping corners. | Don't place knee-high debris, narrow archways, or snagging pillars inside active combat footprints. |
| **Audio / UI** | Make every iron impact, bronze deflect clang, Perfect Dodge chime, and Poise Break sub-drop unmistakable by ear and clean peripheral HUD cues (`< 8%` screen footprint). | Don't flood the screen with floating DPS spreadsheets, combo-letter grades, or busy skill hotbars. |

---

### Pillar 2 — Fair Mastery Over Attrition (*Thử Thách Công Bằng, Không Bắt Nạt*)
*Every death must instantly teach the player what went wrong and how to triumph next run. Difficulty comes from readable patterns and smart Phase 2 escalation—never cheap jank, HP sponges, or punishing runbacks.*

| Department | Mandatory **DO** Test | Mandatory **DON'T** Test |
| :--- | :--- | :--- |
| **Combat** | Guarantee clear visual + audio telegraphs (`>= 300–550 ms` on heavy/lethal attacks; distinct audio sting + visual cue on unblockables), clear Punish Windows, and a tuned `3–5 min` skilled Boss clear. | Don't ship `< 250 ms` unreactable damage, infinite stunlock exploits, unavoidable full-arena AoEs, or stamina deadlocks. |
| **Level** | Place an unlockable **One-Way Shortcut Gate** in Zone C guaranteeing a **`<= 15 second` Boss retry runback** from the Shrine Checkpoint with zero forced mob fights. | Don't force tedious 90-second runbacks, cheap off-camera cliff ambushes, or trap corners in the Boss Arena. |
| **Audio / UI** | Pair every unblockable/heavy telegraph with **multi-sensory colorblind-safe cues** (distinct silhouette flash + pitch-rising audio cue, never red-vs-green alone) plus full Gamepad & KBM parity. | Don't require uncomfortable finger-claw grips to dodge while rotating the camera. |
| **QA** | Gate every milestone on automated verification catching infinite stunlocks, broken hitboxes, and arena metric mismatches as `P0 Blockers`. | Don't sign off on "it feels mostly okay" without frame-data math and edge-case testing. |

---

### Pillar 3 — Mythic Restraint & Atmospheric Spectacle (*Uy Nghiêm Cổ Tự — Ít Mà Chất*)
*Deliver unforgettable AAA mythological gravity through monumental architecture, moody volumetric lighting, resonant acoustics, and poetic economy—Show, Don't Tell.*

| Department | Mandatory **DO** Test | Mandatory **DON'T** Test |
| :--- | :--- | :--- |
| **Narrative** | Deliver lore through environmental storytelling props, 3 concise poetic Bestiary entries, and **`<= 8` total spoken/subtitled lines** across the whole slice—anchored by **1 killer `15–25s` seamless Boss Intro**. | Don't write 10-minute mocap cutscenes, branching dialogue trees, lore codex novels, or chatty companion NPCs. |
| **Level** | Frame an iconic **Zone A Sightline Vista** pointing straight at the towering Bell Shrine so architecture, torchlight, and fog guide the Golden Path naturally. | Don't add glowing MMO ground trails, minimaps, or ugly floating objective arrows. |
| **Tech Art / Audio** | Concentrate craft into focal moments: Lumen torch/fog contrast, crisp Niagara ember/ink trails, modular Megascans basalt/bronze shrine kit, and FMOD adaptive percussion/strings boss score. | Don't dilute effort building 15 bespoke throwaway props seen for 2 seconds in a side hallway. |

---

### Pillar 4 — Zero-Budget AAA Craft & Cloud Discipline (*Chuẩn AAA Với Ngân Sách $0 & Quy Trình Cloud*)
*Every creative decision must be ruthlessly engineered to ship in 12 months at **$0 out-of-pocket**, leveraging cloud GPU automation and modular asset reuse without stressing the local laptop.*

| Department | Mandatory **DO** Test | Mandatory **DON'T** Test |
| :--- | :--- | :--- |
| **All Design** | Author contract-first, machine-readable specs (`JSON` frame data, `blockout-coordinates.json`, `sfx-manifest.json`, EN/VI localization keys) so Engineering and Tech Art automate cleanly. | Don't hand off vague prose specs that trigger weeks of rework across departments. |
| **Tech Art / Prod** | Build on 100% free legal pipelines (Fab/Megascans/Paragon free, Cascadeur/Mixamo free, Blender `bpy` scripts on Kaggle T4 x2, Sonniss GDC / CC0 audio, FMOD Indie Free / MetaSounds). | Don't recommend paid UE Marketplace packs, paid sound banks, paid AI subscriptions, or upgrading AWS to Paid Plan. |
| **QA / Tech Art** | Hold strict real-time targets: **`60 FPS` (`16.6 ms` frame budget)**, **`< 6 GB` VRAM**, **`<= 1,500` draw calls**, `1K/2K` textures, and zero heavy local laptop renders. | Don't blow VRAM with raw 8K textures or unoptimized Nanite/Niagara overdraw that tanks Steam Demo hardware. |

---

## 4. Feature-to-Pillar Mapping Matrix

Every planned Vertical Slice feature maps explicitly to our Design Pillars. **Zero orphan features are permitted.**

| Core Vertical Slice Feature | Pillar 1 (Rhythm) | Pillar 2 (Fair Mastery) | Pillar 3 (Mythic Restraint) | Pillar 4 ($0 Cloud Craft) | Primary Owner | Target Milestone |
| :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| Iron Staff Core Kit (Light Chain + 2 Stances + Heavy Focus Spender) | **Primary** | Secondary | — | Secondary | `combat-systems-designer` / `gameplay-programmer` | Q1 Spec → Q2 Greybox |
| Perfect Dodge (Ink-Ember Afterimage + Stamina Refund + Focus Burst) | **Primary** | **Primary** | Secondary | — | `combat-systems-designer` / `gameplay-programmer` | Q1 Spec → Q2 Greybox |
| Timed Staff Deflect & Enemy Poise/Stagger System | **Primary** | **Primary** | — | — | `combat-systems-designer` / `gameplay-programmer` | Q1 Spec → Q2 Greybox |
| Healing Gourd (3 Charges, Refilled at Shrine Checkpoint) | Secondary | **Primary** | Secondary | — | `combat-systems-designer` / `audio-ui-director` | Q2 Greybox |
| 4-Zone Mountain Shrine Level + Vista Sightline + `<= 15s` Shortcut | Secondary | **Primary** | **Primary** | Secondary | `level-designer` / `technical-artist` | Q1 Layout → Q2 Greybox → Q3 Art |
| 2 Regular Enemy Archetypes (Stone-Ash Footman + Ember-Chanter) | Secondary | **Primary** | — | **Primary** | `combat-systems-designer` / `ai-boss-programmer` | Q2 Greybox → Q3 Art |
| 2-Phase Guardian Boss (*The Cinder-Bell Warden*) + StateTree AI | **Primary** | **Primary** | **Primary** | — | `combat-systems-designer` / `ai-boss-programmer` | Q1 Spec → Q2 Greybox → Q3 Polish |
| 15–25s Seamless Boss Intro Cutscene & Environmental Lore Props | — | — | **Primary** | **Primary** | `narrative-world-designer` / `technical-artist` | Q1 Script → Q3 Sequencer |
| Ink-and-Gold Minimalist HUD (`< 8%` screen) + Gamepad/KBM Parity | Secondary | **Primary** | **Primary** | — | `audio-ui-director` / `gameplay-programmer` | Q1 Wireframe → Q3 Polish |
| FMOD / MetaSounds Adaptive Combat Audio & Boss Music Layers | **Primary** | **Primary** | **Primary** | **Primary** | `audio-ui-director` | Q1 Arch → Q3 Integration |
| Cloud Blender (`bpy`) Kaggle T4 x2 Pipeline & Automated QA Checks | — | Secondary | — | **Primary** | `technical-artist` / `qa-performance-engineer` | Q1–Q4 Continuous |

---

## 5. Core Player Loops (Measurable & Testable)

### 5.1 The 30-Second Martial Combat Loop (Micro Loop)
Every 30 seconds of active combat cycles through 5 crisp, high-agency beats where players earn offense through disciplined defense:

```mermaid
flowchart LR
    A["1. Read & Space (0-5s)\nLock-on, read silhouette & audio telegraph"] --> B["2. Defend / Evade (5-10s)\nPerfect Dodge (Afterimage + Stamina) OR Staff Deflect"]
    B --> C["3. Build Focus (10-18s)\nSwift Stance Light Combo -> Fill 1-3 Focus Pips"]
    C --> D["4. Commit & Break (18-25s)\nSwitch to Breaker Stance -> Heavy Focus Finisher -> Poise Break"]
    D --> E["5. Punish / Reset (25-30s)\nBurst damage or tactical Gourd Heal -> Re-establish spacing"]
    E --> A
```

**Measurable Micro-Loop Targets:**
- **Decision Cadence:** 1 meaningful defensive or offensive timing call every `2.5–4.5 seconds`.
- **Risk-Reward Engine:** Playing purely defensively yields slow progress; landing **Perfect Dodges** and **Swift Chains** accelerates Focus Pips (`0 → 3`), unlocking **Breaker Stance Finishers** that shatter Boss Poise for massive tactile payoff.
- **No Degenerate Loops:** Stamina regeneration (`delay + rate`) prevents endless dodge-spam; enemy attack tokens and recovery rules prevent infinite player stunlocks.

---

### 5.2 The 10–15 Minute Vertical Slice Loop (Macro Loop)
The entire demo flows as one seamless dramatic crescendo—no loading screens, no tutorial pop-up walls, no filler traversal:

```mermaid
flowchart LR
    Z1["Zone A: Threshold & Vista\n(1.5 min)\nIconic Bell Shrine Sightline\n+ Incense Shrine Checkpoint"] --> Z2["Zone B: Skill Check Courtyard\n(3.0-3.5 min)\n1v1 Scout -> 1v2 Melee+Ranged\n-> Mini-Sentinel Skill Test"]
    Z2 --> Z3["Zone C: Pre-Boss Breath\n(1.0-1.5 min)\nMisty Stone Bridge + Lore Clue\n+ Unlock One-Way Shortcut (<=15s runback)"]
    Z3 --> Z4["Zone D: Guardian Boss Arena\n(5.0-8.0 min)\n15-25s Seamless Intro -> Phase 1 (100-50%)\n-> Faceplate Shatter -> Phase 2 (50-0%)"]
    Z4 --> Z5["Slice Climax & Demo CTA\n(0.5 min)\nFinal Bell Toll -> Victory Banner\n& Epic MegaGrants / Steam Wishlist Card"]
    Z3 -. "Unlockable Shortcut Gate\n(Zero-Combat Boss Retry)" .-> Z1
```

| Slice Zone | Target Duration | Player Experience & Organic Teaching Goal | Concrete Spatial / Narrative Beat |
| :--- | :---: | :--- | :--- |
| **Zone A: Threshold & Vista** | `1.5 min` | Establish tone, controls, and magnetic landmark destination. Zero combat pressure. | Spawn at misty basalt cliff steps; towering ruined Bell Shrine dominates horizon. Light **Incense Shrine Checkpoint** (sets respawn + 3 Gourd charges). |
| **Zone B: Skill Check Courtyard** | `3.0–3.5 min` | Escalating combat onboarding using ONLY the 2 regular enemy types: **B1 (1v1 Footman)** teaches Light Combo + Focus + Breaker Finisher; **B2 (1v2 Footman + Ember-Chanter)** teaches target switching + Perfect Dodge; **B3 (Empowered Footman)** tests Staff Deflect + unblockable read. | Tiered sunken temple courtyard with weathered stone lanterns, broken incense censers, and wide camera-safe lanes (`>= 400 cm` clear). |
| **Zone C: Pre-Boss Breath & Shortcut** | `1.0–1.5 min` | Lower heart rate, build mythic dread, and eliminate future retry frustration. | Narrow misty stone bridge (still `>= 400 cm` wide) leading to the Sanctuary Plaza. Environmental lore cue (cracked bronze inscription). Player unbars **One-Way Shortcut Gate** directly back to Zone A Shrine (`<= 15s` runback). |
| **Zone D: Guardian Boss Arena** | `5.0–8.0 min` *(incl. 1–2 deaths)* | The unforgettable centerpiece proving MythForge's AAA combat, AI, VFX, and audio chops. | Circular/octagonal stone arena (`3400–4000 cm` diameter, zero snagging corners). Seamless `15–25s` Intro Cutscene → **Phase 1 (100%–50%)** heavy ceremonial sweeps → **50% Transition** cracks stone faceplate & ignites Cinder chest → **Phase 2 (50%–0%)** delayed feints + localized ash-ember floor rings → Final collapse & Demo Outro Card. |

**Target Total Runtime:** `10–12 minutes` (skilled clear) / `14–16 minutes` (first-time player learning Boss).

---

## 6. Explicit Out-of-Scope / Ruthless Cut List (Year 1 Hard Ban)

Scope creep is the #1 killer of indie Action RPGs. The following features are **OFFICIALLY BANNED** from Year 1 Vertical Slice development. Any agent or contributor proposing them must be rejected immediately by citing this section.

| Cut Category | Explicitly BANNED in Year 1 Vertical Slice | Why We Cut It (Scope / `$0` Risk) | Revisit Timing |
| :--- | :--- | :--- | :--- |
| **World & Levels** | Open world, multiple biomes, >1 level, swimming, climbing, mount riding, stealth grass, puzzle dungeons. | Multiplies environment art, navigation, and QA bugs by 5–10×; destroys 12-month focus. | Post-Epic MegaGrants / Full Game |
| **Weapons & Stances** | Extra weapon types (swords, spears, bows, dual blades), >2 Staff Stances, weapon durability/repair. | Every weapon demands 20+ animations, bespoke frame data, and AI rebalance. | Post-Grant Milestone 2+ |
| **RPG Bloat Systems** | Loot RNG drops, inventory grids, armor crafting/upgrades, currency/XP grinding, merchants, skill trees (>0 upgrade menus), equipment load weight. | Reviewers only play 15 minutes; spawn players with the **complete, tuned combat kit** from minute 1. | Full Production |
| **Magic & Transformations** | Multi-slot spell wheels, animal/spirit transformations, summonable clones/allies, elemental status affliction matrices (poison/bleed/frost/lightning). | Explodes VFX, animation, and QA state-machine complexity. Only Boss Phase 2 uses Cinder Flame visual/hazard logic. | Post-Grant |
| **Enemy Roster** | >2 regular enemy archetypes, extra mini-bosses, flying enemies, mounted enemies, giant multi-limb quadrupeds. | Rigging, animation retargeting, and StateTree tuning for 1 Boss + 2 humanoid/semi-humanoid enemies is our hard ceiling. | Post-Grant |
| **Narrative & UI Bloat** | Quest logs, minimaps, compass bars, branching dialogue trees, friendly town NPCs, >8 total spoken lines, >1 cutscene, pre-rendered CGI movies. | Costs months of lip-sync, VO, and scripting while diluting Pillar 3 (*Mythic Restraint*). | Full Production |
| **Online & Platforms** | Co-op, PvP invasions, leaderboards, cloud save backends, console ports (PS5/Xbox/Switch), mobile/Mac ports. | Networking and certification derail solo/lean PC demo delivery. Target **Windows PC (Steam Demo)** only. | Post-Funding |
| **Budget & Pipeline Violations** | Paid UE Marketplace assets, paid audio packs, paid mocap sessions, paid AI asset generators, AWS Paid Plan upgrades, heavy local Cycles rendering. | Violates studio `$0` hard rule and risks cloud bills or laptop hardware degradation. | NEVER |

---

## 7. Binding Stage 1 Handoff Briefs (Parallel Fan-Out Contracts)

Upon approval of this Vision document, the following **4 specialist departments** execute **Stage 1 in parallel**. Every handoff must obey the Contract-First Standard (`AGENTS.md` §3) and cite `design/vision/00-vision-pillars.md`.

### 7.1 Handoff → `combat-systems-designer` (`design/combat/`)
- **Mandatory Deliverables:**
  1. `design/combat/combat-bible.md` — Core combat loop math, Iron Staff 2-Stance identity (*Swift Stance* vs *Breaker Stance*), Stamina/Focus/Poise economy, Healing Gourd rules, Input Buffer (`150–200 ms`), and hurtbox fairness rules.
  2. `design/combat/frame-data-60fps.md` — Complete `60 FPS` (`16.67 ms/frame`) Frame Data tables for EVERY player move (Light 1–4, Swift/Breaker Heavy Focus Spend 1–3 pips, Dodge / Perfect Dodge + Afterimage, Staff Deflect, Gourd Heal) AND the 2 regular enemy archetypes (`StartupFrames`, `ActiveFrames`, `RecoveryFrames`, `IFrames`, `PerfectDodgeWindow`, `CancelWindow`, `StaminaCost`, `FocusGain`, `BaseDamage`, `PoiseDamage`, `HitstopMs`, `KnockbackCm`, `ReachCm`).
  3. `design/combat/boss-moveset-warden.md` — Full Phase 1 (`100%–50% HP`) and Phase 2 (`50%–0% HP`) move-set matrix for **The Cinder-Bell Warden**, specifying telegraph duration (`>= 300–550 ms` on heavy/lethal moves), audio/visual cue tags, Punish Window frames, Phase 2 transition trigger (`~3–4s`), and localized Cinder Floor Ring hazard bounds.
  4. `design/combat/data/combat-balance.json` — Clean, machine-readable JSON schema ready for `gameplay-programmer`, `ai-boss-programmer`, and `qa-performance-engineer` automated verification scripts.
- **Hard Cross-Department Locks:** Must align with UE5 baseline movement (`Walk 300 cm/s`, `Sprint 600 cm/s`, `Dodge 350 cm`), export exact Boss max lunge/sweep reach (`cm`) for `level-designer`, and export exact VFX/SFX/Hitstop frame cues for `audio-ui-director`.

### 7.2 Handoff → `narrative-world-designer` (`design/narrative/`)
- **Mandatory Deliverables:**
  1. `design/narrative/world-bible.md` — 100% original commercially safe Eastern dark-fantasy mythology for *The Sundered Kiln / Sơn Linh Cổ Tự*, the Furnace Monks, and the Cinder Blight (*Hắc Hỏa*).
  2. `design/narrative/characters-and-bosses.md` — Concise mythic profiles for **The Ashen Disciple**, **The Cinder-Bell Warden** (lore directly motivating Phase 1 ceremonial restraint + Phase 2 faceplate shatter/cinder release), **Stone-Ash Footman**, and **Ember-Chanter**.
  3. `design/narrative/bestiary-entries.md` — 3 atmospheric, 2-paragraph poetic Bestiary/Journal entries (dual `EN` + `VI` localization keys).
  4. `design/narrative/environmental-storytelling.md` — Zone-by-zone (`Zone A–D`) prop and architectural storytelling list explicitly mapped to free Megascans / Blender modular asset categories for `level-designer` and `technical-artist`.
  5. `design/narrative/cutscene-scripts.md` — Shot-by-shot script for the **ONE Boss Intro Cutscene (`15–25 seconds` max)** (`Shot #`, `Duration`, `Camera`, `Action`, `EN/VI Line`, `Audio Cue`) transitioning seamlessly into Phase 1 gameplay + the brief `3–4s` Phase 2 in-arena transformation beat.
- **Hard Scope Lock:** **Maximum `<= 8` total spoken/subtitled lines** across the entire Vertical Slice (`EN` + `VI` keys included). Zero friendly NPCs, zero dialogue trees, zero copyrighted references.

### 7.3 Handoff → `level-designer` (`design/levels/`)
- **Mandatory Deliverables:**
  1. `design/levels/01-shrine-vertical-slice-layout.md` — Full 4-Zone (`Zone A–D`) Golden Path design, iconic Zone A sightline framing toward the Bell Shrine, architectural lighting/navigation cues (zero floating UI arrows), and top-down Mermaid/ASCII maps.
  2. `design/levels/spatial-metrics.md` — Locked centimeter-scale UE5 standards (`Player 180 cm`, `Walk 300 cm/s`, `Sprint 600 cm/s`, `Dodge 350 cm`, `Doorway >= 240 cm`, `Corridor >= 400 cm W × 450 cm H`) and camera-collision mitigation rules.
  3. `design/levels/encounter-pacing.md` — Exact Zone B encounter placements (B1 1v1, B2 1v2, B3 skill check), NavMesh/patrol/aggro boundaries, Zone C One-Way Shortcut verification (`<= 15s` Boss runback from Zone A Shrine).
  4. `design/levels/boss-arena-spec.md` — Zone D circular/octagonal Boss Arena spec (`3400–4000 cm` diameter, verified against Boss lunge + `3×` player dodge clearance, zero corner traps, non-snagging perimeter geometry, dramatic silhouette lighting angles).
  5. `design/levels/blockout-coordinates.json` — Machine-readable list of greybox primitives (`id`, `zone`, `role`, `shape`, `pos [x,y,z]`, `size [w,d,h]`, `rot_z`) ready for `technical-artist` to auto-generate the 3D Greybox in Blender Python (`bpy`) on Kaggle GPU T4 x2.

### 7.4 Handoff → `audio-ui-director` (`design/audio-ui/`)
- **Mandatory Deliverables:**
  1. `design/audio-ui/audio-architecture.md` — Zero-cost legal pipeline architecture (**FMOD Studio Indie Free** or **UE5 MetaSounds**), priority/ducking bus hierarchy, spatialization, and exact engine parameter hooks (`BossPhase`, `PlayerHealthRatio`, `CombatIntensity`, `SurfaceType`, `StanceActive`).
  2. `design/audio-ui/sfx-manifest.json` — Complete machine-readable SFX event catalog covering all player combat moves, Perfect Dodge chime, Deflect clang, Poise Break sub-drop, Boss heavy telegraph rising cues, unblockable audio stings, and Shrine ambience—citing 100% free commercial-cleared sources (**Sonniss GDC Free**, **Freesound CC0**, **Vital Free / Audacity**).
  3. `design/audio-ui/music-state-machine.md` — Dynamic vertical/horizontal music layering graph (`Zone A–C Shrine Ambient → Boss Phase 1 Rhythmic Percussion/Strings → Phase 2 Transition Swell → Phase 2 Climax → Victory / Defeat Stinger`).
  4. `design/audio-ui/hud-and-ui-spec.md` — Ink-and-Gold minimalist HUD blueprint (`< 8%` screen coverage in combat; auto-hide out of combat): bottom-left HP/Stamina/Gourd charges, bottom-right 3 Focus Pips + 2-Stance icon, top-center Boss HP + Poise bar (Boss active only), plus Boss Intro / Victory banner specs.
  5. `design/audio-ui/controls-and-accessibility.md` — Conflict-free default **Gamepad (Xbox/DualSense)** AND **Mouse + Keyboard** control mappings, full rebinding plan, EN/VI subtitle scaling/contrast, camera shake toggle, and colorblind-safe telegraph rules.
  6. `design/audio-ui/hud-prototype.html` — Clean interactive HTML/CSS wireframe previewable directly in the browser so the team can verify HUD proportions and peripheral readability immediately.

---

## 8. Cross-Department Governance & Quality Gate Protocol

1. **Contract Conflict Escalation:** If two Stage 1 departments conflict (e.g., `combat-systems-designer` sets Boss lunge reach beyond `level-designer`'s Arena safe margin, or `narrative-world-designer` requests an unbudgeted bespoke mesh), escalate to `game-director`. Binding rulings will be recorded in `design/vision/decision-log.md`.
2. **Stage 3 Independent Audit Gate:** Before Stage 2 engineering/art locks production code or assets, `qa-performance-engineer` will audit all Stage 1 deliverables for frame-data exploits, spatial mismatches, audio manifest gaps, performance risks, and `$0` compliance.
3. **Milestone 0 Status:** `00-vision-pillars.md` is **LOCKED**. Stage 1 parallel fan-out is **CLEARED TO BEGIN**.
