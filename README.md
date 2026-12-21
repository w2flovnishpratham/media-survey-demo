# Media Survey Demo

Upload two Excel files of comments, click Generate, and download a PowerPoint report. By default everything runs on one computer: no LLM, no cloud, no login. Optional AI agents can be switched on. All sample data is invented.

To install and run it, see [RUN.md](RUN.md).

## Folders

| Folder | Owner | What it holds |
|---|---|---|
| `Raghav_Dummy/` | Team A (Ayush, Raghav, Arjit) | Demo engine, keyword rules, Excel fixtures, PPT generation |
| `Prems_Work/` | Team B (Prem, Nikita) | Dashboard, API, `_bridge.py` integration files, tests |

`launcher.py` does setup, run and test on every system. The `.bat` and `.sh` files only call it.

## How a run works

1. The dashboard (Next.js) sends both files to the API (FastAPI), which checks them and creates `Prems_Work/runs/<id>/`.
2. Generate starts a background job. `engine_bridge.py` launches `Raghav_Dummy/run_pipeline.bat` (`.sh` on Mac and Linux), which calls `run_pipeline.py`.
3. That runs `run_media.py`, `check_integrity.py` and `build_decks.py`, then `callback_bridge.py` reports success or failure to the API.
4. A run is marked Completed only if the engine exited cleanly, the callback arrived and the PPT opens.

## Optional AI agents

Off by default. Turn them on in `.env` (see RUN.md). The code is `Raghav_Dummy/pipeline/agents.py`.

1. **Reader** labels each comment with a sentiment and theme.
2. **Writer** drafts the summary, what is working, and one recommendation per problem theme.
3. **Checker** compares the draft with the facts. Problems go back to the writer, for at most three drafts.

The writer also names the comment behind each point. Normal code checks that it is about the same side (agency or client) and copies the quote. Counts and quotes always come from normal code, and text with a number that is not in the facts is rejected. If the AI fails, the report still finishes: the keyword rules label the comments, or the AI text is left out, and the dashboard says why. With AI on, comments are sent to OpenRouter and the company that hosts the model, which may keep them on free models. The original brief says no LLM in the demo and that Team A owns the production LLM, so get approval before using it with real comments.

## Replacing the dummy engine

Keep the contract described at the top of `engine_bridge.py`. The API and dashboard then need no changes, except that `run_media.py` must also write `summary.json` (the counts) in its output folder. For long runs raise `ENGINE_TIMEOUT_SECONDS` (default 3600).

## Assumptions

- The two files have the same columns, so the app cannot detect if they are swapped. It does reject the same file chosen twice.
- "Most negative direction" is the direction with the larger share of negative comments. It is what the feedback direction filter uses.
- Limits: 10 MB and 5,000 rows per file. Rows with no comment are skipped.
- Up to two runs are processed at the same time. The dashboard starts one at a time.

## Test status

All 25 automated tests and a full 2-minute browser run were done on macOS with Python 3.13 and Node 26. **It has not been run on Windows yet.** The AI agents were also tried with real free models on the sample comments: NVIDIA Nemotron 3.5 Super labelled all 48 as expected. GLM 5.3 free was too busy to answer that day. Use the Windows checklist in RUN.md before the demo.
