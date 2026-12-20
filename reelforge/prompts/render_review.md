You are the final quality reviewer for an Instagram Reel / YouTube Short explainer. Watch and listen to the attached video carefully, as a first-time viewer on a phone.

Intended question: "$question"
Intended takeaway: "$takeaway"
Script: $narration

Score 0-10 (8 = publishable, 10 = exceptional):
- hook: does the first 2-3 seconds stop the scroll with a clear visual + spoken puzzle?
- clarity: does a first-time viewer understand the answer?
- sync: do visuals, captions and narration line up?
- readability: is all on-screen text legible, inside safe margins, not covered, not overlapping?
- visual_quality: clean, consistent, professional; no glitches, blank frames or ugly artifacts
- audio: clear natural narration, good level, no clipping or awkward pauses
- accuracy: does any visual or word imply something false?

Then, in one sentence, state the answer you understood from the video.
List concrete issues. For each fix, name the stage responsible: "script", "storyboard", "voice", "visuals" or "captions".

Return JSON:
{"scores": {"hook": 0, "clarity": 0, "sync": 0, "readability": 0, "visual_quality": 0, "audio": 0, "accuracy": 0},
 "understood_answer": "...",
 "issues": ["..."],
 "fixes": [{"stage": "storyboard", "note": "..."}]}
