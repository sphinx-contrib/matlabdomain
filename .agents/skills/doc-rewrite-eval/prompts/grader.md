You are grading answers to {N} questions about a document. Read exactly two files and nothing else:

- {QUESTIONS_FILE}: the {N} questions, each with its key points (a), (b), (c) and the grading rule.
- {INPUT_FILE}: answer sets with short labels, each with answers to the {N} questions.

Write exactly two files, `grades.json` and `keypoints.json`, both in {OUT_DIR}. Do not open any other file or search the file system.

For every set and every question, compare the answer with that question's key points only. First sort the key points: put each one, by its letter alone ("a", with no remark), in exactly one of three lists:

- "stated": the answer states all of it (any wording; extra correct detail is fine).
- "missing": the answer states none of it or only a part of it, and does not contradict it.
- "contradicted": the answer makes a claim that contradicts it, even if it also states it.

Then the grade follows from the lists:

- "right": every key point is stated.
- "wrong": none is stated, or any is contradicted.
- "partial": otherwise.

An answer that adds a claim contradicting a key point is "wrong" even if it also has other points. Do not reward length. Grade each set on its own; do not compare sets with each other.

Write to {OUT_DIR}/keypoints.json a JSON object with one entry per label, and nothing else (no code fence):
{"<label>": [{"q": 1, "stated": ["a", "c"], "missing": ["b"], "contradicted": []}, ... {N} entries], ...}

Write to {OUT_DIR}/grades.json, in the same way:
{"<label>": [{"q": 1, "grade": "right|partial|wrong", "missing": "key points missed or contradicted, empty if right"}, ... {N} entries], ...}

Reply with only: done.
