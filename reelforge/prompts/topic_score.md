Score each candidate short-video question for an explainer channel aimed at $audience.
Give each factor 0, 1 or 2 points:
- curiosity: 2 if the puzzle is grasped in one sentence and makes people want the answer
- evidence: 2 if at least two credible, independent sources clearly support the explanation and its limits
- visible_cause: 2 if a diagram or demonstration can actually SHOW the mechanism
- relevance: 2 if a viewer can connect it to their own daily life in India
- feasibility: 2 if it can be visualised with simple diagrams/illustrations (no real people, brands, or footage we lack)
Also set "blocked": true if the topic touches health/medicine, finance/investing, law, politics, religion, war or breaking news.

Candidates:
$candidates

Return JSON: {"scores": [{"question": "...", "curiosity": 0, "evidence": 0, "visible_cause": 0, "relevance": 0, "feasibility": 0, "blocked": false, "note": "..."}]}
