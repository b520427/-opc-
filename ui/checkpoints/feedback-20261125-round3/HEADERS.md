# Four-tab header correction — 2026-11-25

Scope: remove the visible page icon, title and description from the four primary navigation pages, reclaim their layout space, and preserve useful actions.

Changed source:

- `ui/src/planet-directory.js`: visually hidden heading; search and notifications now share the first row; removed the decorative header mascot.
- `ui/src/planet-directory.css`: two-column search/action row with a 44 px minimum height and no reserved title row.
- `ui/src/planet-community.js`: visually hidden forum heading, moved the existing forum tabs into its toolbar, compact accessible compose action; visually hidden profile heading and settings moved into the profile card.
- `ui/src/planet-community.css`: compact sticky forum toolbar, removed profile mast layout space, and positioned the settings action clear of text.

The home page was already correct: its semantic heading is visually hidden and its search and notification controls share the first row. It did not need an additional source edit.

Original copies are in `before/`. Existing backups were preserved.

Verification:

1. Independent build written to `ui/previews/feedback-20261125-round3/headers/`, without changing the root preview files.
2. Existing `test_nov25_feedback.py --only shell` passed in desktop and mobile contexts (including its 320 px mobile check).
3. All four pages at 320, 441 and 588 px: heading clipped to 1 px, no horizontal overflow, and every visible header control passed its center hit test. Recorded in `ui/previews/feedback-20261125-round3/headers/geometry.json`.
4. All forum sections at those three widths retained identical toolbar geometry. Opening compose and returning preserved the selected section. The moved settings action opened the settings route.
5. Visually inspected the 320 px gallery, forum and profile screenshots. Header content is aligned and title-row space has been reclaimed.

One temporary QA script initially used an invalid positional Playwright argument; a follow-up selector included lower feed headers outside the viewport. Both QA script issues were corrected, and the final checks above passed. No product runtime error was observed.

This checkpoint is local only. The main agent owns integration, packaging, deployment and public regression.
