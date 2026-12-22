"""Markdown, HTML, and JSON report writers."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from local_ai_bench.prompts import CATEGORY_LABELS


def _fmt(value: Any, digits: int = 2, suffix: str = "") -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}{suffix}"
    return f"{value}{suffix}"


def _hardware_lines(hardware: dict[str, Any]) -> list[str]:
    gpu = hardware.get("gpu_name") or "No NVIDIA GPU detected"
    vram = hardware.get("gpu_vram_gb")
    gpu_text = f"{gpu} ({vram} GB VRAM)" if vram else gpu
    ram = hardware.get("ram_detail") or (
        f"{hardware.get('ram_gb')} GB" if hardware.get("ram_gb") is not None else "unknown"
    )
    lines = [
        f"- **CPU:** {hardware.get('cpu') or 'unknown'}",
        f"- **RAM:** {ram}",
        f"- **GPU:** {gpu_text}",
        f"- **OS:** {hardware.get('os_release') or hardware.get('os') or 'unknown'}",
        f"- **Python:** {hardware.get('python') or 'unknown'}",
        f"- **Hardware source:** {hardware.get('hardware_source') or 'unknown'}",
    ]
    if hardware.get("gpu_driver") and hardware.get("gpu_source") == "nvidia-smi":
        lines.append(f"- **GPU driver:** {hardware['gpu_driver']}")
    return lines


def render_markdown(result: dict[str, Any]) -> str:
    demo = bool(result.get("demo"))
    lines: list[str] = [
        "# Local AI Speed & Accuracy Benchmark",
        "",
        f"Generated: `{result.get('generated_at')}`  ",
        f"Tool: `local-ai-bench {result.get('version')}`  ",
        f"Provider: `{((result.get('provider') or {}).get('name'))}`",
        "",
    ]
    if demo:
        lines.extend(
            [
                "> **Demo run.** Model replies and timings in this file are simulated so the",
                "> report pipeline can be checked without a local GPU. Re-run on the target PC",
                "> for live Ollama or LM Studio numbers.",
                "",
            ]
        )

    lines.extend(["## Hardware", ""])
    lines.extend(_hardware_lines(result.get("hardware") or {}))
    lines.append("")

    winner = (result.get("winners") or {}).get("overall") or {}
    if winner:
        lines.extend(
            [
                "## Overall winner",
                "",
                f"**{winner.get('model')}** — accuracy {winner.get('accuracy_pct')}%, "
                f"{winner.get('avg_tokens_per_second')} tok/s.",
                "",
            ]
        )

    lines.extend(
        [
            "## Leaderboard",
            "",
            "| Model | Accuracy % | Pass rate % | Avg tok/s | Avg TTFT (s) | Avg latency (s) | p95 latency (s) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    summaries = result.get("summaries") or {}
    ranked = sorted(
        summaries.items(),
        key=lambda item: (
            item[1]["overall"]["accuracy_pct"],
            item[1]["overall"]["avg_tokens_per_second"],
        ),
        reverse=True,
    )
    for model, summary in ranked:
        overall = summary["overall"]
        lines.append(
            "| {model} | {acc} | {pr} | {tps} | {ttft} | {lat} | {p95} |".format(
                model=model,
                acc=_fmt(overall["accuracy_pct"]),
                pr=_fmt(overall["pass_rate_pct"]),
                tps=_fmt(overall["avg_tokens_per_second"]),
                ttft=_fmt(overall["avg_ttft_s"], 3),
                lat=_fmt(overall["avg_latency_s"], 3),
                p95=_fmt(overall["p95_latency_s"], 3),
            )
        )
    lines.append("")

    lines.extend(["## Category winners", ""])
    lines.extend(
        [
            "| Category | Winner | Accuracy % | Avg tok/s |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for category, info in ((result.get("winners") or {}).get("by_category") or {}).items():
        label = CATEGORY_LABELS.get(category, category)
        lines.append(
            f"| {label} | {info['model']} | {_fmt(info['accuracy_pct'])} | {_fmt(info['avg_tokens_per_second'])} |"
        )
    lines.append("")

    lines.extend(["## Accuracy by category", ""])
    category_ids = list(CATEGORY_LABELS)
    header = "| Model | " + " | ".join(CATEGORY_LABELS[cid] for cid in category_ids) + " |"
    sep = "| --- | " + " | ".join("---:" for _ in category_ids) + " |"
    lines.extend([header, sep])
    for model, summary in ranked:
        cells = []
        for cid in category_ids:
            cat = summary.get("by_category", {}).get(cid)
            cells.append(_fmt(cat["accuracy_pct"]) if cat else "—")
        lines.append(f"| {model} | " + " | ".join(cells) + " |")
    lines.append("")

    lines.extend(["## Per-prompt results", ""])
    lines.extend(
        [
            "| Model | Prompt | Category | Result | Score | tok/s | TTFT (s) | Latency (s) |",
            "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in result.get("results") or []:
        lines.append(
            "| {model} | `{pid}` {title} | {cat} | {res} | {score} | {tps} | {ttft} | {lat} |".format(
                model=row["model"],
                pid=row["prompt_id"],
                title=row["title"].replace("|", "/"),
                cat=row["category_label"],
                res="PASS" if row["passed"] else "FAIL",
                score=_fmt(row["score"], 2),
                tps=_fmt(row["tokens_per_second"]),
                ttft=_fmt(row["ttft_s"], 3),
                lat=_fmt(row["total_latency_s"], 3),
            )
        )
    lines.extend(
        [
            "",
            "## Methodology",
            "",
            "- Each prompt is sent at temperature 0 to a local OpenAI-compatible `/v1/chat/completions` endpoint.",
            "- Time-to-first-token (TTFT) is measured from request start to the first streamed content token.",
            "- Tokens/sec uses completion tokens divided by generation time after TTFT.",
            "- Token counts come from API `usage` when present; otherwise a deterministic estimator is used.",
            "- Accuracy is the mean grader score. A prompt passes when the objective checks succeed.",
            "- Graders use keyword groups, regular expressions, JSON schema + field checks, Python unit tests, or exact final answers.",
            "- Category and overall winners rank by accuracy, then by tokens/sec.",
            "",
            "Raw JSON for this run is stored under `results/`.",
            "",
        ]
    )
    return "\n".join(lines)


CHART_COLORS = ["#5eead4", "#38bdf8", "#fbbf24", "#f472b6", "#a78bfa", "#fb7185"]

SHORT_CATEGORY_LABELS = {
    "it_troubleshooting": ("IT", "Troubleshooting"),
    "coding": ("Python /", "Bash coding"),
    "json_extraction": ("JSON", "extraction"),
    "logic_reasoning": ("Logic /", "reasoning"),
}


def _svg_scatter(result: dict[str, Any]) -> str:
    summaries = result.get("summaries") or {}
    points = []
    for model, summary in summaries.items():
        overall = summary["overall"]
        points.append(
            (
                model,
                float(overall["avg_tokens_per_second"]),
                float(overall["accuracy_pct"]),
            )
        )
    width, height = 640, 380
    pad_l, pad_r, pad_t, pad_b = 64, 28, 28, 56
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    max_x = max((p[1] for p in points), default=1.0) * 1.12 or 1.0
    min_y, max_y = 0.0, 100.0

    def x_pos(value: float) -> float:
        return pad_l + (value / max_x) * plot_w

    def y_pos(value: float) -> float:
        return pad_t + (1.0 - ((value - min_y) / (max_y - min_y))) * plot_h

    parts = [
        f'<svg class="chart-svg" viewBox="0 0 {width} {height}" role="img" aria-label="Tokens per second versus accuracy">',
        f'<rect class="chart-bg" x="0" y="0" width="{width}" height="{height}"/>',
        f'<line class="chart-axis" x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{height - pad_b}" stroke-width="1.5"/>',
        f'<line class="chart-axis" x1="{pad_l}" y1="{height - pad_b}" x2="{width - pad_r}" y2="{height - pad_b}" stroke-width="1.5"/>',
        f'<text class="chart-label" x="{width / 2}" y="{height - 14}" text-anchor="middle" font-size="15">Average tokens / sec</text>',
        f'<text class="chart-label" x="18" y="{height / 2}" text-anchor="middle" font-size="15" transform="rotate(-90 18 {height / 2})">Accuracy %</text>',
    ]
    for tick in (0, 25, 50, 75, 100):
        y = y_pos(tick)
        parts.append(f'<line class="chart-grid" x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}"/>')
        parts.append(
            f'<text class="chart-label" x="{pad_l - 10}" y="{y + 5:.1f}" text-anchor="end" font-size="14">{tick}</text>'
        )
    for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
        value = max_x * fraction
        x = x_pos(value)
        parts.append(
            f'<text class="chart-label" x="{x:.1f}" y="{height - pad_b + 22}" text-anchor="middle" font-size="14">{value:.0f}</text>'
        )
    for index, (model, speed, acc) in enumerate(points):
        cx, cy = x_pos(speed), y_pos(acc)
        parts.append(
            f'<circle class="series-{index % len(CHART_COLORS)}" cx="{cx:.1f}" cy="{cy:.1f}" r="9" stroke-width="2">'
            f"<title>{html.escape(model)}: {acc:.1f}% at {speed:.1f} tok/s</title></circle>"
        )
    parts.append("</svg>")
    return "".join(parts)


def _svg_bars(result: dict[str, Any]) -> str:
    summaries = result.get("summaries") or {}
    models = list(summaries)
    categories = list(CATEGORY_LABELS)
    width, height = 760, 400
    pad_l, pad_b, pad_t = 56, 78, 24
    plot_w = width - pad_l - 20
    plot_h = height - pad_t - pad_b
    group_w = plot_w / max(len(categories), 1)
    bar_w = group_w / (max(len(models), 1) + 1)
    parts = [
        f'<svg class="chart-svg" viewBox="0 0 {width} {height}" role="img" aria-label="Accuracy by category">',
        f'<rect class="chart-bg" x="0" y="0" width="{width}" height="{height}"/>',
        f'<line class="chart-axis" x1="{pad_l}" y1="{height - pad_b}" x2="{width - 16}" y2="{height - pad_b}" stroke-width="1.5"/>',
    ]
    for tick in (0, 25, 50, 75, 100):
        y = pad_t + (1 - tick / 100) * plot_h
        parts.append(
            f'<text class="chart-label" x="{pad_l - 10}" y="{y + 5:.1f}" text-anchor="end" font-size="14">{tick}</text>'
        )
    for c_index, category in enumerate(categories):
        gx = pad_l + c_index * group_w
        line1, line2 = SHORT_CATEGORY_LABELS.get(category, (CATEGORY_LABELS[category], ""))
        cx = gx + group_w / 2
        parts.append(
            f'<text class="chart-label" x="{cx:.1f}" y="{height - pad_b + 24}" text-anchor="middle" font-size="14">'
            f"{html.escape(line1)}</text>"
        )
        if line2:
            parts.append(
                f'<text class="chart-label" x="{cx:.1f}" y="{height - pad_b + 42}" text-anchor="middle" font-size="14">'
                f"{html.escape(line2)}</text>"
            )
        for m_index, model in enumerate(models):
            cat = summaries[model].get("by_category", {}).get(category) or {}
            acc = float(cat.get("accuracy_pct") or 0.0)
            bh = (acc / 100.0) * plot_h
            x = gx + 8 + m_index * bar_w
            y = pad_t + plot_h - bh
            parts.append(
                f'<rect class="series-{m_index % len(CHART_COLORS)}" x="{x:.1f}" y="{y:.1f}" width="{max(bar_w - 6, 6):.1f}" height="{bh:.1f}" rx="2">'
                f"<title>{html.escape(model)}: {acc:.1f}%</title></rect>"
            )
    parts.append("</svg>")
    return "".join(parts)


def render_html(result: dict[str, Any]) -> str:
    hardware = result.get("hardware") or {}
    summaries = result.get("summaries") or {}
    winner = (result.get("winners") or {}).get("overall") or {}
    demo_banner = ""
    if result.get("demo"):
        demo_banner = (
            '<div class="banner">Demo run: replies and timings are simulated. '
            "Re-run on the RTX 5080 PC for live numbers.</div>"
        )

    cards = []
    for model, summary in summaries.items():
        overall = summary["overall"]
        cards.append(
            "<article class='card'>"
            f"<h3>{html.escape(model)}</h3>"
            f"<p class='metric'>{overall['accuracy_pct']:.1f}% <span>accuracy</span></p>"
            f"<p>{overall['avg_tokens_per_second']:.1f} tok/s · TTFT {overall['avg_ttft_s']:.3f}s · "
            f"latency {overall['avg_latency_s']:.3f}s</p>"
            "</article>"
        )

    leaderboard_rows = []
    ranked = sorted(
        summaries.items(),
        key=lambda item: (
            item[1]["overall"]["accuracy_pct"],
            item[1]["overall"]["avg_tokens_per_second"],
        ),
        reverse=True,
    )
    for model, summary in ranked:
        overall = summary["overall"]
        leaderboard_rows.append(
            "<tr>"
            f"<td>{html.escape(model)}</td>"
            f"<td>{overall['accuracy_pct']:.2f}</td>"
            f"<td>{overall['avg_tokens_per_second']:.2f}</td>"
            f"<td>{overall['avg_ttft_s']:.3f}</td>"
            f"<td>{overall['avg_latency_s']:.3f}</td>"
            f"<td>{overall['p95_latency_s']:.3f}</td>"
            "</tr>"
        )

    winner_rows = []
    for category, info in ((result.get("winners") or {}).get("by_category") or {}).items():
        winner_rows.append(
            "<tr>"
            f"<td>{html.escape(CATEGORY_LABELS.get(category, category))}</td>"
            f"<td>{html.escape(info['model'])}</td>"
            f"<td>{info['accuracy_pct']:.2f}</td>"
            f"<td>{info['avg_tokens_per_second']:.2f}</td>"
            "</tr>"
        )

    prompt_rows = []
    for row in result.get("results") or []:
        status = "pass" if row["passed"] else "fail"
        prompt_rows.append(
            "<tr>"
            f"<td>{html.escape(row['model'])}</td>"
            f"<td><code>{html.escape(row['prompt_id'])}</code> {html.escape(row['title'])}</td>"
            f"<td>{html.escape(row['category_label'])}</td>"
            f"<td class='{status}'>{'PASS' if row['passed'] else 'FAIL'}</td>"
            f"<td>{row['score']:.2f}</td>"
            f"<td>{_fmt(row['tokens_per_second'])}</td>"
            f"<td>{_fmt(row['ttft_s'], 3)}</td>"
            f"<td>{_fmt(row['total_latency_s'], 3)}</td>"
            "</tr>"
        )

    legend = "".join(
        f"<span><i class='series-{index % len(CHART_COLORS)}'></i>{html.escape(model)}</span>"
        for index, model in enumerate(summaries)
    )

    gpu = hardware.get("gpu_name") or "No NVIDIA GPU detected"
    vram = hardware.get("gpu_vram_gb")
    gpu_text = f"{gpu} ({vram} GB)" if vram else gpu

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <meta name="color-scheme" content="dark light"/>
  <title>Local AI Speed &amp; Accuracy Report</title>
  <script>
    (function () {{
      var stored = null;
      try {{ stored = localStorage.getItem("local-ai-bench-theme"); }} catch (err) {{}}
      var theme = (stored === "light" || stored === "dark")
        ? stored
        : (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
      document.documentElement.setAttribute("data-theme", theme);
    }})();
  </script>
  <style>
    :root, html[data-theme="dark"] {{
      color-scheme: dark;
      --bg: #070b14;
      --bg-glow: #12203a;
      --panel: #10182a;
      --card: #0c1424;
      --line: #223049;
      --text: #e5eefc;
      --muted: #93a4c3;
      --accent: #5eead4;
      --fail: #fb7185;
      --pass: #34d399;
      --banner-bg: #3f2a12;
      --banner-text: #fde68a;
      --banner-line: #b45309;
      --chart-bg: #0b1220;
      --chart-axis: #64748b;
      --chart-grid: #1e293b;
      --chart-label: #dbe7f5;
      --toggle-bg: #0c1424;
      --toggle-line: #334155;
      --series-0: #5eead4;
      --series-1: #38bdf8;
      --series-2: #fbbf24;
      --series-3: #f472b6;
      --series-4: #a78bfa;
      --series-5: #fb7185;
    }}
    html[data-theme="light"] {{
      color-scheme: light;
      --bg: #f4f7fb;
      --bg-glow: #e8eef8;
      --panel: #ffffff;
      --card: #f8fafc;
      --line: #d5deea;
      --text: #0f172a;
      --muted: #475569;
      --accent: #0f766e;
      --fail: #be123c;
      --pass: #047857;
      --banner-bg: #fff7ed;
      --banner-text: #9a3412;
      --banner-line: #fdba74;
      --chart-bg: #f8fafc;
      --chart-axis: #64748b;
      --chart-grid: #e2e8f0;
      --chart-label: #1e293b;
      --toggle-bg: #ffffff;
      --toggle-line: #cbd5e1;
      --series-0: #0f766e;
      --series-1: #0369a1;
      --series-2: #b45309;
      --series-3: #be185d;
      --series-4: #6d28d9;
      --series-5: #be123c;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      background: radial-gradient(circle at top, var(--bg-glow), var(--bg) 42%);
      color: var(--text);
    }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 20;
      padding: 12px 20px;
      background: color-mix(in srgb, var(--panel) 88%, transparent);
      border-bottom: 1px solid var(--line);
      backdrop-filter: blur(10px);
    }}
    .topbar-inner {{
      max-width: 1100px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}
    .topbar-title {{
      margin: 0;
      font-size: 14px;
      font-weight: 650;
      letter-spacing: 0.01em;
      color: var(--text);
    }}
    .theme-toggle {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 42px;
      height: 42px;
      border-radius: 999px;
      border: 1px solid var(--toggle-line);
      background: var(--toggle-bg);
      color: var(--text);
      cursor: pointer;
    }}
    .theme-toggle:hover {{ border-color: var(--accent); }}
    .theme-toggle:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}
    .theme-toggle svg {{ width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }}
    html[data-theme="dark"] .icon-moon,
    html[data-theme="light"] .icon-sun {{ display: none; }}
    main {{ max-width: 1100px; margin: 0 auto; padding: 24px 20px 64px; }}
    h1, h2, h3 {{ margin: 0 0 12px; color: var(--text); }}
    p, li {{ color: var(--muted); line-height: 1.5; }}
    .banner {{
      background: var(--banner-bg);
      color: var(--banner-text);
      border: 1px solid var(--banner-line);
      padding: 12px 14px;
      border-radius: 10px;
      margin-bottom: 18px;
    }}
    .hero, .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 20px;
      margin-bottom: 18px;
    }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }}
    .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px; }}
    .card p {{ color: var(--muted); }}
    .metric {{ color: var(--text); font-size: 28px; margin: 0 0 6px; }}
    .metric span {{ font-size: 13px; color: var(--muted); }}
    .table-wrap {{ overflow-x: auto; -webkit-overflow-scrolling: touch; }}
    table {{ width: 100%; min-width: 680px; border-collapse: collapse; font-size: 14px; color: var(--text); }}
    th, td {{ border-bottom: 1px solid var(--line); padding: 8px 6px; text-align: left; vertical-align: top; }}
    th {{ color: var(--muted); font-weight: 600; }}
    td {{ color: var(--text); }}
    .pass {{ color: var(--pass); font-weight: 700; }}
    .fail {{ color: var(--fail); font-weight: 700; }}
    .charts {{ display: grid; grid-template-columns: 1fr; gap: 16px; }}
    .chart {{ min-width: 0; }}
    svg.chart-svg {{ width: 100%; height: auto; border-radius: 12px; display: block; }}
    .chart-bg {{ fill: var(--chart-bg); }}
    .chart-axis {{ stroke: var(--chart-axis); }}
    .chart-grid {{ stroke: var(--chart-grid); }}
    .chart-label {{ fill: var(--chart-label); }}
    .chart-svg circle {{ stroke: var(--chart-bg); }}
    .series-0 {{ fill: var(--series-0); background: var(--series-0); }}
    .series-1 {{ fill: var(--series-1); background: var(--series-1); }}
    .series-2 {{ fill: var(--series-2); background: var(--series-2); }}
    .series-3 {{ fill: var(--series-3); background: var(--series-3); }}
    .series-4 {{ fill: var(--series-4); background: var(--series-4); }}
    .series-5 {{ fill: var(--series-5); background: var(--series-5); }}
    .legend {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; color: var(--muted); font-size: 14px; }}
    .legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 99px; margin-right: 6px; }}
    code {{
      color: var(--accent);
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 1px 5px;
      font-size: 0.92em;
    }}
    .phone-hint {{ display: none; }}
    @media (min-width: 900px) {{
      .charts {{ grid-template-columns: 1fr 1fr; }}
    }}
    @media (max-width: 899px) {{
      .phone-hint {{ display: block; }}
      .chart {{ overflow-x: auto; -webkit-overflow-scrolling: touch; }}
      svg.chart-svg {{ min-width: 640px; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <p class="topbar-title">Local AI Speed &amp; Accuracy Report</p>
      <button type="button" class="theme-toggle" id="theme-toggle" aria-label="Switch to light mode" title="Toggle dark / light mode">
        <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="4"></circle>
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"></path>
        </svg>
        <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M21 14.3A8.5 8.5 0 1 1 9.7 3a7 7 0 0 0 11.3 11.3z"></path>
        </svg>
      </button>
    </div>
  </header>
  <main>
    {demo_banner}
    <section class="hero">
      <h1>Local AI Speed &amp; Accuracy Report</h1>
      <p>Generated {html.escape(str(result.get("generated_at")))} · local-ai-bench {html.escape(str(result.get("version")))}</p>
      <p>Overall winner: <strong style="color:var(--text)">{html.escape(str(winner.get("model") or "n/a"))}</strong>
         · {html.escape(str(winner.get("accuracy_pct") or "—"))}% accuracy</p>
      <div class="grid">
        <div class="card"><h3>CPU</h3><p>{html.escape(str(hardware.get("cpu") or "unknown"))}</p></div>
        <div class="card"><h3>GPU</h3><p>{html.escape(str(gpu_text))}</p></div>
        <div class="card"><h3>RAM</h3><p>{html.escape(str(hardware.get("ram_detail") or hardware.get("ram_gb") or "unknown"))}</p></div>
        <div class="card"><h3>OS</h3><p>{html.escape(str(hardware.get("os_release") or hardware.get("os") or "unknown"))}</p></div>
      </div>
    </section>

    <section class="panel">
      <h2>Model cards</h2>
      <div class="grid">{''.join(cards)}</div>
    </section>

    <section class="panel">
      <h2>Speed vs accuracy</h2>
      <p class="phone-hint">On a phone, swipe each chart sideways to read the axis labels.</p>
      <div class="legend">{legend}</div>
      <div class="charts">
        <div class="chart">{_svg_scatter(result)}</div>
        <div class="chart">{_svg_bars(result)}</div>
      </div>
    </section>

    <section class="panel">
      <h2>Leaderboard</h2>
      <p class="phone-hint">On a phone, swipe each table sideways to see every column.</p>
      <div class="table-wrap">
      <table>
        <thead><tr><th>Model</th><th>Accuracy %</th><th>tok/s</th><th>TTFT s</th><th>Latency s</th><th>p95 s</th></tr></thead>
        <tbody>{''.join(leaderboard_rows)}</tbody>
      </table>
      </div>
    </section>

    <section class="panel">
      <h2>Category winners</h2>
      <div class="table-wrap">
      <table>
        <thead><tr><th>Category</th><th>Winner</th><th>Accuracy %</th><th>tok/s</th></tr></thead>
        <tbody>{''.join(winner_rows)}</tbody>
      </table>
      </div>
    </section>

    <section class="panel">
      <h2>Per-prompt results</h2>
      <div class="table-wrap">
      <table>
        <thead><tr><th>Model</th><th>Prompt</th><th>Category</th><th>Result</th><th>Score</th><th>tok/s</th><th>TTFT</th><th>Latency</th></tr></thead>
        <tbody>{''.join(prompt_rows)}</tbody>
      </table>
      </div>
    </section>
  </main>
  <script>
    (function () {{
      var root = document.documentElement;
      var button = document.getElementById("theme-toggle");
      var storageKey = "local-ai-bench-theme";

      function currentTheme() {{
        return root.getAttribute("data-theme") === "light" ? "light" : "dark";
      }}

      function applyTheme(theme, persist) {{
        root.setAttribute("data-theme", theme);
        if (persist) {{
          try {{ localStorage.setItem(storageKey, theme); }} catch (err) {{}}
        }}
        var next = theme === "dark" ? "light" : "dark";
        button.setAttribute("aria-label", "Switch to " + next + " mode");
        button.setAttribute("title", "Switch to " + next + " mode");
      }}

      applyTheme(currentTheme(), false);

      button.addEventListener("click", function () {{
        applyTheme(currentTheme() === "dark" ? "light" : "dark", true);
      }});

      window.matchMedia("(prefers-color-scheme: light)").addEventListener("change", function (event) {{
        var stored = null;
        try {{ stored = localStorage.getItem(storageKey); }} catch (err) {{}}
        if (stored === "light" || stored === "dark") return;
        applyTheme(event.matches ? "light" : "dark", false);
      }});
    }})();
  </script>
</body>
</html>
"""


def write_json(result: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_reports(
    result: dict[str, Any],
    *,
    output_dir: Path,
    results_dir: Path,
    markdown_name: str = "BENCHMARK_RESULTS.md",
    html_name: str = "report.html",
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)
    stamp = (
        str(result.get("generated_at") or "run")
        .replace(":", "")
        .replace("-", "")
        .replace("+", "")
    )
    json_path = results_dir / f"benchmark_{stamp}.json"
    latest_path = results_dir / "latest.json"
    markdown_path = output_dir / markdown_name
    html_path = output_dir / html_name

    write_json(result, json_path)
    write_json(result, latest_path)
    markdown_path.write_text(render_markdown(result), encoding="utf-8")
    html_path.write_text(render_html(result), encoding="utf-8")
    return {
        "json": json_path,
        "latest_json": latest_path,
        "markdown": markdown_path,
        "html": html_path,
    }
