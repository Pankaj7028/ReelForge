# AI explainer Reels — production plan and architecture

**Four-week pilot · 12 Reels · 3 series · India · 20 December 2026**

Answer one everyday question in about 35 seconds. Show the mechanism, connect it to a familiar experience and give viewers the sources. Keep the voice, typography and pacing consistent across three series — Everyday Science, Technology, and Maps & History.

**Start with the free setup.** Use a phone or laptop you already own, free editing tools and eligible narration credits. Make the first 12 Reels before deciding whether a subscription will improve quality or save enough time. Prices, credits and platform policies reflect the original research dated 20 December 2026. Check the linked sources before purchasing or publishing.

## Contents

1. [Channel and launch plan](#channel-and-launch-plan)
2. [Production architecture](#production-architecture)
3. [Tools and alternatives](#tools-and-alternatives)
4. [Budget for 12 Reels](#budget-for-12-reels)
5. [Research and fact checking](#research-and-fact-checking)
6. [Visual identity](#visual-identity)
7. [Voice and audio](#voice-and-audio)
8. [Visual production](#visual-production)
9. [Editing and export](#editing-and-export)
10. [Pilot 01 · Why does a cold bottle get wet?](#pilot-01--why-does-a-cold-bottle-get-wet)
11. [Pilots 02 and 03 · GPS and Greenwich](#pilots-02-and-03--gps-and-greenwich)
12. [Four-week calendar](#four-week-calendar)
13. [Reusable prompts](#reusable-prompts)
14. [Publishing checklist](#publishing-checklist)
15. [Measurement and iteration](#measurement-and-iteration)
16. [Automation architecture](#automation-architecture)
17. [Source directory](#source-directory)

## Channel and launch plan

Give viewers a clear reason to follow across subjects. Each Reel answers one question and shows the mechanism that makes the answer true.

**Proposed bio**

> Everyday mysteries, explained in 35 seconds. Science, tech and the stories behind our maps. Sources in each caption.

### Four decisions to make before publishing

| Decision | Start here | Why it helps |
| --- | --- | --- |
| Audience | Curious non-specialists. Open on a familiar object, place or puzzle. | Each episode works for a first-time viewer. |
| Language | Use Indian English for the written pilots. Audition Hinglish privately if that feels more natural. Pick one. | A fixed language and narrator make early comparisons easier. |
| Format | Faceless, 30–40 seconds, one question, six timed scenes and one visual explanation. | You can reuse the structure across all three series. |
| Cadence | Try three a week for four weeks. If you have less than four hours, start with two and extend the pilot. | Compare four examples per series before committing to a topic. |

### Make the first draft in a single sitting

1. **First 20 minutes / Choose the question and check the answer** — Start with the sealed bottle in [Pilot 01](#pilot-01--why-does-a-cold-bottle-get-wet). Open the two linked references. Read the script aloud. Gather a chilled, unopened bottle and a dry cloth.

2. **Next 25 minutes / Pick a narrator and prepare the visuals** — Generate the same line in two voices, choose one and export the full read. Film the wipe or use an illustrated reconstruction. Draw the outside wall and vapour dots.

3. **Next 45 minutes / Assemble a private cut** — Place narration first. Add six shots, correct captions and watch it once muted. Allow extra time to learn the editor. Publish only after the checks in the [publishing checklist](#publishing-checklist).

## Production architecture

Follow this path by hand for the first 12 episodes. The deliverable from each step becomes the input to the next. Keep one folder and one planning record per Reel.

```mermaid
flowchart TD
    A["Select one question"] --> B["Collect and check sources"]
    B --> C{"Can you substantiate every claim?"}
    C -->|No| D["Narrow the question or revise the claim"]
    D --> B
    C -->|Yes| E["Approve script and six scenes"]
    E --> F["Generate narration"]
    E --> G["Create visuals and diagrams"]
    E --> H["Prepare caption text"]
    F --> I["Sync captions to the final read"]
    H --> I
    G --> J["Edit and render a review copy"]
    I --> J
    J --> K{"Facts, rights, disclosure and playback cleared?"}
    K -->|Revise| E
    K -->|Yes| L["Publish and record the post link"]
    L --> M["Review at 24 hours and seven days"]
    M --> A
```

### What each step produces

| Step | Action | Output |
| --- | --- | --- |
| 1. Select | Rank curiosity, evidence and how clearly you can show the answer. | One question and an opening shot. |
| 2. Research | Open the original sources, check exceptions and remove weak claims. | A claim record with sources, supporting passages, dates and limits. |
| 3. Write | Turn the approved evidence into a spoken explanation. | Six timed scenes with narration, visual cues, caption text and source IDs. |
| 4. Produce | Generate the voice, create or license visuals and align captions to the approved audio. | Narration, visual assets, rights records and timed captions. |
| 5. Edit | Combine the tracks and check the result on a phone. | A 9:16 review copy and a clean master without music. |
| 6. Publish | Confirm disclosures, cover and caption. Upload manually during the pilot. | Post link, publishing time and final version. |
| 7. Learn | Compare results after 24 hours and seven days. | One specific improvement to test on the next episode. |

> **When a check fails**
>
> Return to the specific claim, scene or voice line. If the script changes, recheck narration and captions before using the export.

## Tools and alternatives

Assume you already have a phone or laptop and internet. Use personal accounts and original material. No subscription or new hardware is essential for the pilot.

| Job | Default path | When to change |
| --- | --- | --- |
| Research and scripts | ChatGPT Free for web-assisted drafts, shot lists and revisions. Open the original sources yourself. [S14] | If you run into limits, finish from saved evidence notes. Pay for capacity only after recording lost time. |
| Narration | Sarvam Content Studio, preset voice. Verified users get ₹100 in one-time credits usable for production under its terms. [S18] [S19] [S20] [S21] | Try ElevenLabs Starter if it wins a blind listening test. A phone recording of your own voice is the durable no-fee option. |
| Visuals | Free AI images within limits, original vector diagrams, your own footage or Pexels. [S14] [S15] [S16] [S17] | Use a paid image API only if you need repeatable batch volume. Avoid buying stock until a specific shot is missing. |
| Motion | Animate labels, masks and diagrams. Test Google Flow for short scenes. See the watermark caveat below. [S24] [S25] | Runway can animate an approved still. Its free plan includes 125 one-time credits and watermarked videos. [S26] [S27] |
| Edit and captions | Instagram Edits on mobile offers free core editing, auto captions and export without an added watermark. [S05] [S06] | On desktop, use DaVinci Resolve Free for layered timelines. Use Whisper locally or type short subtitles manually. [S16] [S37] |
| Sound and posting | Start with narration alone. Edit audio in Audacity if needed. Upload through Instagram and use Insights. [S08] [S09] [S10] [S11] [S36] | Only add a licensed track when it helps. Defer scheduling tools until publishing becomes the bottleneck. |

> **Free video generation has trade-offs in India**
>
> Google lists 50 daily Flow credits and 10 credits per Veo 3.1 Lite generation for a free user. That can cover five 4-, 6- or 8-second attempts if available. Unused daily credits expire. Google says Indian accounts get a visible watermark except on AI Ultra 20x. Leave required marks intact. Use these tests to plan a shot, then create a clean original graphic for release.

Select a source ID to open its reference. The full list is in the [source directory](#source-directory). Check the quoted price, local availability and applicable terms again at checkout.

**Section sources** — [S05] · [S06] · [S14] · [S16] · [S17] · [S18] · [S19] · [S20] · [S24] · [S25] · [S26] · [S27] · [S37]

## Budget for 12 Reels

Each Reel runs 35 seconds with 600 characters of narration and two full voice takes. The pilot uses 14,400 billable characters. Costs below exclude your labour, devices, data and tax.

| Production route | Usage for the month | Estimated cost |
| --- | --- | --- |
| Free launch | ChatGPT Free, your own graphics, Edits and Sarvam credits. No paid video. | ₹0 out of pocket if eligible and still within free limits. |
| Repeatable voice | Bulbul v3 at ₹3 per 1,000 characters. Use the displayed Studio estimate. | ₹43.20 at list rate, or ₹3.60 per Reel once credits run out. |
| Lower voice rate | Bulbul v4 Flash API at ₹2 per 1,000 characters. Audition before switching. | ₹28.80 for voice only, or ₹2.40 per Reel. |
| AI motion plus stills | Runway API. One 5s shot × 2 tries × 12 at $0.05/s. Six Gen-4 Image Turbo outputs per Reel at $0.02 each. Add v3 voice. | Usage of $7.44 + ₹43.20, about ₹787 total. The API requires a $10 first payment. |
| All 35 seconds generated | Seven 5s shots × 2 tries × 12 = 840 generated seconds of Gen-4 Turbo. | Video alone costs $42, about ₹4,200, before any reference images, voice or extra tries. |

### Only subscribe to solve a measured problem

#### ElevenLabs Starter / ₹528 per month at the India list price

The India page showed ₹88 for the first month, then ₹528. Starter lists 30,000 monthly credits. Model and voice affect usage. Free output cannot be used commercially. Generate commercial takes while a qualifying paid plan is active and avoid beta services. [S22] [S23] [S40]

#### Runway Standard / $15 monthly or $12 per month billed annually

The web plan lists 625 monthly credits, roughly 104 seconds of Gen-4 Turbo on its pricing page. Our 120-second shot test could exceed that. Web and API credits are separate. The API example uses its own 5 credits/s at $0.01/credit. Confirm the live quote before rendering. [S26] [S28] [S29] [S30]

Rupee examples assume ₹100 per US dollar for budgeting. Allow for card fees, tax and top-up rules. The API deposit becomes prepaid balance.

> **What I would buy first**
>
> Nothing for the first 12. If you then choose the API mix above with no credits left, plan for about ₹1,043 upfront at the assumed rate. Of that, $2.56 remains in the visual API balance after the modelled usage.

**Section sources** — [S18] · [S19] · [S22] · [S23] · [S26] · [S28] · [S29] · [S30] · [S40]

## Research and fact checking

A mixed-topic page works best when the viewer knows what each visit will deliver. Use the same test for a kitchen object, a piece of software or a historical decision.

### Rank the idea before writing

Give each factor 0, 1 or 2 points. Start at 8 out of 10 with full marks for evidence. This is a working editorial rule you can adjust after the pilot.

| Factor | Two points if… | Cold bottle example |
| --- | --- | --- |
| Curiosity | Someone can grasp the puzzle in a single sentence. | Sealed lid, wet outside. |
| Evidence | Two credible sources support the explanation and its limits. | USGS plus the NWS dew point definition. |
| Visible cause | A demonstration or diagram actually explains the change. | Wipe, reappear, zoom in. |
| Personal relevance | A viewer can connect the explanation to another experience. | Foggy spectacles. |
| Feasibility | You can source the visuals and voice this week within the cap. | A bottle, cloth and dots. |

### Build an evidence record

1. **Look for the source closest to the claim** — Use a standards body for a technology, an agency or paper for science, a museum and original record for history. Two articles repeating the same press release count as one lead.

2. **Record exactly what each source establishes** — Save claim ID, URL, publisher, access date, section, a short supporting note and any caveat. Mark each claim supported, uncertain or disputed. Omit anything you cannot substantiate.

3. **Check what the pictures imply** — A diagram showing a drop passing through a solid wall would contradict the script. Mark reconstructions clearly. Avoid high-stakes medical, legal and investment advice in the pilot.

> **Two production habits worth borrowing**
>
> Kurzgesagt documents sources for each film. Vox makes distortion tangible with a globe. Apply those techniques using your own writing, art and demonstrations. [S34] [S35]

**Section sources** — [S33] · [S34] · [S35] · [S41] · [S42]

## Visual identity

Use the same typographic hierarchy, voice and visual cues. Change the object, the evidence and the movement to suit the question. This is a proposed style you can test.

- **Cover and first frame** — Put the question in four to seven readable words next to the object. Preview the grid crop. Start the Reel on movement or a puzzle, with no logo intro.

- **Type and placement** — Use DM Sans Bold or a similar sans. On a 1080 × 1920 canvas, try 80–100 px headlines and 54–68 px captions. Keep captions to one or two short lines.

- **Working margins** — Start inside x = 90–900 and y = 240–1450 px. Reserve more space on the right and bottom for controls. Preview the actual app because overlays vary.

- **Motion and sound** — Use hard cuts when the idea changes. Use the same short, soft tick only when a label appears. Skip the sound if it competes with narration.

### Colour palette

| Role | Hex colour |
| --- | --- |
| Ink | `#102C36` |
| Science | `#AAEFCA` |
| Technology | `#BDE6F6` |
| Maps and history | `#FFCEA7` |
| Focus | `#FF784B` |

### Save these four reusable assets

| Asset | What to save in the master project |
| --- | --- |
| Reference frame | One approved object, one background, a single light direction and an example of each label style. Reuse this reference when generating new shots. |
| Motion elements | A reveal mask, a pointer line and a comparison wipe. Give each a purpose. |
| Caption preset | Bold high-contrast text, solid backing, sentence case and one emphasis colour. Never rely on colour alone to convey the meaning. |
| Reference audio | A clean 10-second voice clip and a saved note with the exact speaker, model, language, speed and output settings. |

**Section sources** — [S33]

## Voice and audio

Choose a narrator in a private test and keep that sound for the pilot. Listen on a phone speaker first. A voice that sounds pleasant in headphones may lose consonants on a small speaker.

### Generate a first voice track

1. **Open Sarvam Content Studio and choose Text to Speech** — At [Sarvam](https://indus.sarvam.ai), sign in, verify your account and check the credits. Select a preset voice. Test a line containing a question, a number and a tricky word, such as “Why did Greenwich become zero degrees in 1884?”

2. **Compare two voices using the same short read** — Start at 1.00× speed. Have two listeners score clarity, natural pauses, pronunciation and warmth from 1–5 without seeing the names. Select the clearer voice. Save the sample as your reference.

3. **Prepare separate narration and caption text** — Expand acronyms or write numbers as spoken in the TTS copy. Keep correct spelling in captions. For Hinglish, try Hindi words in Devanagari and English words in Latin script. Check the output with a fluent listener. [S20] [S21]

4. **Generate and save the approved take** — Generate the whole read for natural rhythm. Repair only failed sentences with surrounding context. Save the highest-quality audio available, model, speaker, language, speed, credits used and export date.

### Set a house standard for sound

| Check | Starting setting or listening test |
| --- | --- |
| Narration | Try 135–155 words per minute. Leave a short pause before the reveal. Rewrite dense lines instead of speeding them up. |
| Recording | If using your phone, record off-axis in a quiet, soft-furnished room with fixed distance. Capture a few seconds of room tone for light noise reduction. [S36] |
| Mix | Start with voice only. If music adds value, begin roughly 18–24 dB below speech, then adjust by ear. Duck it further during numbers and unfamiliar terms. |
| Master | Try -16 LUFS integrated and at most -1 dBTP true peak. These are suggested house targets. If no meter is available, compare at a fixed phone volume and listen for distortion. [S38] |

**Rights check** — Keep proof that the account consumed credits. Use a preset or a voice you have explicit permission to clone. The signup credit is finite. [S19]

**Section sources** — [S18] · [S19] · [S20] · [S21] · [S23] · [S36] · [S38]

## Visual production

Before generating a scene, write what the viewer should understand from it. If the sentence says “the clock is off,” make the viewer see the offset change.

| Type of shot | Use it for | Prevent this mistake |
| --- | --- | --- |
| Real demonstration | Repeatable observations, like wiping a cold bottle or scanning a test QR code. | Record the real outcome. Label time jumps and simulations. |
| AI illustration | Objects, settings and transitions when a literal document is unnecessary. | Keep labels out of generated art. Compare the subject with an approved reference. |
| Precise diagram | Processes, maps, time, geometry, quantities and comparisons. | Build lines and numbers manually from verified data. Check direction, units and relative scale. |
| AI video | One physical motion that genuinely helps the viewer, such as a moving camera around an unfamiliar object. | Use the same first frame and one action. Reject changed shapes, invented parts or broken physics. |

### A repeatable shot recipe

1. **Approve one still before asking for motion** — Save a reference frame with the exact shape, colours, lighting and angle. For later shots, supply that image again where supported. Reuse the approved asset directly for diagram overlays.

2. **Move only what communicates the answer** — In a free editor, duplicate the still, crop to the relevant edge and reveal an arrow or a label as the word is spoken. Move the particles on a separate layer. Use a new view when the idea changes.

3. **Spend on one difficult shot only** — For a paid test, upload the still as the first frame. Choose portrait output and describe one action over five seconds. Inspect the beginning, middle and end. After two failed takes, switch to a controlled diagram.

**Example image prompt for the pilot**

> Vertical 9:16 editorial illustration. One sealed, unbranded, clear water bottle with a dark cap on a pale mint counter. Beads of condensation on the outside. Soft light from upper left. Keep the bottle centred and the lower quarter clear. No type, logos, people or invented markings.

**Section sources** — [S14] · [S15] · [S17] · [S24] · [S25] · [S31] · [S32] · [S33]

## Editing and export

Create one master project and duplicate it for each episode. Set the timeline before editing. Keep a clean master without music so you can relicense or reuse the cut later.

### A practical 35-second timeline

| Time | Purpose | Edit decision |
| --- | --- | --- |
| 0–3 s | Question | Open with the puzzling result on screen. Cut the greeting. |
| 3–8 s | Evidence | Show the observation that makes a common guess fail. |
| 8–14 s | Short answer | Give the key answer early. Introduce one visual cue. |
| 14–23 s | Mechanism | Reveal one step, then the next. Point exactly where to look. |
| 23–30 s | Consequence | Demonstrate what changes or give a revealing comparison. |
| 30–35 s | Payoff | Connect to another familiar example. Return to the opening object or close on the answer. |

### Two ways to assemble it

#### Phone / Instagram Edits

Start a portrait project, bring in your shots and place the approved narration. If your app version cannot import the voice file directly, combine the voice with a still in a desktop editor and import that clip. Trim to phrases, add proofread captions, preview and export once. [S05] [S06]

#### Desktop / DaVinci Resolve Free

Create a vertical timeline. Put footage on V1, diagrams on V2, titles on V3, speech on A1 and optional effects or music on A2. Mark phrase starts. Use position, crop and opacity keyframes. Import a checked subtitle file or type the captions. Save the master timeline separately. [S16] [S37]

> **Recommended export preset**
>
> 1080 × 1920, 9:16, 30 fps, MP4, H.264, standard dynamic range, 8–12 Mbps video, AAC audio at 48 kHz and 128 kbps. These are starting choices within Meta’s documented Reels API guidance. Avoid enlarging a soft 720p shot and expecting extra detail. [S07] [S32]

For clear captions, split at natural phrase boundaries. Check names and digits against the script, then watch with sound off. Preview once more for duplicated native captions and covered text.

**Section sources** — [S05] · [S06] · [S07] · [S16] · [S32] · [S37]

## Pilot 01 · Why does a cold bottle get wet?

Everyday science / 82 words / about 35 seconds at 141 words per minute. Use the six rows as your narration, in order. Adjust the cut points to the final recording.

| Seconds | Exact voiceover | What viewers see |
| --- | --- | --- |
| 0–4 | Where did these drops come from? | Open on beads outside a visibly sealed, cold bottle. |
| 4–9 | The lid is sealed. Wipe the bottle dry, and the drops come back. | Wipe one side. Cut to the same angle later. Label elapsed time. |
| 9–14 | Those drops came from invisible water vapour in the air around you. | Mark the air with a few dots. Label them as a diagram. |
| 14–21 | The bottle cools the air right next to it. When that air reaches its dew point, it’s saturated. | Use a magnified edge view. A temperature bar lowers to a marked dew point. |
| 21–28 | Cool it a little more, and some of that vapour turns into liquid on the bottle. That’s condensation. | Dots gather outside the wall. No arrows cross it. Show one bead growing. |
| 28–35 | It’s also why cold glasses fog up when you step outside into warm, humid air. | Match the bead to a fogged lens, then return to the bottle. |

### Voiceover to copy

> Where did these drops come from? The lid is sealed. Wipe the bottle dry, and the drops come back. Those drops came from invisible water vapour in the air around you. The bottle cools the air right next to it. When that air reaches its dew point, it’s saturated. Cool it a little more, and some of that vapour turns into liquid on the bottle. That’s condensation. It’s also why cold glasses fog up when you step outside into warm, humid air.

### How to film the proof for free

Chill a sealed bottle. In humid conditions, wipe the outside and record from a fixed angle until droplets reappear. Keep the cap and the wiped patch in view. If you compress several minutes, label the time jump. If conditions are too dry, use a clearly labelled diagram instead of staging the result.

**Caption to adapt**

> That water was already in the air. A cold surface can cool nearby air enough for water vapour to condense into droplets. The same thing can happen to your glasses on a humid day. Sources — USGS, Condensation and the Water Cycle, and the National Weather Service, Dew Point. AI narration and illustrative graphics.

#### Fact check before export

USGS supports the phase change and fogged-glasses analogy. NWS defines the dew point at constant pressure and moisture content. The dots represent invisible vapour. Check that no water travels through the bottle. Change the AI note to describe what you actually used.

**Alternate opening** — “I just dried this sealed bottle. Why is it wet again?”

**Section sources** — [S41] · [S42]

## Pilots 02 and 03 · GPS and Greenwich

Keep the same pace, typography and ending style. Change the visual explanation to fit the evidence. The suggested durations include room for small pauses.

### Why does GPS need four satellites?

*Technology / 76 words / about 33 seconds*

**Narration**

> Your location has three spatial coordinates. So why does GPS usually need at least four satellites? Each satellite sends a timing signal. Your phone uses the travel time to estimate how far away that satellite is. But your phone’s clock can be a little off, and that shifts every distance estimate. So there are four unknowns. Three describe your position, and one describes the clock error. Four satellite signals let the receiver work them out together.

| Time | Visual |
| --- | --- |
| 0–5s | Phone pin and three coordinate axes. |
| 5–13s | Signals arrive with time marks. |
| 13–22s | Move the phone clock slightly. Show all estimates shifting. |
| 22–33s | Reveal x, y, z and clock offset together. Four signals feed the same calculation. |

Use a conventional standalone 3D fix as the example. Extra signals and assisted location methods exist. The fourth satellite has no special clock-only role. [S43] [S44]

### Why did Greenwich become zero?

*Maps & history / 74 words / about 32 seconds*

**Narration**

> Where should zero degrees longitude go? You could draw that line through Mumbai, Paris or London. In the 1800s, different countries actually used different starting lines. But many ships already navigated with charts based on Greenwich, in London. In 1884, delegates met in Washington and voted to recommend Greenwich as the common starting point. So when you read a longitude east or west, there’s a little piece of maritime history hiding in the number.

| Time | Visual |
| --- | --- |
| 0–6s | Rotate a line around a simple globe. |
| 6–14s | Compare multiple starting lines. |
| 14–23s | Reveal a verified maritime chart or your own schematic. |
| 23–32s | Show “Washington, 1884”, then a longitude readout on the globe. |

Describe a historical recommendation. Avoid claiming everyone immediately switched or that a modern satellite reference passes exactly over the historic observatory line. [S45] [S46]

**Section sources** — [S43] · [S44] · [S45] · [S46]

## Four-week calendar

Post in the order shown, with a day or two between posts if possible. Each row has one starting reference or a pair. Read a second independent source before approving any single-source idea.

| Week | Reel | Series | Question | Visual | Sources |
| --- | --- | --- | --- | --- | --- |
| 1 | 01 | Everyday science | Why does a cold bottle get wet? | Wipe a sealed bottle. Show vapour becoming liquid outside. | [S41] [S42] |
| 1 | 02 | Technology | Why does GPS need four satellites? | Reveal three position coordinates, then a clock offset. | [S43] [S44] |
| 1 | 03 | Maps & history | Why did Greenwich become zero? | Spin a meridian on a globe. Freeze on 1884 and a shipping chart. | [S45] [S46] |
| 2 | 04 | Everyday science | Why can sunsets turn red? | Compare short and long paths through the atmosphere. | [S47] |
| 2 | 05 | Technology | How can a damaged QR code scan? | Use a harmless text-only code you made. Cover a small patch and test. | [S48] |
| 2 | 06 | Maps & history | Why does Greenland look so big? | Compare Mercator with an equal-area map at the same scale. | [S49] |
| 3 | 07 | Everyday science | Why is the Moon out in daylight? | Match a daytime sky to a Sun, Earth and Moon diagram. | [S50] |
| 3 | 08 | Technology | How can sound cancel sound? | Show a microphone, then combine opposing waveforms near the ear. | [S51] |
| 3 | 09 | Maps & history | Why does the date line zigzag? | Trace a verified section of the Pacific beside two date cards. | [S52] |
| 4 | 10 | Everyday science | Why do stars twinkle? | Move one light ray through turbulent air, then remove the air. | [S53] |
| 4 | 11 | Technology | How does induction heat a pan? | Reveal the coil, changing magnetic field and compatible pan base. | [S54] |
| 4 | 12 | Maps & history | Why will 2100 skip leap day? | Flip two calendars and test divisibility by 400. | [S55] |

> **A weekly schedule around a full-time job**
>
> Saturday, 90 minutes for three source checks and scripts. Sunday, 120 minutes for voices, illustrations and rough cuts. Allow 25 minutes per post for finishing and publication, plus 25 minutes for the weekly review. That totals 5 hours 10 minutes. New editors should budget extra time or reduce the cadence.

**Section sources** — [S41] · [S43] · [S45] · [S47] · [S48] · [S49] · [S50] · [S51] · [S52] · [S53] · [S54] · [S55]

## Reusable prompts

Replace the bracketed material. Pass only verified evidence to the writer. Keep source notes and narrated words separate. The companion planner fills in the topic and its known pitfalls.

### Find the story

```text
For [audience], propose 12 questions about [subject] that someone can understand in two seconds. Give the curiosity gap, a visible first shot, a single-sentence answer and an original demonstration. Flag topics where accurate visuals will be difficult. Avoid health, investing and breaking news.
```

### Research and challenge

```text
Investigate [question]. Find two independent sources, preferably a primary document and a credible explainer. For each claim return its URL, publisher, relevant section, supporting evidence, scope and confidence. Say which pages you could not access. Find the strongest exception. Never invent a quotation, measurement or link.
```

### Write the voice track

```text
From [approved evidence] only, write three opening lines and one 75–85 word [language] script. Start on the puzzle. Answer within the first third, show the mechanism in two steps and finish with a familiar example. Use speech, no greetings or hype. Then map every factual sentence to its source ID outside the narration.
```

### Build the storyboard

```text
Split [approved script] into six timed shots totalling [duration]. Give narration, one visual change, short caption, source ID, asset type and failure risk for each. Use manual diagrams for all precise relationships. Suggest an original low-cost alternative for each paid shot.
```

### Direct a motion shot

```text
Use [approved reference image] as the first frame. Keep the same object, materials, position and lighting. In five seconds, [one action]. Locked camera. Preserve the silhouette, background and object count. No narration, labels, logos or cuts. List what I should inspect for continuity.
```

### Run an independent review

```text
Compare [script, frame descriptions and caption] with [evidence]. List unsupported claims, misleading implications, wrong units, unlicensed material, pronunciation risks, missing AI disclosures and words to cut. Give the smallest fix and mark any remaining decision requiring a person. Do not certify unseen footage.
```

## Publishing checklist

Set up a public Creator account for a discovery-focused pilot. Use an original profile mark, a clear bio and one cover style. Check Account Status and the professional dashboard for guidance available to you.

> **Treat realistic AI narration as a disclosure step**
>
> Meta requires the disclosure tool for digitally created or altered realistic-sounding audio or photorealistic video in organic posts. A realistic AI voice can qualify even over drawings. As of 2 December 2026, Meta says unlabelled realistic AI material, and sometimes posting profiles, may be excluded from recommendations. [S01] [S02]

### Release checklist

- [ ] **Evidence** — Match every factual sentence and diagram to a source. Check names, pronunciations, dates, units and uncertainty. Keep a record of the read date.

- [ ] **Originality** — Use your own argument, edit and demonstration. Avoid reposts and watermarked test outputs. Leave required provenance labels and metadata intact. [S03] [S04] [S12]

- [ ] **Rights** — Keep each asset URL, maker, licence, proof of purchase and permitted use. Get permission or a suitable licence before reusing source artwork. Check identifiable people, brands and implied endorsement. [S15] [S17] [S19] [S23] [S31]

- [ ] **Audio** — For a Meta-only release, use music specifically cleared for that use, such as suitable Sound Collection tracks. Keep a separate music-free export for reuse elsewhere. [S08]

- [ ] **Phone review** — Watch muted, then at low volume, then once with headphones. Check the cover crop, caption timing, duplicate subtitles, visual glitches and final word. Ask a reviewer to explain the answer in one sentence.

- [ ] **Disclosure** — Use the in-app AI declaration when applicable. Add a plain caption note and mark visual reconstructions. Follow India-specific upload prompts. For paid or gifted work, use applicable ad disclosures separately. [S01] [S02] [S12] [S13]

- [ ] **Publish and log** — Paste the short takeaway and source names. Save the permalink, date, time, export and any disclosure record. Check the live playback. Schedule review at 24 hours and seven days.

If a factual error changes the takeaway, withdraw or correct the post promptly and explain what changed. Keep a correction log and update the reusable template if it contributed.

**Section sources** — [S01] · [S02] · [S03] · [S04] · [S08] · [S11] · [S12] · [S13] · [S15] · [S17] · [S19] · [S23] · [S31]

## Measurement and iteration

Use the first month to build your own baseline. Views alone cannot tell you whether someone understood the answer. Measure attention, usefulness and the time it took to produce each Reel.

| Metric | How to calculate or read it | How to use it |
| --- | --- | --- |
| Opening | Use the skip rate in Edits or early retention where available. [S05] | If viewers leave early, show the result before explaining it. |
| Watch ratio | Average watch seconds ÷ Reel length × 100. For 21s out of 35s, that is 60%. | Replays can push it over 100%. Track completion separately. |
| Shares per 1,000 | Shares ÷ accounts reached × 1,000. 12 shares per 800 reached gives 15. | Which puzzle is worth sending to a friend? |
| Saves per 1,000 | Saves ÷ accounts reached × 1,000. Keep saves separate from shares. | Which examples are useful enough to revisit? |
| Follow conversion | Attributed follows ÷ reach × 1,000, if available for the Reel. | High shares with few follows may warrant a clearer series promise. |
| Production effort | Minutes and cash used per post. Include rejected attempts. | Drop expensive shots if a diagram does the job more clearly. |

### A four-week experiment

1. **Weeks 1–2 / Establish a baseline** — Log the same metrics at 24 hours and seven days. Leave unavailable values blank. Keep length, voice and language steady. Save recurring questions from the comments.

2. **Weeks 3–4 / Change the opening** — Try an outcome-first opening in place of a spoken question. Keep the rest comparable. Where available, use Trial Reels to test with non-followers. Tag those separately from regular posts. [S10]

3. **After the final seven-day window / Pick the next six** — Compare category medians for watch ratio and shares per 1,000 against the pilot medians. Give three slots to the strongest repeatable series, two to the next and one to a new idea. With four per category, treat this as an early signal. Topic and audience differences can explain a result.

**Budget rule** — Upgrade one tool for one month only when you can name the problem, set a spending cap and compare quality or minutes saved with the last batch.

**Section sources** — [S05] · [S09] · [S10] · [S11]

## Automation architecture

For a solo developer, begin with files and a local script. Add an API only where it saves measurable editing time. Keep factual, visual and publication decisions with a person.

```mermaid
flowchart TD
    A["Human-approved episode record"] --> B["Local Python or Node.js script"]
    B --> C{"Valid inputs and budget?"}
    C -->|No| D["Flag missing fields or cost overrun"]
    D --> A
    C -->|Yes| E["Narration and timestamps"]
    C -->|Yes| F["Artwork, clips and source records"]
    E --> G["Caption alignment"]
    G --> H["Remotion template or Resolve timeline"]
    F --> H
    H --> I["FFmpeg audio check and export"]
    I --> J{"Human release approval?"}
    J -->|Revise| A
    J -->|Approved| K{"Can the API handle all required controls?"}
    K -->|No| L["Publish in Instagram"]
    K -->|Yes| M["Create container and wait for readiness"]
    M --> N["Publish once"]
    N --> O["Save media ID and review metrics"]
    L --> O
```

### Implementation phases

| Phase | Implementation | Approval or fallback |
| --- | --- | --- |
| 1–12 Reels | Use the planner, a folder per episode, Sarvam Studio and Edits or Resolve. Duplicate the master project. | Approve sources, narration and the final phone preview manually. |
| Next batch | Use a local Node or Python script to read an approved episode record, validate timing and prepare audio files and subtitles. | If a field is missing, stop that episode and show the field. Keep manual exports usable. |
| Stable layout | Use Remotion in React for timed graphic components or render the same layers in Resolve. Whisper can supply rough timings. FFmpeg can normalise and encode. [S37] [S38] [S39] | Preview three frames per scene and watch the full video. Review commercial licensing if the team grows. |
| Optional publishing | If posting becomes repetitive, use Meta’s documented professional-account flow. Create a Reels container, check readiness, publish once and record the media ID. [S07] | Use native publishing whenever a required AI declaration, music licence or final preview is missing from the API workflow. |

### One record per episode

This example uses the six planned scenes for Pilot 01. The time values are seconds. Replace the speaker placeholder and adjust the timings to the recorded voice before rendering.

```json
{
  "id": "R01",
  "revision": 2,
  "state": "script_approved",
  "question": "Why does a cold bottle get wet?",
  "source_ids": [
    41,
    42
  ],
  "voice": {
    "speaker": "selected_preset",
    "speed": 1.0
  },
  "scenes": [
    {
      "in": 0,
      "out": 4,
      "line": "Where did these drops come from?",
      "visual": "Open on beads outside a visibly sealed, cold bottle.",
      "source_ids": [
        41
      ]
    },
    {
      "in": 4,
      "out": 9,
      "line": "The lid is sealed. Wipe the bottle dry, and the drops come back.",
      "visual": "Wipe one side. Cut to the same angle later. Label elapsed time.",
      "source_ids": [
        41
      ]
    },
    {
      "in": 9,
      "out": 14,
      "line": "Those drops came from invisible water vapour in the air around you.",
      "visual": "Mark the air with a few dots. Label them as a diagram.",
      "source_ids": [
        41
      ]
    },
    {
      "in": 14,
      "out": 21,
      "line": "The bottle cools the air right next to it. When that air reaches its dew point, it’s saturated.",
      "visual": "Use a magnified edge view. A temperature bar lowers to a marked dew point.",
      "source_ids": [
        41,
        42
      ]
    },
    {
      "in": 21,
      "out": 28,
      "line": "Cool it a little more, and some of that vapour turns into liquid on the bottle. That’s condensation.",
      "visual": "Dots gather outside the wall. No arrows cross it. Show one bead growing.",
      "source_ids": [
        41
      ]
    },
    {
      "in": 28,
      "out": 35,
      "line": "It’s also why cold glasses fog up when you step outside into warm, humid air.",
      "visual": "Match the bead to a fogged lens, then return to the bottle.",
      "source_ids": [
        41
      ]
    }
  ],
  "rights_checked": false,
  "ai_reviewed": false,
  "publish_ok": false
}
```

Store the approved evidence, script, narration, visuals, captions and exports in separate subfolders for each episode. Add licence receipts, actual costs and the final timings after recording. Keep account credentials outside these records.

> **Prevent duplicate charges and duplicate posts**
>
> Cache each result by episode, revision, model and input. Save remote job IDs before polling. Retry only temporary failures with increasing delays. For unknown job status, check the existing job before resubmitting. Stop at two paid attempts per shot or at the spend cap, whichever comes first.

**Section sources** — [S07] · [S18] · [S28] · [S29] · [S30] · [S37] · [S38] · [S39]

## Source directory

Each numbered link opens the source used in the playbook. For episodes 4–12, find an independent second reference before approving the script. Permission to cite a source does not automatically include permission to use its artwork, music or footage.

### Instagram, rights and free tools

- **S01** · Meta — [Realistic media and AI disclosure][S01]
- **S02** · Meta — [AI labels and recommendations, Dec 2026 update][S02]
- **S03** · Meta — [Original work and visible watermarks (Spanish)][S03]
- **S04** · Meta India — [How recommendations work in India][S04]
- **S05** · Meta — [Edits timeline, watermark-free export and skip rate][S05]
- **S06** · Instagram — [Edits India listing and automatic captions][S06]
- **S07** · Meta API — [Reels container, specifications and publishing][S07]
- **S08** · Meta — [Sound Collection and rights for commercial use][S08]
- **S09** · Meta — [Reels watch time and new followers][S09]
- **S10** · Meta — [Trial Reels and non-follower tests][S10]
- **S11** · Meta — [Best Practices in the professional dashboard][S11]
- **S12** · MeitY India — [2026 IT Rules FAQ, especially pages 16–19][S12]
- **S13** · ASCI India — [Influencer advertising disclosures][S13]
- **S14** · OpenAI — [ChatGPT Free features and usage limits][S14]
- **S15** · OpenAI — [Consumer terms, input and output rights][S15]
- **S16** · Blackmagic Design — [DaVinci Resolve free desktop edition][S16]
- **S17** · Pexels — [Commercial projects and third-party rights][S17]

### Voice, video and production tools

- **S18** · Sarvam — [Bulbul rates, signup credits and GST treatment][S18]
- **S19** · Sarvam — [Production rights for account-generated audio][S19]
- **S20** · Sarvam — [Content Studio text-to-speech workflow][S20]
- **S21** · Sarvam — [Bulbul voices, languages and code-mixing][S21]
- **S22** · ElevenLabs — [India pricing and monthly billing (Hindi)][S22]
- **S23** · ElevenLabs — [Free, paid and beta usage rights][S23]
- **S24** · Google Flow — [Daily credits and model cost table][S24]
- **S25** · Google Flow — [Visible watermark rules in India][S25]
- **S26** · Runway — [Web plan prices, credits and estimated seconds][S26]
- **S27** · Runway — [Free tier and visible watermark][S27]
- **S28** · Runway Dev — [API prices for video and image generation][S28]
- **S29** · Runway Dev — [API setup and initial payment][S29]
- **S30** · Runway — [Separate web and API balances][S30]
- **S31** · Runway — [Commercial-use rights][S31]
- **S32** · Runway Dev — [Model input sizes and supported ratios][S32]
- **S33** · Brame, 2016 — [Effective educational videos, research review][S33]
- **S34** · Kurzgesagt — [Research, design and source sheets][S34]
- **S35** · Vox — [Why all world maps are wrong, demonstration][S35]
- **S36** · Audacity — [Noise profile and reduction workflow][S36]
- **S37** · OpenAI — [Whisper local transcription and installation][S37]
- **S38** · FFmpeg — [Loudness normalisation and peak controls][S38]
- **S39** · Remotion — [Commercial licensing for individuals and teams][S39]
- **S40** · ElevenLabs — [Starter credit allowance and USD list price][S40]

### Episode research

- **S41** · USGS — [Condensation on glass and glasses][S41]
- **S42** · NOAA / NWS — [Dew point definition][S42]
- **S43** · NASA — [How GPS measures position][S43]
- **S44** · ESA — [Receiver clock offset in satellite navigation][S44]
- **S45** · Royal Museums Greenwich — [Choice of Greenwich and maritime charts][S45]
- **S46** · 1884 proceedings — [International Meridian Conference, final act][S46]
- **S47** · NOAA / NWS — [Sunlight path and sunset colours][S47]
- **S48** · DENSO WAVE — [QR error correction and codewords][S48]
- **S49** · Esri — [Mercator properties and area distortion][S49]
- **S50** · NASA — [Daytime Moon visibility][S50]
- **S51** · Apple India — [Active noise cancellation and microphones][S51]
- **S52** · NOAA — [International Date Line and borders][S52]
- **S53** · ESO — [Atmospheric turbulence and starlight][S53]
- **S54** · US Department of Energy — [Induction fields and cookware][S54]
- **S55** · US Naval Observatory — [Gregorian leap years and century exceptions][S55]

[S01]: https://about.fb.com/news/2026/02/meta-prepares-for-2026-us-midterms/
[S02]: https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/
[S03]: https://about.fb.com/ltam/news/2024/05/ayudando-a-los-creadores-a-encontrar-nuevas-audiencias/
[S04]: https://about.fb.com/news/2026/11/an-update-on-the-content-we-recommend-on-instagram-in-india/
[S05]: https://about.fb.com/news/2025/04/introducing-edits-streamlined-video-creation-app/
[S06]: https://apps.apple.com/in/app/edits-video-editor/id6738967378
[S07]: https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api?entity=request-23987686-ab559ffb-8e2c-4b0a-b43a-5737b6d2f672
[S08]: https://business-auth.facebook.com/business/learn/lessons/advertising-standards-best-practices
[S09]: https://about.fb.com/news/2023/04/instagram-reels-trending-audio-and-gifts-updates/
[S10]: https://about.fb.com/news/2024/12/trial-reels-try-content-non-followers-first-see-what-perfoms-best/
[S11]: https://about.fb.com/news/2024/10/best-practices-education-hub-creators-instagram/
[S12]: https://www.meity.gov.in/static/uploads/2026/02/49d4c4b42fc2d3dce00e0fdcf7ed1389.pdf
[S13]: https://www.ascionline.in/wp-content/uploads/2023/08/GUIDELINES-FOR-INFLUENCER-ADVERTISING-IN-DIGITAL-MEDIA.pdf
[S14]: https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq
[S15]: https://openai.com/policies/terms-of-use/
[S16]: https://www.blackmagicdesign.com/in/products/davinciresolve/
[S17]: https://help.pexels.com/hc/en-us/articles/360042295214-Can-I-use-the-photos-and-videos-for-a-commercial-project
[S18]: https://docs.sarvam.ai/api/getting-started/pricing
[S19]: https://docs.sarvam.ai/api/getting-started/commercial-licensing
[S20]: https://docs.sarvam.ai/creative-tts-generate
[S21]: https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul
[S22]: https://elevenlabs.io/hi/pricing?price.billing_cycle=monthly
[S23]: https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform
[S24]: https://support.google.com/flow/answer/16526234?hl=en
[S25]: https://support.google.com/flow/answer/16353333?hl=en
[S26]: https://runway.com/pricing
[S27]: https://help.runwayml.com/hc/en-us/articles/50404627334547-Free-plan-details
[S28]: https://docs.dev.runwayml.com/guides/pricing/
[S29]: https://docs.dev.runwayml.com/guides/setup/
[S30]: https://help.runwayml.com/hc/en-us/articles/21668552945171-Runway-API-FAQs
[S31]: https://help.runwayml.com/hc/en-us/articles/21668707517587-Can-I-use-the-content-I-made-in-Runway-for-commercial-purposes
[S32]: https://docs.dev.runwayml.com/assets/inputs/
[S33]: https://pmc.ncbi.nlm.nih.gov/articles/PMC5132380/
[S34]: https://kurzgesagt.org/what-we-do?visit=videos
[S35]: https://www.youtube.com/watch?v=kIID5FDi2JQ
[S36]: https://www.audacityteam.org/features/noise-reduction/
[S37]: https://github.com/openai/whisper
[S38]: https://www.ffmpeg.org/ffmpeg-filters.html#loudnorm
[S39]: https://www.remotion.dev/pricing
[S40]: https://elevenlabs.io/pricing
[S41]: https://www.usgs.gov/water-science-school/science/condensation-and-water-cycle
[S42]: https://forecast.weather.gov/glossary.php?word=Dew+Point
[S43]: https://spaceplace.nasa.gov/gps/en/
[S44]: https://www.esa.int/articles/about-us/directorates/resilience-navigation-and-connectivity/navigation/how-satellite-navigation-works
[S45]: https://www.rmg.co.uk/stories/time/what-prime-meridian-why-it-greenwich
[S46]: https://www.gutenberg.org/files/17759/17759-h/17759-h.htm
[S47]: https://www.weather.gov/fgz/SkyBlue
[S48]: https://www.qrcode.com/en/about/error_correction.html
[S49]: https://doc.esri.com/en/arcgis-pro/latest/help/mapping/properties/mercator.html
[S50]: https://science.nasa.gov/moon/top-moon-questions/
[S51]: https://support.apple.com/en-in/108918
[S52]: https://oceanservice.noaa.gov/facts/international-date-line.html
[S53]: https://eso.org/public/teles-instr/technology/adaptive_optics/
[S54]: https://www.energy.gov/articles/making-switch-induction-stoves-or-cooktops
[S55]: https://aa.usno.navy.mil/faq/leap_years
