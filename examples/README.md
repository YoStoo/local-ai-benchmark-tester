# Sample demo output

These files were generated with:

```bash
python -m local_ai_bench --demo --output-dir examples --results-dir examples
```

They show the full report pipeline: grading, speed metrics, Markdown tables, and the self-contained HTML charts.

The model replies and timings are **simulated**. The hardware block uses the target PC profile (RTX 5080 16 GB, Ryzen 7 9800X3D, 32 GB DDR5) so the sample looks like a real desktop run. Re-run without `--demo` on that PC for live Ollama or LM Studio numbers.

- `BENCHMARK_RESULTS.md` — GitHub-ready tables
- `report.html` — open in any browser; use the sun/moon button to switch Dark and Light mode
- `latest.json` — raw graded results
