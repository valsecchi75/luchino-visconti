<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Luchino Visconti: idea, story, storyboard, clip. For Claude Code and Codex." src="assets/banner-light.svg" width="100%">
</picture>

**English** · [Italiano](README.it.md)

### A production director for AI-made video, living inside your code editor.

From the first idea to approved clips (ads, UGC, short films, features) through a guided conversation in **Claude Code** or **Codex**.

[![Version](https://img.shields.io/badge/version-0.1.0-C9A227?style=flat-square)](#roadmap)
[![License: MIT](https://img.shields.io/badge/license-MIT-1A1714?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-1A1714?style=flat-square)](#install)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-1A1714?style=flat-square)](#safety-and-privacy)
[![Tests: 196](https://img.shields.io/badge/tests-196-1A1714?style=flat-square)](#tests)

[Why](#why) · [How it works](#how-it-works) · [Install](#install) · [Commands](#the-engine) · [Safety](#safety-and-privacy) · [Roadmap](#roadmap)

</div>

---

> [!NOTE]
> **Version 0.1.0 lays the foundations.** It ships the engine and the `/ciak` start command. Together they open a project, set a spending cap, record approvals and tell you where you are.
> The creative phases (idea, style, story, storyboard, shooting) come in later versions.
> In this version **no command generates images or video, goes online or spends money.**

## Why

Making a video with AI today means jumping between chats: a prompt here, a reference image there, a good take that you cannot find a week later. Work gets lost between sessions. In long conversations, the language model forgets the rules.

Luchino Visconti is not a video generator. It is the system *around* the generators, built on three ideas:

<table>
<tr>
<td width="33%" valign="top">

**An archive that lasts**

Style, characters, products and locations are approved once. They then stay in a library and get reused in every video of the same project.

</td>
<td width="33%" valign="top">

**State lives in files**

What exists, what is approved and what is missing is computed by the engine from what is on disk, not taken from chat memory. Resume in a new chat, or in another tool, and nothing is lost.

</td>
<td width="33%" valign="top">

**Rules enforced by code**

The rules that must not break are enforced by a program, not by the model's good intentions. The model talks; the engine checks.

</td>
</tr>
</table>

## How it works

The work is split into phases. Each one ends at a **gate**: your *yes*. The engine records it together with the **fingerprint** (hash) of the files you saw. If a file changes after your yes, the approval no longer holds: *modified* is not *approved*.

```mermaid
flowchart LR
    P0["<b>0 · Ciak</b><br/>project, spending cap"]:::now
    P1["<b>1 · Idea</b><br/>interview → brief"]
    P2["<b>2 · Style</b><br/>from your examples"]
    P3["<b>3 · Elements</b><br/>characters, products, places"]
    P4["<b>4 · Story</b><br/>script + pacing critique"]
    P5["<b>5 · Storyboard</b><br/>shots, camera, timing"]
    P6["<b>6 · Package</b><br/>prompt for the chosen model"]
    P7["<b>7 · Shoot</b><br/>generate, check the take"]
    P0 -->|yes| P1 -->|yes| P2 -->|yes| P3 -->|yes| P4 -->|yes| P5 -->|yes| P6 -->|yes, per spend| P7
    classDef now stroke:#C9A227,stroke-width:3px
```

| # | Phase | What happens | Gate |
|:-:|---|---|---|
| **0** | **Start (`/ciak`)** | **New or existing project, spending cap, where you are** | **the spending cap** ✅ *available* |
| 1 | Idea | An interview, one question at a time, with suggested answers. Out comes the brief | the brief |
| 2 | Style | From the examples you send to a style block, with a test image | the style |
| 3 | Elements | Sheets for characters, products, props and locations | one per element |
| 4 | Story | Treatment and script, then an independent critique of the pacing | the story |
| 5 | Storyboard | Shots with duration, camera, action, emotion, elements in frame | the storyboard |
| 6 | Package | Each shot translated into the prompt of the chosen model, with references | every spend |
| 7 | Shoot | Generation, take check, limited retakes | every clip |

Between gates the system works on its own; it stops only at the gates.

## Install

You need **Python 3.10 or later**. The video phases coming later will also need **ffmpeg**; `doctor` tells you whether it can find it.

```bash
git clone https://github.com/valsecchi75/luchino-visconti.git
```

<details open>
<summary><b>Claude Code</b></summary>

```bash
claude plugin marketplace add "<path to luchino-visconti>"
claude plugin install visconti@luchino-visconti
```

Then, in a session, type `/visconti:ciak` (or `/ciak`).

Claude Code asks for permission before running the engine. To skip the prompt for the engine only, add a permission rule limited to `visconti.py`.

</details>

<details open>
<summary><b>Codex</b></summary>

```bash
codex plugin marketplace add "<path to luchino-visconti>"
codex plugin add visconti@luchino-visconti
```

Codex works on a copy made at install time: reinstall after updating the repository.
Codex's default sandbox cannot write to `~/.luchino-visconti/`, where keys are stored, so run `keys set` in a regular terminal.

</details>

<details>
<summary><b>The engine on its own, without an agent</b></summary>

```bash
python "skills/ciak/scripts/visconti.py" doctor
python "skills/ciak/scripts/visconti.py" new-project "D:/Work/Can spot" --name "Can spot"
python "skills/ciak/scripts/visconti.py" --project "D:/Work/Can spot" status
```

</details>

> [!IMPORTANT]
> In this version **the conversation, the engine's messages and the project folders are in Italian.** The code and the JSON field names are in plain English.

## What is in this version

### The engine

A command-line program in Python, **standard library only**: there is nothing to install beyond Python. It lives in `skills/ciak/scripts/visconti.py`.

| Command | What it does |
|---|---|
| `new-project "<folder>" --name "<name>"` | Creates a project: `visconti.json`, the register folder and a `.gitignore` that keeps keys and heavy files out |
| `new-production "<name>"` | Opens a production (a single video) inside the project, with its working folders |
| `budget set <amount> --words="<words>"` | Sets the spending cap, in US dollars, and records your exact words |
| `approve <what> "<path>" --production <id> --words="<words>"` | Records a yes: what, your words, the date and the fingerprint of every approved file |
| `spend` | How much has been spent, how much is left, per production |
| `status` | Project state and next step, computed from the files. `--json` for JSON |
| `keys check` | Which service keys are present and which are missing: names only, never values |
| `keys set <NAME>` | Stores a key. You run it in your own terminal (on Windows: PowerShell or Windows Terminal, not Git Bash). The value is typed hidden and never passes through the chat |
| `doctor` | Checks the computer: Python, ffmpeg, the user folder, the key file |

<details>
<summary><b>Options and exit codes</b></summary>

- `--project "<folder>"` picks the project and goes **before** the command. Every command has its own help: `<command> --help`.
- `0` means success.
- On failure the engine prints one line starting with `ERRORE:` and exits with:
  - `2`: wrong usage, or an operation that cannot be done, disk errors included;
  - `3`: a state file is damaged, or an unexpected error.
- Exit code `1` is reserved for the spending gates coming in later versions.
- Run without a command, the engine shows its help.

</details>

### The `ciak` skill

`skills/ciak/SKILL.md` teaches the agent how to lead the conversation:
- one question per message, in plain words;
- the engine runs for everything that matters;
- the result is reported back, and errors are never worked around.

In Claude Code you call it with `/visconti:ciak` or `/ciak`. In both tools it also starts when you write «ciak» or say you want to make a video.

Two reference files explain what differs between Claude Code and Codex: permissions, sandbox, and how a skill is called.

<details>
<summary><b>The registers, and how a project is laid out</b></summary>

Each project has a `registro/` folder for append-only files.
- `approvals.jsonl` is created at the first yes; setting the spending cap counts as a yes.
- The registers for spending (`spend.jsonl`) and for jobs sent to models (`jobs.jsonl`) come with generation.
- Only the engine writes to them, and what goes in is never rewritten. There is always a trace of who said yes, to what, and with which words.

```
<project>/
  visconti.json          name, date, signature, spending cap
  libreria/              style, characters, props, locations (reusable)
  produzioni/
    <YYYY-MM-DD>-<name>/
      01-idea/  02-storia/  03-storyboard/  04-pacchetti/  05-riprese/  clip-approvate/
  registro/              approvals and spending, written only by the engine
  .gitignore             keeps keys and shoots out
```

</details>

## Safety and privacy

> [!TIP]
> **Free, and it charges nothing.** The plugin contains no payment system. The *spending cap* is a limit you set on what you are willing to spend at the generation services you will use with your own keys. It exists to stop spending, not to make it happen.

- **In this version no command goes online.** The engine only reads and writes files on your computer.
- **Keys never pass through the chat.**
  - You type them in your terminal with `keys set`, without seeing them.
  - They live outside every project, in your user folder (`~/.luchino-visconti/`).
  - The engine shows key names, never values. `doctor` checks that the key file exists without opening it.
- **Keys are stored in a plain text file** (`~/.luchino-visconti/secrets/chiavi.env`).
  - On systems other than Windows, the engine makes it readable by you only.
  - On Windows it is protected by your user folder.
  - The `VISCONTI_HOME` environment variable moves the folder.
- **If you paste a key into the chat,** the skill tells you not to, does not repeat it, and shows you the right way to store it.
- **Nothing hidden.** No telemetry, no external dependencies, no code downloaded at start-up. All the code is here, readable.
- **No names in projects.** If you do not say who signs, projects and approvals are signed «Luchino Visconti».
- **Your words stay in the project.** Every yes is recorded in `registro/` with the exact words you wrote. If you put a project under git and publish it, you publish those too.

## Tests

From the repository root:

```bash
python -m unittest discover -s tests -v
```

196 tests. On Windows one is skipped, because `0o600`-style file permissions do not exist there.

## Roadmap

- [x] **Foundations:** engine, `/ciak`, approvals with fingerprints, registers, keys, spending cap
- [ ] **The narrow slice:** a 15-second spot from idea to approved clip, with generation done by hand. It covers idea, style, product sheet, story, storyboard, package and take check
- [ ] **Model register and first API generation:** a confirmation code before every spend, and the cost written next to every file
- [ ] **Screen tests:** a shot dictionary, tried model by model
- [ ] **The board:** a page showing library, productions, storyboard, takes and spending
- [ ] **The full craft:** every directing skill, the language of cinema, interviews for every form of work

## License

[MIT](LICENSE): use it, modify it and redistribute it, keeping the license notice.

## The name

A tribute to a great Italian film director. The project has no connection with him, his heirs or whoever manages his work.
