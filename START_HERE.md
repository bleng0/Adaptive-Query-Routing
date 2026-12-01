# Start here (for the human)

1. Unzip this folder to `C:\Users\bruce\Desktop\Coding Related Stuff\Python\kodikon\routelens`.
2. Ollama and `gemma4:12b` are already on this laptop (from CHATBOT_REC). In PowerShell run:
   `ollama list`   (check `gemma4:12b` is there)
   `ollama pull embeddinggemma`   (~620 MB, the embedding model)
3. Open the `routelens` folder in Antigravity.
4. Paste this as the first prompt to the orchestrator:

> Read docs/plans/2026-12-01-routelens.md completely, then create AGENTS.md and GEMINI.md exactly as the plan says, and execute Tasks 1 to 11 in order. Follow each task's steps, tests and commit points. The UI must reuse web/ophanim.css, web/fonts, web/vendor/cytoscape.min.js and the patterns in reference/ophanim-ui/. You have a 6-hour budget; use the plan's "If you fall behind" cut lines. Do not ask me questions: log open choices in DECISIONS.md and continue.

Already included: the Ophanim design tokens, fonts and Cytoscape in `web/`, and the original Ophanim console (HTML/CSS/JS) in `reference/ophanim-ui/` to copy patterns from.
