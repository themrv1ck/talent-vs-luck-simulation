from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import ticker
from PIL import Image, ImageDraw


PAPER_FIG10 = {
    "ALL EQUAL 1u": {"E_norm": 1.00, "P_T": 69.48, "P_star": 37.43, "F_T": 8000},
    "10% RANDOM 5u": {"E_norm": 0.85, "P_T": 49.83, "P_star": 17.78, "F_T": 4000},
    "25% RANDOM 5u": {"E_norm": 0.79, "P_T": 68.00, "P_star": 35.95, "F_T": 10000},
    "ALL EQUAL 2u": {"E_norm": 0.74, "P_T": 84.02, "P_star": 51.97, "F_T": 16000},
    "50% RANDOM 5u": {"E_norm": 0.58, "P_T": 82.91, "P_star": 50.86, "F_T": 20000},
    "25% BEST 5u, OTHERS 1u": {"E_norm": 0.55, "P_T": 70.83, "P_star": 38.78, "F_T": 16000},
    "25% BEST 10u, OTHERS 1u": {"E_norm": 0.37, "P_T": 73.44, "P_star": 41.39, "F_T": 26000},
    "ALL EQUAL 5u": {"E_norm": 0.37, "P_T": 94.40, "P_star": 62.35, "F_T": 40000},
    "25% RANDOM 20u": {"E_norm": 0.31, "P_T": 84.74, "P_star": 52.69, "F_T": 40000},
    "50% BEST 5u": {"E_norm": 0.25, "P_T": 54.26, "P_star": 22.21, "F_T": 20000},
    "25% BEST 10u, OTHERS 5u": {"E_norm": 0.21, "P_T": 94.82, "P_star": 62.77, "F_T": 70000},
    "25% BEST 5u": {"E_norm": 0.20, "P_T": 41.08, "P_star": 9.03, "F_T": 10000},
    "25% BEST 10u": {"E_norm": 0.12, "P_T": 42.33, "P_star": 10.28, "F_T": 20000},
    "10% BEST 5u": {"E_norm": 0.10, "P_T": 34.14, "P_star": 2.09, "F_T": 4000},
    "25% BEST 15u": {"E_norm": 0.09, "P_T": 43.51, "P_star": 11.46, "F_T": 30000},
    "25% BEST 20u": {"E_norm": 0.07, "P_T": 44.26, "P_star": 12.21, "F_T": 40000},
    "10% BEST 10u": {"E_norm": 0.06, "P_T": 34.41, "P_star": 2.36, "F_T": 8000},
    "10% BEST 20u": {"E_norm": 0.04, "P_T": 34.98, "P_star": 2.93, "F_T": 16000},
    "NO FUNDING": {"E_norm": 0.00, "P_T": 32.05, "P_star": 0.00, "F_T": 0},
}


PAPER_FIG12 = {
    "ALL EQUAL": {"E_norm": 1.00, "P_T": 98.14, "P_star": 67.68, "F_T": 80000},
    "50% RANDOM": {"E_norm": 0.98, "P_T": 97.12, "P_star": 66.66, "F_T": 80000},
    "HALF 25% BEST, HALF TO OTHERS": {"E_norm": 0.97, "P_T": 96.13, "P_star": 65.67, "F_T": 80000},
    "25% RANDOM": {"E_norm": 0.85, "P_T": 87.67, "P_star": 57.21, "F_T": 80000},
    "10% RANDOM": {"E_norm": 0.54, "P_T": 66.73, "P_star": 36.27, "F_T": 80000},
    "50% BEST": {"E_norm": 0.45, "P_T": 61.19, "P_star": 30.73, "F_T": 80000},
    "25% BEST": {"E_norm": 0.22, "P_T": 45.31, "P_star": 14.85, "F_T": 80000},
    "10% BEST": {"E_norm": 0.06, "P_T": 34.83, "P_star": 4.37, "F_T": 80000},
    "NO FUNDING": {"E_norm": 0.00, "P_T": 30.46, "P_star": 0.00, "F_T": 0},
}


plt.style.use("seaborn-v0_8-whitegrid")


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_initial_world_snapshot(run: Dict[str, object], path: Path, world_size: int) -> None:
    fig, ax = plt.subplots(figsize=(7, 7))
    world_frames = run.get("world_frames")
    if world_frames:
        initial_frame = world_frames[0]
        individuals = np.asarray(initial_frame["individuals"], dtype=float)
        events = np.asarray(initial_frame["events"], dtype=float)
        lucky = np.asarray(initial_frame["event_is_lucky"], dtype=bool)
    else:
        individuals = np.asarray(run["individual_positions"], dtype=float)
        events = np.asarray(run["event_positions"], dtype=float)
        lucky = np.asarray(run["event_is_lucky"], dtype=bool)
    ax.scatter(events[~lucky, 0], events[~lucky, 1], s=18, c="#d94a3a", label="Unlucky event", alpha=0.85)
    ax.scatter(events[lucky, 0], events[lucky, 1], s=18, c="#3fa34d", label="Lucky event", alpha=0.85)
    ax.scatter(individuals[:, 0], individuals[:, 1], s=6, c="#111111", label="Individual", alpha=0.9)
    ax.set_xlim(0, world_size)
    ax.set_ylim(0, world_size)
    ax.set_title("Initial world snapshot")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.legend(loc="upper right")
    _save(fig, path)


def save_talent_histogram(talents: np.ndarray, mean_talent: float, stdev_talent: float, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(talents, bins=28, color="#4477aa", edgecolor="white")
    ax.axvline(mean_talent, color="black", linestyle="--", linewidth=1.2, label="Mean talent")
    ax.axvline(mean_talent - stdev_talent, color="#666666", linestyle=":", linewidth=1.0)
    ax.axvline(mean_talent + stdev_talent, color="#666666", linestyle=":", linewidth=1.0)
    ax.set_title("Talent distribution")
    ax.set_xlabel("Talent")
    ax.set_ylabel("Count")
    ax.legend()
    _save(fig, path)


def save_success_distribution(successes: np.ndarray, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].hist(successes, bins=40, color="#ee7733", edgecolor="white")
    axes[0].set_title("Final success distribution")
    axes[0].set_xlabel("Success")
    axes[0].set_ylabel("Count")

    positive = successes[successes > 0]
    bins = np.logspace(np.log10(positive.min()), np.log10(positive.max()), 35)
    hist, edges = np.histogram(positive, bins=bins, density=True)
    centers = np.sqrt(edges[:-1] * edges[1:])
    mask = hist > 0
    axes[1].plot(np.log10(centers[mask]), np.log10(hist[mask]), "o", color="#aa3377", markersize=4)
    axes[1].set_title("Success PDF in log-log scale")
    axes[1].set_xlabel("log10(success)")
    axes[1].set_ylabel("log10(pdf)")
    _save(fig, path)


def save_talent_success_scatter(talents: np.ndarray, successes: np.ndarray, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].scatter(successes, talents, s=9, color="#1f2933", alpha=0.7)
    axes[0].set_xscale("log")
    axes[0].set_title("Talent as a function of success")
    axes[0].set_xlabel("Success")
    axes[0].set_ylabel("Talent")

    axes[1].scatter(talents, successes, s=9, color="#127475", alpha=0.7)
    axes[1].set_yscale("log")
    axes[1].set_title("Success as a function of talent")
    axes[1].set_xlabel("Talent")
    axes[1].set_ylabel("Success")
    _save(fig, path)


def save_luck_relationship(
    successes: np.ndarray,
    lucky_counts: np.ndarray,
    unlucky_counts: np.ndarray,
    path: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes[0, 0].scatter(successes, lucky_counts, s=9, color="#2f855a", alpha=0.7)
    axes[0, 0].set_xscale("log")
    axes[0, 0].set_title("Lucky events vs success")
    axes[0, 0].set_xlabel("Success")
    axes[0, 0].set_ylabel("Lucky events")

    axes[0, 1].scatter(successes, unlucky_counts, s=9, color="#c05621", alpha=0.7)
    axes[0, 1].set_xscale("log")
    axes[0, 1].set_title("Unlucky events vs success")
    axes[0, 1].set_xlabel("Success")
    axes[0, 1].set_ylabel("Unlucky events")

    axes[1, 0].hist(lucky_counts, bins=np.arange(lucky_counts.max() + 2) - 0.5, color="#48bb78", edgecolor="white")
    axes[1, 0].set_title("Lucky event count distribution")
    axes[1, 0].set_xlabel("Lucky events")
    axes[1, 0].set_ylabel("Count")

    axes[1, 1].hist(unlucky_counts, bins=np.arange(unlucky_counts.max() + 2) - 0.5, color="#ed8936", edgecolor="white")
    axes[1, 1].set_title("Unlucky event count distribution")
    axes[1, 1].set_xlabel("Unlucky events")
    axes[1, 1].set_ylabel("Count")
    _save(fig, path)


def save_extreme_histories(
    success_history: np.ndarray,
    event_log: np.ndarray,
    best_index: int,
    worst_index: int,
    path: Path,
) -> None:
    steps = np.arange(success_history.shape[0])
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    for ax, idx, title in [
        (axes[0], best_index, "Most successful individual"),
        (axes[1], worst_index, "Least successful individual"),
    ]:
        ax.plot(steps, success_history[:, idx], color="#1f2933", linewidth=1.8)
        lucky_steps = np.where(event_log[:, idx] == 1)[0] + 1
        unlucky_steps = np.where(event_log[:, idx] == -1)[0] + 1
        ax.vlines(lucky_steps, ymin=0, ymax=success_history[:, idx].max(), color="#48bb78", alpha=0.22, linewidth=1)
        ax.vlines(unlucky_steps, ymin=0, ymax=success_history[:, idx].max(), color="#ed8936", alpha=0.22, linewidth=1)
        ax.set_yscale("log")
        ax.set_ylabel("Success")
        ax.set_title(title)
    axes[1].set_xlabel("Semester step")
    _save(fig, path)


def save_multiple_runs_distribution(all_successes: np.ndarray, best_records: Sequence[Dict[str, float]], path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    positive = all_successes[all_successes > 0]
    bins = np.logspace(np.log10(positive.min()), np.log10(positive.max()), 45)
    hist, edges = np.histogram(positive, bins=bins, density=True)
    centers = np.sqrt(edges[:-1] * edges[1:])
    mask = hist > 0
    axes[0].plot(np.log10(centers[mask]), np.log10(hist[mask]), "o", color="#805ad5", markersize=4)
    axes[0].set_title("100-run success distribution")
    axes[0].set_xlabel("log10(success)")
    axes[0].set_ylabel("log10(pdf)")

    talents = np.array([record["talent"] for record in best_records])
    successes = np.array([record["success"] for record in best_records])
    axes[1].scatter(talents, successes, color="#d53f8c", s=18, alpha=0.8)
    axes[1].set_yscale("log")
    axes[1].set_title("Best performer in each run")
    axes[1].set_xlabel("Talent")
    axes[1].set_ylabel("Final success")
    _save(fig, path)


def save_best_talent_distribution(best_talents_100: np.ndarray, best_talents_10000: np.ndarray, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].hist(best_talents_100, bins=20, color="#3182ce", edgecolor="white")
    axes[0].set_title("Best performer talent over 100 runs")
    axes[0].set_xlabel("Talent")
    axes[0].set_ylabel("Count")

    axes[1].hist(best_talents_10000, bins=40, density=True, color="#63b3ed", edgecolor="white")
    mean = float(best_talents_10000.mean())
    std = float(best_talents_10000.std(ddof=0))
    x = np.linspace(best_talents_10000.min(), best_talents_10000.max(), 300)
    pdf = np.exp(-0.5 * ((x - mean) / std) ** 2) / (std * np.sqrt(2.0 * np.pi))
    axes[1].plot(x, pdf, color="black", linewidth=1.5)
    axes[1].axvline(0.6, color="#666666", linestyle="--", linewidth=1)
    axes[1].set_title("Best performer talent over 10000 runs")
    axes[1].set_xlabel("Talent")
    axes[1].set_ylabel("Density")
    _save(fig, path)


def save_global_best_history(success_history: np.ndarray, event_log: np.ndarray, best_index: int, path: Path) -> None:
    steps = np.arange(success_history.shape[0])
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    ax.plot(steps, success_history[:, best_index], color="#111827", linewidth=1.8)
    lucky_steps = np.where(event_log[:, best_index] == 1)[0] + 1
    unlucky_steps = np.where(event_log[:, best_index] == -1)[0] + 1
    ax.scatter(lucky_steps, success_history[lucky_steps, best_index], color="#22c55e", s=18, label="Lucky")
    ax.scatter(unlucky_steps, success_history[unlucky_steps, best_index], color="#ef4444", s=18, label="Unlucky")
    ax.set_yscale("log")
    ax.set_title("Highest success trajectory among 100 runs")
    ax.set_xlabel("Semester step")
    ax.set_ylabel("Success")
    ax.legend()
    _save(fig, path)


def save_funding_bar_chart(rows: Sequence[Dict[str, float]], path: Path) -> None:
    labels = [row["name"] for row in rows]
    scores = [row["E_norm"] for row in rows]
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.barh(labels, scores, color="#2b6cb0")
    ax.invert_yaxis()
    ax.set_xlabel("Normalized efficiency")
    ax.set_title("Funding strategies ranking")
    _save(fig, path)


def save_strategy_comparison_table(
    paper_rows: Dict[str, Dict[str, float]],
    replicated_rows: Sequence[Dict[str, float]],
    path: Path,
    title: str,
) -> None:
    column_names = ["Strategy", "Paper E_norm", "Replay E_norm", "Paper P_T", "Replay P_T"]
    table_rows = []
    for row in replicated_rows:
        paper = paper_rows.get(row["name"], {"E_norm": np.nan, "P_T": np.nan})
        table_rows.append(
            [
                row["name"],
                f'{paper["E_norm"]:.2f}' if not np.isnan(paper["E_norm"]) else "-",
                f'{row["E_norm"]:.2f}',
                f'{paper["P_T"]:.2f}' if not np.isnan(paper["P_T"]) else "-",
                f'{row["P_T"]:.2f}',
            ]
        )

    fig, ax = plt.subplots(figsize=(14, max(4.5, len(table_rows) * 0.38)))
    ax.axis("off")
    ax.set_title(title, fontsize=14, pad=10)
    table = ax.table(
        cellText=table_rows,
        colLabels=column_names,
        colColours=["#dbeafe"] * len(column_names),
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.4)
    _save(fig, path)


def save_variant_scatter(
    variants: Sequence[Dict[str, object]],
    path: Path,
    title: str,
) -> None:
    fig, axes = plt.subplots(1, len(variants), figsize=(6 * len(variants), 4.5), squeeze=False)
    for ax, variant in zip(axes[0], variants):
        talents = np.asarray(variant["talents"])
        successes = np.asarray(variant["successes"])
        ax.scatter(talents, successes, s=16, color="#1d4ed8", alpha=0.75)
        ax.set_yscale("log")
        ax.set_xlabel("Talent")
        ax.set_ylabel("Best success")
        ax.set_title(variant["label"])
    fig.suptitle(title, y=1.02)
    _save(fig, path)


def save_animation_gif(animation_data: Dict[str, object], path: Path) -> None:
    frames = animation_data["frames"]
    highlighted = animation_data["highlighted"]
    world_size = int(animation_data["world_size"])
    canvas = 720
    margin = 26
    scale = (canvas - margin * 2) / world_size
    images: List[Image.Image] = []

    for frame in frames:
        image = Image.new("RGB", (canvas, canvas), "#f8fafc")
        draw = ImageDraw.Draw(image)
        draw.rectangle([margin, margin, canvas - margin, canvas - margin], outline="#0f172a", width=2)
        individuals = np.asarray(frame["individuals"])
        for x, y in individuals:
            px = margin + x * scale
            py = margin + y * scale
            draw.ellipse([px - 1.4, py - 1.4, px + 1.4, py + 1.4], fill="#111827")

        for event in frame["events"]:
            px = margin + event["x"] * scale
            py = margin + event["y"] * scale
            color = "#16a34a" if event["lucky"] else "#dc2626"
            draw.ellipse([px - 3.5, py - 3.5, px + 3.5, py + 3.5], fill=color)

        for item in highlighted:
            idx = item["index"]
            x, y = individuals[idx]
            px = margin + x * scale
            py = margin + y * scale
            color = "#f59e0b" if item["kind"] == "best" else "#3b82f6"
            draw.ellipse([px - 4.5, py - 4.5, px + 4.5, py + 4.5], outline=color, width=2)

        draw.text((margin, 6), f"Talent vs Luck | step {frame['step']:02d}/80", fill="#111827")
        images.append(image)

    path.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(path, save_all=True, append_images=images[1:], duration=180, loop=0)


def save_mobility_comparison(rows: Sequence[Dict[str, object]], path: Path) -> None:
    label_map = {
        "原版": "Original",
        "人物移动版": "Moving agents",
        "人物游走、幸运不动版": "Move + fixed luck",
        "人物游走、幸运和倒霉都不动版": "Move + all fixed",
        "人物移动+事件闪烁耗尽版": "Move + blinking events",
    }
    labels = [label_map.get(row["name"], row["name"]) for row in rows]
    metrics = [
        ("Champion mean talent", "best_talent_mean", False),
        ("Top 20% success share", "top20_share_mean", True),
        ("Talented survival rate", "qualified_rate_mean", True),
        ("Lucky exposure spread", "lucky_std_mean", False),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8))
    for ax, (title, key, is_percent) in zip(axes.flat, metrics):
        values = [row[key] * 100 if is_percent else row[key] for row in rows]
        ax.bar(
            labels,
            values,
            color=["#1d4ed8", "#d97706", "#7c3aed", "#b91c1c", "#15803d"],
        )
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=10)
        if is_percent:
            ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    _save(fig, path)
