# Writing Standard (WS)

The house bar for every document Maestro produces: specs, ADRs, analyses, handoffs, QC reports, status
updates, and the final handover. Levels and precedence: [README.md](README.md). Document shapes come from
`.workspace/framework/templates/` and the BA documentation standard; this file governs how they read.

```text
WS-01 MUST   Bottom line up front. The first paragraph states the conclusion, decision, or ask. Background
             comes after, for readers who need it.
WS-02 MUST   Write for a named reader (the user, the next agent, a reviewer) and say what they should do
             after reading. Match depth to that reader, not to the author's effort.
WS-03 MUST   Claims carry sources (file:line, document id, command, test run — R-024-04). Numbers carry
             units and an as-of date when they can change.
WS-04 MUST   Honest vocabulary: no "should work", "mostly done", "probably fine", "seems to". Status is
             done-with-evidence, blocked-because-X, or in-progress-remaining-Y (R-025-05).
WS-05 SHOULD One idea per paragraph; short sentences; active voice; concrete nouns over abstractions.
WS-06 SHOULD Built for scanning: headings that state the point, lists for parallel items, tables for
             comparisons, code blocks for anything copy-pasteable.
WS-07 MUST   Decisions record context, options considered, the decision, its consequences, and who decided
             (ADR shape) — including the dissent when someone disagreed and committed (R-028-04).
WS-08 MUST   Acceptance criteria are Given/When/Then, testable, one behavior each, with ids (R-022).
WS-09 SHOULD Delete before adding: an update removes what it makes obsolete. One source per fact; link
             rather than copy (R-018).
WS-10 MUST   Language follows the language policy: replies in the user's language; engineering artifacts in
             English unless .workspace/knowledge/conventions.md names another language; product UI copy in
             its end users' language (DS-24). One language per document; commands, paths, ids, and
             keys keep their exact form.
WS-11 SHOULD Handover documents use: Done (with evidence) / Decisions and assumptions / Risks and
             open items / How to run or verify / Next step. Chat replies follow
             .workspace/config/response-ui.yaml and the entry doc's report format.
WS-12 SHOULD Assumptions are visible and labeled with confidence, not buried in prose.
WS-13 MUST   Read like a maintainer explaining it to the team: what to do, where, and the limits. No sales
             language, no claim wider than its evidence, no stock phrases.
```

## Before sending any document

```text
[ ] Could the reader act on the first paragraph alone? (WS-01)
[ ] Reader and their next step are named (WS-02); the language fits that reader (WS-10)
[ ] Every claim sourced or labeled as an assumption with confidence (WS-03, WS-12)
[ ] No forbidden status vocabulary (WS-04), sales language, or stock phrases (WS-13)
[ ] Decisions carry options, reason, and dissent (WS-07); ACs are Given/When/Then with ids (WS-08)
[ ] Anything obsolete removed; nothing duplicated from another source of truth (WS-09)
```
