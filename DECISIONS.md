# Decisions

- Created `.venv` with `uv venv --python 3.11 .venv` because `py -0p` only had Python 3.14 while `uv` had Python 3.11.18 installed locally.
- Chunks are indexed with their section heading, because vendor register sections never named their vendor.
- The graph route sends linked chunks instead of a fact list: the facts repeated the chunk text and took 38-49% of the sampled prompts.
- `CONF_THRESHOLD` raised from 0.55 to 0.70, chosen on the 30 evaluation questions with the new retrieval.
