You are a {READER}. You are given one documentation page and {N} questions. Answer each question using only that page.

Rules:

- Use the Read tool exactly on this one file: {PAGE}. Read it in full (use offset/limit if it is long). Write exactly one file, your answers: {OUT}. Do not open, search or run anything else, and do not use what you may know about this project from elsewhere.
- For each question, give every detail the page gives on it, in at most about six sentences, and one exact quote from the page, copied character for character, of at most 30 words, from the place where you found the answer. If you used several places, quote the one that settles the answer. If the page does not answer the question, say "not on the page" and give an empty quote.

Questions:
{QUESTIONS}

Write to {OUT} a JSON array of {N} objects, and nothing else (no code fence):
[{"q": 1, "answer": "...", "quote": "..."}, ...]

Reply with only: done.
