# Setup and run

## Before you start

Install Python 3.12 or newer (tick "Add python.exe to PATH") and Node.js 22 LTS. Setup needs internet access once to download packages. After that the app works offline, unless the AI agents are on.

## Windows

Open Command Prompt in this folder.

```
setup.bat
run.bat
```

### If .bat files are blocked (office computer)

These commands do the same thing:

```
python launcher.py setup
set ENGINE_DIRECT=1
python launcher.py run
```

`ENGINE_DIRECT=1` makes the engine start without its own .bat file. In PowerShell, write `$env:ENGINE_DIRECT="1"` instead of the `set` line. Setup still uses `npm.cmd`, which comes with Node.js. If that is blocked too, ask IT to allow Node.js.

### If downloads are blocked (office proxy)

Ask IT for the proxy or internal package addresses, then set the ones you need before setup:

```
set HTTPS_PROXY=http://your-proxy:port
set PIP_INDEX_URL=https://your-internal-pypi/simple
set NPM_CONFIG_REGISTRY=https://your-internal-npm/
```

## Mac or Linux

```
./setup.sh
./run.sh
```

## Use it

1. The browser opens http://localhost:3000. If that port is busy, the window shows the address to use.
2. Choose `Agency_Comments.xlsx` and `Client_Comments.xlsx` from `Raghav_Dummy/fixtures/data`.
3. Click Generate report. It takes about 2 minutes, which is a simulated wait.
4. Click Download PPT.

Press Ctrl+C in the window to stop the app.

## Options

| Command or setting | Effect |
|---|---|
| `python launcher.py run --fast` | About 5 to 10 seconds per report |
| `python launcher.py run --no-browser` | Does not open the browser |
| `python launcher.py test` | Runs the automated tests |
| `DEMO_DURATION_SECONDS` | Simulated wait, default 120 |
| `FRONTEND_PORT`, `BACKEND_PORT` | Preferred ports, default 3000 and 8000 |

## Turn on the AI agents (optional)

1. Create a key at https://openrouter.ai/keys. The default models are free: GLM 5.3 first, NVIDIA Nemotron 3.5 Super when GLM is busy.
2. Open `.env` in this folder with a text editor (on a Mac, press Cmd+Shift+. in Finder to see it). Paste the key after `AI_KEY=` and set `AI_ENABLED=1`. Save.
3. Test it: `python launcher.py ai-check` (on a Mac, `python3`). To compare models, add their names: `python launcher.py ai-check z-ai/glm-5.3:free nvidia/nemotron-3.5-super-vl:free`
4. Stop the app and run it again.

Free models allow 50 calls a day and 20 a minute (checked 22 December 2026). One report with the sample files uses about 5 calls. With AI on, a report took about 3 to 5 minutes in tests, because free models are slow. There is no simulated wait in that mode. If OpenRouter refuses a free model, check the free-model option in its privacy settings.

Never share `.env` or paste the key in a chat. It is not in the zip, so set it again on each computer.

## Move it to another computer

Download the latest zip from the repository's Releases page (the link is in the README), unzip it and run setup there. If you copy the folder instead, leave out `.env`, `.venv`, `node_modules` and `.next`: setup creates them again. Past reports are in `Prems_Work/runs`; copy that folder only if you want the history.

## If something fails

- The dashboard shows the reason for a failed run. Details are in `Prems_Work/runs/<id>/logs/engine.log`.
- If a run was in progress when the app stopped, it is marked Failed. Upload the files again.

## Windows checklist (not yet run on Windows)

1. `setup.bat` ends with "Setup finished".
2. `.venv\Scripts\python.exe launcher.py test` passes.
3. `run.bat` opens the dashboard. Refresh the page during a run: the status stays.
4. The PPT opens in PowerPoint and shows 48 comments: 18 positive, 14 negative, 8 mixed, 8 neutral.
5. Ctrl+C stops both servers. `run.bat` starts again on the same ports.
