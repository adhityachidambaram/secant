# How to apply the merged build

The branch `secant-court-port` sits on the team's commit `c0d920c` and adds 6 commits. Nothing has been pushed.

## From the git bundle (keeps history)

```bash
git clone https://github.com/adhityachidambaram/secant.git && cd secant
git fetch /path/to/secant-merged.bundle secant-court-port:secant-court-port
git checkout secant-court-port
sh scripts/run_all.sh          # 84 tests, every bundle, Court demo, usage declaration, baselines
```

To share it with the team, push the branch and open a pull request (`git push origin secant-court-port`).
That step reaches the shared repo, so it is the repo owner's call.

## From the zip (no history)

Unzip `secant-merged.zip`, then `pip install -r requirements.txt && sh scripts/run_all.sh`.

## Docker

`docker build -t secant . && docker run --rm -v "$PWD/outputs:/app/outputs" secant`

## Model

The run needs no model. To add one, set `SECANT_API_KEY` (Gemini, the default in `config/model_config.yaml`) or
`SECANT_LLM_PROVIDER=ollama SECANT_MODEL_ID=<model>`; the model that ran is written into every `usage.json`, and
`python -m bench.baselines --n 5 --seed 11` then fills in the one-call and tool-agent baselines.

## What changed

See `MERGE_MANIFEST.md` (every kept, added and removed item mapped to files and tests) and the "Merged build" section of `README.md`.
