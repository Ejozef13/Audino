# Reproduce the research run

Use Python 3.12 on Linux from the checkout root. Keep the ordinary dashboard
environment separate if you only need NumPy. Review [usage terms](../docs/datasets.md)
before downloading for noncommercial research.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-bench.txt
python -m unittest discover -s tests -v
python -m benchmarks.data
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m benchmarks.tune
python -m benchmarks.report
```

The first data command fetches about 8 MB into private/bench and checks SHA-256.
Later runs work offline. The tuner reads grid.json and replaces results.json
and artifacts/benchmark-als-v1.npz. The report replaces results.md and the SVGs.
Keep these outputs together. CPU is the default. The reference run used one
numerical thread on an AMD EPYC 9V74 cloud host. Hardware, library versions,
thread counts and cold optimizer startup affect timing. See results.json for
versions, per-seed scores, validation objectives and loss histories.

For the RX 9070 XT, check the [AMD support matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/)
for your Linux release, kernel and driver. In a separate environment use the
matching AMD-supported PyTorch wheel in place of the CPU install. Check
`python -c "import torch; assert torch.version.hip and torch.cuda.is_available(); print(torch.cuda.get_device_name())"`
then set `AUDINO_DEVICE=cuda` for the tuner. PyTorch uses this device name on
ROCm. Leave the variable unset for CPU. NumPy, SciPy and evaluation stay on
CPU. GPU results may differ. No cloud account or local LLM is required.

The two evaluate modules expose evaluate(train, future, name, params, seed).
Use select in tune.py for validation-only experiments. Once a test comparison
has been inspected, reserve another period or dataset for new hypotheses.
