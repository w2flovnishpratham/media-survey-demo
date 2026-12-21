# Media Survey Demo

Upload two Excel files of comments, click Generate, and download a PowerPoint report. It runs on your own computer. AI is off by default. All sample data is invented.

## Run it on Windows (no Git needed)

### 1. Install two programs

- **Python 3.12 or newer** from https://www.python.org/downloads/. In the installer, tick **Add python.exe to PATH**.
- **Node.js 22 LTS** from https://nodejs.org/.

### 2. Download and unzip

1. Download **[Media_Survey_Demo.zip](https://github.com/w2flovnishpratham/media-survey-demo/releases/latest/download/Media_Survey_Demo.zip)**.
2. Right-click the zip and choose **Extract All**.
3. Open the extracted `Media_Survey_Demo` folder. Click the address bar at the top, type `cmd` and press Enter. A Command Prompt opens in that folder.

### 3. Set up (first time only)

```
python launcher.py setup
```

This takes a few minutes and needs internet once. It ends with "Setup finished".

### 4. Start the app

```
set ENGINE_DIRECT=1
python launcher.py run
```

The browser opens http://localhost:3000. If that port is busy, the window shows the address to use. `set ENGINE_DIRECT=1` keeps it working on computers that block `.bat` files. If `.bat` files are allowed, you can double-click `setup.bat` and then `run.bat` instead.

### 5. Make a report

1. Under **Agency comments**, choose `Raghav_Dummy\fixtures\data\Agency_Comments.xlsx`.
2. Under **Client comments**, choose `Raghav_Dummy\fixtures\data\Client_Comments.xlsx`.
3. Click **Generate report**. It takes about 2 minutes.
4. Click **Download PPT**.

To stop the app, press **Ctrl+C** in the Command Prompt window. To start it again later, repeat step 4.

## Turn on AI (optional)

1. Create a free key at https://openrouter.ai/keys.
2. Stop the app with Ctrl+C.
3. In the project folder, run `notepad .env`. Setup created this file.
4. Paste your key straight after `AI_KEY=`, with no spaces or quotes.
5. Change `AI_ENABLED=0` to `AI_ENABLED=1` and save.
6. Check that the key works: `python launcher.py ai-check`
7. Start the app again (step 4). The dashboard shows "Labelled by AI" on finished reports.

The default models are free: GLM 5.3, and NVIDIA Nemotron 3.5 Super when GLM is busy. Free models allow 50 calls a day; one report uses about 5. With AI on, a report takes about 3 to 5 minutes.

**Keep your key private.** Never put it in a chat, an email or this repository. `.env` is never uploaded, so each computer needs its own copy. With AI on, comments are sent to OpenRouter and the company hosting the model, which may keep them on free models. Use sample data only, unless your company approves.

## Mac or Linux

The same steps, with `python3` instead of `python`, or run `./setup.sh` and then `./run.sh`. More options are in [RUN.md](RUN.md).

## Folders

| Folder | Owner | What it holds |
|---|---|---|
| `Raghav_Dummy/` | Team A (engine) | Demo engine, keyword rules, Excel fixtures, PPT generation |
| `Prems_Work/` | Team B (wrapper and QA) | Dashboard, API, `_bridge.py` integration files, tests |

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
