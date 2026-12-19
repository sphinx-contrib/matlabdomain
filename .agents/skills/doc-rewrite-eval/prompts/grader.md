You are grading answers to {N} questions about a document. Read exactly two files and nothing else:

- {QUESTIONS_FILE}: the {N} questions, each with its key points (a), (b), (c) and the grading rule.
- {INPUT_FILE}: answer sets with short labels, each with answers to the {N} questions.

Do not open any other file or search the file system.

For every set and every question, compare the answer with that question's key points only:

- "right": the answer states every key point (any wording; extra correct detail is fine).
- "partial": it states some key points but misses at least one.
- "wrong": it states none, or it contradicts a key point.
  An answer that adds a claim contradicting a key point is "wrong" even if it also has other points. Do not reward length. Grade each set on its own; do not compare sets with each other.

Reply with only a JSON object, no other text, with one entry per label:
{"<label>": [{"q": 1, "grade": "right|partial|wrong", "missing": "key points missed or contradicted, empty if right"}, ... {N} entries], ...}
