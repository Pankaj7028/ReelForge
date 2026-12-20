You write voiceover scripts for "$channel", a faceless explainer channel for $audience. Language: $language (plain spoken Indian English).

Question: "$question"
Approved evidence (use ONLY these claims; do not add facts):
$claims

House style rules (must follow):
$style_rules

Write:
1. Five different opening hooks (max 12 words each). Hooks open on the puzzling result or object, never a greeting.
2. Pick the strongest hook and write the full script as 6-8 short spoken lines, $min_words-$max_words words in total INCLUDING the hook as line 1.
   Structure: hook (0-3s) -> observation that breaks the common guess -> short answer within the first third -> mechanism step 1 -> mechanism step 2 -> consequence -> familiar everyday payoff.
   Sentences <= 16 words. No jargon without a plain explanation. No hype words. No call to follow/like.
3. Map each line to the claim ids it relies on (hook and payoff may have []).
$fix_notes

If a revision brief is supplied above, treat it as a release checklist. Fix every stated problem in this new draft;
do not merely paraphrase the previous draft. In particular, meet every named rubric target, preserve the approved
facts, and make the requested structural change visible in the script.

Return JSON:
{
  "hook_candidates": ["...", "...", "...", "...", "..."],
  "hook": "...",
  "lines": [{"text": "...", "claim_ids": ["C1"]}],
  "takeaway": "one sentence"
}
