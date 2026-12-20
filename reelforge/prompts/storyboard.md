You are the motion designer for a 9:16 explainer video. Turn the script into 5-7 scenes using ONLY the component library below.
Each scene covers one or more consecutive script lines (by index) and must make the viewer SEE what the narration says at that moment.
Never show anything that contradicts physics or the evidence (e.g. water passing through a sealed wall). Prefer precise diagrams over pictures for mechanisms, numbers, maps and time.
Use "Image" for at most 2 scenes (typically the hook object and the familiar payoff). Every scene except Image must be fully specified by props. Keep on-screen text short (<= 6 words per label).

Script lines:
$lines

Series: $series. Visual idea from planning: "$visual_idea"
$fix_notes

COMPONENT LIBRARY (component: props)
- HookTitle: {"title": "<=7 words question", "kicker": "optional 1-3 words", "emoji": "one emoji of the object"}
- BigText: {"text": "<=8 words", "highlight": "one word from text to colour", "sub": "optional <=8 words"}
- IconCard: {"emoji": "one emoji", "title": "<=5 words", "sub": "optional <=8 words"}
- Image: {"motion": "zoom_in|zoom_out|pan_left|pan_right", "labels": [{"text": "<=4 words", "x": 0.0-1.0, "y": 0.0-1.0}]}  (also set scene "image_prompt": a vivid description of ONE subject with no text; and "image_query": 2-4 word stock search)
- Steps: {"title": "optional", "steps": [{"emoji": "...", "text": "<=6 words"}]}  (2-4 steps revealed one by one)
- Compare: {"left": {"title": "...", "emoji": "...", "text": "<=6 words"}, "right": {...}, "verdict": "optional <=6 words"}
- Particles: {"mode": "drift|gather|condense", "label": "e.g. water vapour (diagram)", "wall_label": "e.g. cold bottle wall"}
- Gauge: {"label": "...", "unit": "°C", "from": 30, "to": 10, "mark": 18, "mark_label": "dew point"}
- Waves: {"mode": "single|cancel|interfere", "label": "..."}
- Globe: {"meridian_lon": 0, "rotate_to_lon": 0, "markers": [{"lat": 51.48, "lon": 0.0, "label": "Greenwich"}], "label": "..."}
- MapCompare: {"highlight": "Greenland", "left_label": "Mercator", "right_label": "Equal-area"}
- Orbit: {"center": {"emoji": "🌍", "label": "Earth"}, "orbiters": [{"emoji": "🛰️", "label": "..."}], "label": "..."}
- Timeline: {"events": [{"year": "1884", "label": "<=5 words"}]}
- Counter: {"from": 0, "to": 100, "prefix": "", "suffix": "", "label": "..."}
- Cards: {"title": "optional", "items": [{"title": "...", "sub": "..."}]}  (2-4 cards flipping in)

Return JSON:
{"scenes": [{"line_indices": [0], "component": "HookTitle", "props": {...}, "image_prompt": null, "image_query": null, "emphasis": ["key", "words"], "purpose": "what the viewer understands"}]}
Every script line index from 0 to $last_index must appear in exactly one scene, in order.
