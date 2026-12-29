# Secant: Level 2 demo video, recording script

**Length:** about 5 minutes. **Screen:** 1920 x 1080. **Works on** today's main (eca814e) and on round 5 (35c16ef); the one step that differs is marked.

## Before you record

- Use the laptop that has the repo. In a terminal, inside the `secant` folder:
  1. `git pull`
  2. `powershell -ExecutionPolicy Bypass -File setup.ps1` and wait for "Ready."
  3. `.venv\Scripts\python -m demo.web`
- The browser opens `http://localhost:8470`. If it doesn't, open that address yourself.
- Click the round person icon (top right), then **Light theme**: small text is easier to read in a video.
- Browser zoom 110 percent, full screen (F11), notifications off.
- Do one full practice run. Then stop the terminal with Ctrl+C and start step 3 again, so the console is empty.
- Record with OBS, or with Windows' own Snipping Tool (Record).
- Keep this file open for the last scene: `tests/handwritten/one_file.json`

## The scenes

### 1. The problem (0:00 to 0:25)
- **Show:** the first page, before you enter.
- **Say:** "Every job is green, and the revenue report is wrong. Several things changed that day. Which one did it? Secant finds out by experiment: it takes each suspect out on a read-only copy, and checks whether the number comes back."

### 2. The abnormal signal (0:25 to 0:55)
- **Do:** click **Enter the demo**. Under "Try it", click **A price rise hides a bug**.
- **Show:** the live run. Don't click; it takes about 6 seconds.
- **Say:** "This is a small parcel company with its own Git repository, database and ledger. I just put two real commits into it and ran the night. One is a price rise that finance agreed to. The other is a bug. Secant was not told. It saw by itself that the report and the ledger disagree."

### 3. The investigation (0:55 to 1:35)
- **Do:** scroll slowly down the live run page, then click **Open the War Room**.
- **Show:** Reported 11,435.72, Independent ledger 17,253.13, then **Suspects**.
- **Say:** "It read the run history, the logs, the code changes and the tables, with tools that can only read. Everything that changed is a suspect. Each one faces the same tests: was it before the alert, does it feed the report, does its output look unusual?"

### 4. The proof (1:35 to 2:20)
- **Do:** click **Replay Lab** in the left menu. Click the experiments one after the other.
- **Show:** without the price rise the report says 11,102.61. Without "Simplify discount handling in staging" it says 17,253.44.
- **Say:** "Take the price rise out, and the number gets worse. Take the discount commit out, and the report meets the ledger again. So the commit is the cause, and the price rise is innocent. No language model decided that. It is computed, and it gives the same answer every time."

### 5. The fix (2:20 to 3:00)
- **Do:** click **War Room**, then **Show the patch**. Scroll through "Recommended action".
- **Show:** the patch, the risk, what is rebuilt after it, how to know it worked, and how to take it back.
- **Say:** "This is the recommendation: the smallest patch, and it leaves the colleague's price rise in. It was tried on the copy first. Here are the risk, everything that depends on it, the checks for afterwards, and the way back. Nothing has been applied."

### 6. The human gate (3:00 to 3:50)
- **Do:** click **Review and decide**, then **Start the review**. Choose **Approve this plan**.
- **Show:** the button is locked: "Open E12 and E11 before approving".
- **Do:** open both pieces of evidence and close them. Type a reason: "Undoing this commit brings the ledger's number back." Click **Approve the plan**.
- **Say:** "It won't let me approve what I haven't read. I can approve, reject, or send it back with a question. My name, my reason and exactly this plan go into the record. And approving still changes nothing: a person carries the plan out."

### 7. After the repair (3:50 to 4:20)
- **Do:** click **Follow the repair**, then **Check the fix**. It says "Not fixed yet."
- **Do:** click **Play the engineer**, then **Check the fix** again. It says "Fixed: every planned check passes."
- **Say:** "Nobody has repaired anything yet, and Secant says so. Now I play the engineer and take the commit back myself. Secant measures the day again, and every check passes."

### 8. When it isn't sure (4:20 to 5:00)
- **Do:** click **New investigation**, **Your own files**, **Choose files**, pick `one_file.json`, then **Investigate these files**. Click **Open the War Room**.
- **Say:** "This is one file about a made-up incident at another company, in its own format and with no ledger. It names the most likely commit, says low confidence, and lists what is missing. It doesn't pretend to be sure."
- **Do:** click **Review and decide**, **Start the review**, **Send it back with a question**. Type "Please add the row counts of the day before." Click **Send back**.
- **DIFFERS:** before the Level 2 patches from this folder are merged, the plan on this page is one general sentence. After them it shows real steps. Don't stop on the plan if you record before the merge.
- **Say, to end:** "Secant. Root cause by experiment, not by suspicion."

## If something goes wrong

- **The page hangs:** Ctrl+C in the terminal, start step 3 again. A new company takes about ten seconds.
- **Port in use:** add `--port 8471` and open that address.
- **A wrong click:** pause, go back, repeat the scene. Cut it later.
- **Evidence numbers:** they can be others than E12 and E11. Read out what the page says.

## After recording

- Save as MP4 and replace `docs/secant_demo.mp4`. GitHub refuses files over 100 MB, so export at 1080p with a lower bitrate if needed.
- If you use a Google Drive link instead, open it once in a private window: it has to play without a sign-in.
- Watch it once to the end with sound.
