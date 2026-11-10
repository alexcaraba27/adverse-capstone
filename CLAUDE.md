## HQ sync

This project is tracked in HQ at `~/hq/projects/adverse/`. At the end of every session, before your final message, update it:

1. **STATUS.md**: update it to reflect where things stand now. Keep these sections and headings exactly: `## Current state`, `## Done`, `## Next steps` (checkboxes `- [ ]` / `- [x]`), `## Blockers`, `## Open questions`. Write `- None` when a section is empty. Keep what I wrote: only tick a next step when that work is actually finished, only remove an item I've said is dropped, and only add next steps we agreed on this session. Describe progress as precisely as it is ("started X", not "X works").
2. **log.md**: under today's date heading (`## YYYY-MM-DD`, add it at the end if missing), add 1–3 bullets on what actually changed this session: what was built, decided, or learned. Facts only, no plans. Only log sessions that created or changed files in this project or produced a decision. A session that only read, reviewed, or answered questions gets no log entry, even if you learned something about the project.
3. **outputs/**: if the session produced a major artifact (report, doc, PRD, design, screenshot), copy it into `outputs/` with a clear filename. Add demo, deploy, or repo links to `outputs/links.md` as `- [Title](url) — note`.
4. **project.json**: change `stage` (Idea, Researching, Building, Launched, Paused, Killed) only if I say the stage changed.

Never invent progress. Only edit files inside `~/hq/projects/adverse/` for this.
