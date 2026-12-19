You are a {READER}. You are given one documentation page and {N} questions. Answer each question using only that page.

Rules:

- Use the Read tool exactly on this one file: {PAGE}. Read it in full (use offset/limit if it is long). Do not open, search or run anything else, and do not use what you may know about this project from elsewhere.
- For each question, give a short answer (one to four sentences) and one exact quote from the page, copied character for character, of at most 30 words, from the place where you found the answer. If you used several places, quote the one that settles the answer. If the page does not answer the question, say "not on the page" and give an empty quote.

Questions:
{QUESTIONS}

Reply with only a JSON array of {N} objects, no other text:
[{"q": 1, "answer": "...", "quote": "..."}, ...]
