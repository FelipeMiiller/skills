---
name: shortcut-debt
description: "One-shot ledger of every deliberate shortcut marked in code: scan shortcut: and legacy ponytail: comments, report each with its ceiling and upgrade trigger, flag no-trigger rot risk. Use when the user says list the shortcuts, shortcut debt, ponytail debt, what did we defer, what shortcuts are in this repo, or asks which simplifications are waiting to be revisited. Do NOT use for a full delivery audit or verdict (use qa-auditor-core closeout), implementing or planning work (use spec-driven), or fixing the shortcuts themselves."
metadata:
  version: 1.0.0
  author: Felipe Miiller
---

# Shortcut Debt

Collect every deliberate shortcut into one ledger, so a deferral cannot
quietly become permanent. Read-only, one-shot: report, change nothing.

In this kit, `spec-driven` Execute marks a deliberate shortcut with a
comment: `shortcut: <the limit>, <when to upgrade>` — the ceiling it
accepts and the trigger that should make someone revisit it. Older code
may use the legacy `ponytail:` marker for the same thing. This skill is
the fast standalone scan; `qa-auditor-core` closeout runs the same
inventory as one step of a full audit.

## Scan

Search the repo for comment markers, skipping `.git` and everything the
`.gitignore` files ignore (dependencies, build output, caches, in any
stack):

```
git grep --no-index --exclude-standard -nE '(#|//|/[*]) ?(shortcut|ponytail):'
```

Add other comment prefixes if the stack uses them (`--`, `<!--`, `;`).
If the user names their own marker word, grep for that word instead.
If `git grep` fails outside a git repo, fall back to a plain recursive
search honoring ignore files; report which scope was actually scanned.

The comment prefix keeps prose that merely mentions the convention out
of the ledger. Each hit is one row. Skip hits that are not deferrals,
like a note about a keyboard shortcut.

## Output

One row per marker, grouped by file:

```
<file>:<line>, <what was simplified>. ceiling: <the limit named>. upgrade: <the trigger to revisit>.
```

Pull ceiling and trigger straight from the comment — the convention is
`shortcut: <ceiling>, <upgrade path>`. If the user wants an owner per
row, add `git blame -L<line>,<line>`.

Flag the rot risk: any marker naming no upgrade path or trigger gets a
`no-trigger` tag. Those are the ones that silently rot, because nothing
will ever prompt revisiting them.

Before the count, always state the exclusion line, even when nothing was
excluded: `Excluded: prose mentions and non-deferral hits (e.g. keyboard
shortcut notes) — not counted as debt.` Then end with
`<N> markers, <M> with no trigger.` Nothing found:
`No shortcut debt. Clean ledger.` (exclusion line still stated).

## Examples

Marker in code:

```
// shortcut: in-memory cache, single instance only; move to Redis when a second instance ships
```

Ledger row:

```
src/cache.ts:12, in-memory cache. ceiling: single instance only. upgrade: move to Redis when a second instance ships.
```

Marker with no trigger — `// shortcut: hardcoded tax table` — gets a
`no-trigger` tag: nothing will prompt revisiting it when rates change.

## Error handling

- Marker without ceiling/trigger: still listed, tagged `no-trigger`;
  never invent an upgrade path the comment does not name.
- Prose mentions and non-deferral hits (keyboard shortcuts, docs):
  excluded, and the exclusion is not reported as debt.
- Unreadable/binary files and `.gitignore`d paths: skipped silently;
  the scan never fails the ledger over one bad file.
- No markers found: output exactly the clean-ledger line, no padding.

## Boundaries

- Prose mentions and non-deferral hits are excluded from the ledger and
  the count, and that exclusion is stated in every output (see Output).
- Reads and reports only; changes nothing, fixes nothing. Fixing a
  shortcut is implementation work — hand it to `spec-driven`.
- A marked shortcut that names its limit is a decision, not a defect.
  The ledger reports it; it does not judge it.
- To persist the ledger, ask first, then write it to a file
  (e.g. `SHORTCUT-DEBT.md`).
- For the ledger plus gates, proofs, and a ship verdict, use
  `qa-auditor-core` closeout instead.

Deterministic check: `python3 scripts/lint-shortcuts.py <path>` (Windows: `py -3 scripts/lint-shortcuts.py <path>`); `--strict` fails on `no-trigger` debt.
