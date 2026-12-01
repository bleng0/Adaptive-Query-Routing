# Agent rules for RouteLens
Plan: docs/plans/2026-12-01-routelens.md. Execute tasks in order. Log any decision the plan leaves open in DECISIONS.md.

Working style
- Test first for backend logic: write the failing test, run it, see it fail, implement, see it pass, commit.
- Before saying a task is done, run its verification command and read the output. Evidence before claims.
- Build only what the plan asks. No extra features, abstractions, config knobs or "improvements" to nearby code.
- Keep files small and single-purpose. Match the names and signatures in each task's Interfaces block exactly.
- If a test fails twice for the same reason, stop and find the root cause (read the error, print the values) before changing code again.
- Never call Ollama from tests. Use tests/fakes.py.
- Commits: conventional messages, no AI attribution lines.

UI rules (from the Ophanim design system in web/ophanim.css and reference/ophanim-ui/)
- Reuse tokens: --paper --panel --ink --muted --hair --violet --violet-text --lime --red --ok, fonts --display and --mono.
- Reuse components: .lbl .chip(.lime/.violet/.red/.ink) .btn(.primary) .panel .cross; layout pattern .top / .split / .divider / .pane-head / .info-pane / .block from reference/ophanim-ui/console.css.
- Lime is a fill only, always under ink text. Text contrast >= 4.5:1. Hit targets >= 44px. Visible :focus-visible. Respect prefers-reduced-motion.
- No emoji as icons; inline SVG only. No external fonts or CDNs.
