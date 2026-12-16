# Audino terminal reference

Install with the [quick start](../README.md). Run from any directory with the virtual environment active. The default registry lives at ./artifacts. Set AUDINO_HOME or use --output before the command to share a registry across working directories. Public caches stay under ./private/bench. Keep those paths private. The CLI is non-interactive. Global options include --verbose, --no-color, --format table|plain|json and --device cpu|auto|gpu. Redirect JSON stdout for scripts. Errors go to stderr.

```bash
audino doctor
audino data download --dataset music
audino data validate --dataset music
audino data inspect --dataset music
audino train --dataset music --model all --seed 42
audino models list
audino --format json models list
audino benchmark compare --dataset music
audino benchmark compare --dataset ratings
audino benchmark compare --dataset wide
audino tune --dataset music --config benchmarks/grid.json
audino benchmark hardware
audino benchmark latency --dataset music --model user --requests 200
audino report
```

Profiles are demo, music, wide and ratings. The last is an offline rating study. Model names are popularity, artist, user, item, als and bpr. Tune writes a validation-only run. Pass its JSON file to train with --config for the same dataset, or provide a JSON map such as `{"user":{"k":20}}`. Benchmark compare always uses locked reference parameters. Each report gets a new directory with the latest comparison, latency and hardware logs per dataset, device and model. History and feedback are excluded.

```bash
audino demo
id=$(audino --format json models list | python -c 'import json,sys; print(max((m for m in json.load(sys.stdin) if m["dataset"]=="demo"),key=lambda m:m["validation"])["id"])')
audino models inspect "$id"
audino models promote "$id"
audino evaluate "$id"
audino recommend --listener demo --model user --mode discovery -k 3
audino recommend --mode repeat --model bpr
audino recommend --mode similar --track-id 1
audino recommend --listener new --mode artist
audino recommend --save
audino history
```

Use `audino feedback HISTORY_ID TRACK_ID save` or dismiss for a saved list. Track indices belong to that artifact. Feedback is local, opt-in and excluded from training. The original dashboard retains separate SQLite feedback. The synthetic catalog has six artists, so a familiar listener can exhaust new artists. Unknown listeners receive popularity and have no repeat candidates. For a public profile, use a locally known listener ID or inspect results with an unknown ID for fallback. Avoid publishing names or command history.

Start `audino dashboard` for synthetic analytics or pass --db to an existing SQLite store. Use the [Navidrome guide](debian.md) for read-only imports and the original module commands for exports and agent tools. Run `audino serve` for the registry API. Restart after training or promotion. See [deployment](deployment.md).

## Record the terminal

Run `bash scripts/demo.sh` to check readiness and exit or append --keep. The [included recording](demo.cast) uses real synthetic commands. Replay with `asciinema play docs/demo.cast`. Record locally using `asciinema rec -c 'bash scripts/demo.sh' demo.cast` and optionally convert with `agg demo.cast demo.gif`. Use an isolated synthetic registry and review any recording before sharing.
