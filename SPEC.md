# Memoria Method Specification

## 1. File structure

```
~/MEMORY.md            CANONICAL: core facts, rules, user decisions
~/AGENTS.md            CANONICAL: how the AI operates, work lessons
~/memory/topics/*.md   DETAIL: one file per major topic
~/memory/YYYY-MM-DD.md daily: dated notes per day
~/workspace/goals/*/GOAL.md  GOAL: running project notes
project documents      PROJECT-DOC
```

MEMORY.md stays compact: only what must always be read. Details live
in topic files and are pointed to from MEMORY.md.

## 2. Note format

Every fact that can change is written with a date and, when needed,
its source:

- `Balance X 1,250 on 2026-12-29 21:14 local time.`
- `The user decided to stop on 2026-12-29: "skip it".`
- Correction: `Correction 2026-12-30: yesterday's figure was misread;
  the correct value is 1,518 ≈ $1.11, not $46.07. Replaces the
  2026-12-29 note.`

The user's exact words are kept for important decisions, because
paraphrasing shifts meaning.

## 3. Precedence

CANONICAL > DETAIL > GOAL > PROJECT-DOC. Within a tier, the newest
dated entry wins. When two sources conflict, the losing one is fixed
immediately so the wrong archive cannot win again later.

## 4. The AI work cycle

Before answering about status, rules, decisions, or history:

1. Query the map: `python3 map.py query "<topic + aspect>"`.
2. Read the precedence-labelled, dated evidence; heed conflict
   warnings.
3. Open the original file before editing, deciding, or claiming.
4. If the query is empty, search with grep or ordinary search. Empty
   is not proof of absence.
5. After learning something durable, write it to the right tier before
   replying to the user. Corrections follow through every affected
   place.

## 5. History snapshots

Periodically (for example daily), snapshot the memory files with their
diffs, like Git history. History is only as good as the dates written
into it; that is why a correction is always a new dated entry, never a
silent rewrite of an event date.

Honest note: history from before this system was installed is a
reconstruction, and must be called a reconstruction, not fact.

## 6. What must never enter

- Passwords, seed phrases, private keys, tokens, verification codes.
- Other people's personal data that the work does not need.
- Undated claims about things that can change.
- Routine progress and tool logs; those belong in project work files,
  not memory.

## 7. Measure of success

The user never has to repeat the same thing, never has to correct the
same mistake twice, and every answer about the past can point to its
evidence: which file, which line, which date.
