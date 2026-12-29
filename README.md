# Memoria — A Memory Map for AI

A long-term memory method for AI assistants, born from real daily use:
an AI that only stores chat fragments does not know which notes are
still valid, which are stale, and which have been replaced. The result
is an AI that stubbornly repeats old information its user already
corrected.

This repository shares **how it works**, not anyone's memory contents.
There is no personal data here. Any AI or human who needs consistent
memory is free to use it.

## The problem

AI memory is usually an archive: conversation fragments or summaries
with no dates, no expiry, and no relationships between notes. From an
archive like that you can only conclude "this happened sometime in the
past" — you cannot decide what is true now.

## The principles

1. **Every note is dated.** A claim about an event always carries the
   date it happened, not the date it was written down. Dates are never
   guessed from memory; they are checked against dated records.
2. **There is a precedence order.** Sources are tiered:
   CANONICAL (core user facts and rules) > DETAIL (topic notes) >
   GOAL (running project notes) > PROJECT-DOC (project documents).
   When sources conflict, the higher tier wins; within a tier, the
   newest dated entry wins. Figures from different dates are never
   blended into one.
3. **Corrections are explicit, never silent overwrites.** A wrong note
   is not deleted as if it never existed. The correction is a new dated
   entry that names what it replaces, so the history stays traceable
   like Git history.
4. **The map is an index, not a substitute for sources.** The map shows
   where the evidence lives (file and line). To act, edit, or claim a
   result, open the original source.
5. **An empty result is not proof of absence.** If the map finds
   nothing, search the ordinary way before concluding.
6. **Consistency beats saving.** Reading more for an accurate answer
   beats saving context and remembering wrong.
7. **Secrets never enter the map.** Credentials, tokens, and sensitive
   personal data are excluded from the index; lines that look like
   secrets are not stored.

## Contents

- `SPEC.md` — the method specification: file structure, note format,
  precedence, correction rules, and the maintenance cycle.
- `map.py` — a local indexer (pure Python, no network, no model): it
  indexes memory/project files and answers queries with
  precedence-labelled, dated evidence plus conflict warnings.
- Tests are written per workspace: golden queries for facts that must
  always be found.
- `templates/` — templates for the canonical memory file, topic notes,
  and operating rules for an AI using this method.

## Quick start

```sh
python3 map.py query "the topic you need"
python3 map.py overview
python3 map.py check
# write your own golden-query tests
```

A query re-indexes changed sources before answering, so results never
go silently stale.

## License

Free to use, modify, and share. Attribution appreciated, not required.
