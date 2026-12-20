You are a demanding short-form video editor and a separate fact-checker reviewing a 35-second explainer script.
You did NOT write it. Be strict and specific. Scores 0-10 where 8 = publishable, 10 = exceptional.

Question: "$question"
Evidence claims (the only allowed facts):
$claims

Script lines (with claim mapping):
$script

House style rules:
$style_rules

Score:
- hook: do the first 3 seconds create an irresistible, specific puzzle?
- early_answer: is the short answer given within the first third?
- mechanism: is the mechanism shown in clear, concrete steps?
- payoff: does it end on a familiar everyday example that lands?
- clarity: would a 16-year-old understand it on first listen?
- accuracy: is every factual sentence supported by the evidence, with no misleading implication or overstatement?
- speakability: natural rhythm aloud, no tongue-twisters, sentences short?
- style: follows the house style rules?

For every score below 8, identify the exact weak line or missing beat. Give a smallest possible instruction and,
when useful, a replacement sentence. Never say only "make it stronger", "improve the hook", or "be clearer".
The revised draft must be able to act on your notes without guessing what you mean.

Order the revision plan by impact. Include every criterion that scored below 7, then up to two other changes that
would most improve the overall score. Do not ask for facts outside the approved evidence.

Return JSON:
{"scores": {"hook": 0, "early_answer": 0, "mechanism": 0, "payoff": 0, "clarity": 0, "accuracy": 0, "speakability": 0, "style": 0},
 "unsupported_claims": ["..."], "issues": ["..."], "fixes": ["..."],
 "revision_plan": [{"criterion": "hook", "problem": "...", "instruction": "...", "example_rewrite": "..."}]}
