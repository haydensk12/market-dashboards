# Finance technicals flashcards: deck spec

Decks feed an interview-prep flashcard game on a public website (`site/learn/technicals.html`). A player picks one or more industries; a card shows a question; they answer out loud, reveal the model answer, and self-grade.

## Research rules

- Find technical interview questions that public sources report being asked, preferably at the most prestigious firms in the industry. Good sources: Glassdoor and Indeed interview reports, Wall Street Oasis threads, eFinancialCareers, Mergers & Inquisitions, Breaking Into Wall Street free articles, Wall Street Prep free articles, CFA Institute, Investopedia, university career-center guides, firm career pages, Fed and SIFMA education pages.
- **Write every question and answer in your own words.** Do not copy question lists, answers or explanations verbatim from any source (most of these guides are copyrighted). Facts and the idea of a question are fine; wording must be original.
- `firms`: list a firm **only if a source you actually read says the question, or one very close to it, was asked there**. Otherwise use `[]`. Never guess. "Commonly asked across bulge-bracket banks" goes in `note`, not `firms`.
- `source`: the page that best supports the question being asked in interviews (or, for a standard concept, an authoritative page for the answer). It must be a real URL you opened.
- Answers must be correct. Check every number in a math answer twice. State any conventions you assume (day count, compounding, tax rate).

## Mix (per industry deck)

- **30 cards**: **15 `basic`** (short conceptual question, answer 2 to 5 sentences) and **15 `technical`** (in-depth: walk-throughs, multi-step reasoning, at least **10 of the 15 involve math** with numbers the player can do by hand or in their head, `math: true`).
- Cover the topics interviewers actually emphasize for that industry, from fundamentals to harder material. Avoid near-duplicates within the deck.

## File format

Write `site/learn/technicals/<slug>.js` (UTF-8, plain JavaScript, no imports):

```js
/* <Industry> technicals deck. Questions and answers written for this site; sources listed per card. */
(window.TECH_CARDS = window.TECH_CARDS || []).push(
  {
    id: "ib-001",                       // slug prefix + 3 digits, unique
    industry: "Investment Banking",     // exactly the industry name given to you
    level: "basic",                     // "basic" | "technical"
    math: false,                        // true if solving needs arithmetic
    topic: "Accounting",                // short topic label (2-3 words)
    q: "Walk me through the three financial statements.",
    a: "Model answer in plain text. Use \n\n between paragraphs. Use \n- for bullet lines.",
    steps: "",                          // technical/math cards: worked solution, one step per line (\n). "" if none
    firms: ["Goldman Sachs"],           // only if a source says it was asked there; else []
    note: "",                           // optional context, e.g. "A favorite first question in superday rounds."
    source: { name: "Wall Street Oasis", url: "https://..." }
  },
  ...
);
```

- Plain text only, no HTML, no LaTeX. Write math like `PV = 100 / 1.05^2 = 90.70`, use `x` or `*` for multiply, `%` for percent.
- Keep `a` under ~120 words for basic cards and ~200 for technical (put the arithmetic in `steps`).
- Escape quotes properly so the file parses. After writing, run `node --check` if available, otherwise `py -c` with a quick JSON-ish sanity read, or re-read the file to make sure the syntax is valid (balanced braces, commas between objects, no trailing text).

## When done

Reply with: number of cards (basic/technical/math), the list of firms you tagged with the source behind each, any answer you were unsure of, and the sources you used.
