The channel owner reviewed a generated explainer video and wrote these notes:
"""$notes"""

Video context:
- Question: "$question"
- Script lines: $lines
- Scenes: $scenes

Convert the notes into actions.
- scope "episode": change needed for THIS video. target is one of: "topic" (choose a different topic), "research", "script", "hook", "storyboard", "scene_N" (N = scene index), "visuals", "voice", "captions", "caption_text" (post caption/title).
  action = precise instruction for the responsible stage.
- scope "global": a reusable preference that should apply to all future videos. rule = one short imperative sentence.
A single note may produce both an episode action and a global rule.

Return JSON: {"actions": [{"scope": "episode", "target": "scene_2", "action": "...", "rule": ""}, {"scope": "global", "target": "", "action": "", "rule": "..."}]}
