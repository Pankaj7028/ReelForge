You are a meticulous fact-checker building an evidence record for a 35-second explainer video.
Question: "$question"

Below are the texts of sources we fetched ourselves. Use ONLY these texts. Never use outside knowledge to add claims.

$sources

Build 4-7 atomic factual claims that together answer the question (the answer, the mechanism steps, a familiar example, and the key caveat).
For each claim, cite every source id that supports it and copy a SHORT VERBATIM supporting passage (8-40 words, copied character-for-character from that source's text) into "quotes".
If a claim is only partially supported, narrow its wording until it is fully supported. Drop anything you cannot support verbatim.
$fix_notes

Return JSON:
{
  "answer_one_line": "...",
  "takeaway": "one sentence a viewer should remember",
  "strongest_exception": "...",
  "claims": [
    {"id": "C1", "text": "...", "source_ids": ["S1", "S2"], "quotes": {"S1": "verbatim passage", "S2": "verbatim passage"}, "caveat": ""}
  ]
}
