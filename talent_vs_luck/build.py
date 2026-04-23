from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from .model import (
    FundingStrategy,
    ModelConfig,
    default_funding_strategies,
    fixed_total_funding_strategies,
    simulate_once,
)
from .specific_people import build_specific_people_summary


ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
GENERATED = WEB / "generated"
FIGURES = GENERATED / "figures"
DATA = GENERATED / "data"
MEDIA = GENERATED / "media"
WEB_REPORTS = WEB / "reports"
REPORT_PATH = ROOT / "REPORT.md"
GRID_BLINKING_REPORT_PATH = ROOT / "GRID_BLINKING_100_REPORT.md"


def ensure_dirs() -> None:
    for path in [FIGURES, DATA, MEDIA, WEB_REPORTS]:
        path.mkdir(parents=True, exist_ok=True)


def _chunk_slices(total: int, workers: int) -> List[Tuple[int, int]]:
    workers = max(1, min(total, workers))
    base = total // workers
    remainder = total % workers
    result = []
    start = 0
    for idx in range(workers):
        size = base + (1 if idx < remainder else 0)
        if size == 0:
            continue
        result.append((start, size))
        start += size
    return result


def _run_batch_chunk(payload: Dict[str, object]) -> Dict[str, object]:
    config = payload["config"]
    count = payload["count"]
    base_seed = payload["base_seed"]
    funding_strategy = payload["funding_strategy"]
    capture_global_best_history = payload["capture_global_best_history"]
    collect_all_successes = payload["collect_all_successes"]
    collect_best_records = payload["collect_best_records"]

    all_successes: List[np.ndarray] = []
    best_talents: List[float] = []
    best_records: List[Dict[str, float]] = []
    qualified_rates: List[float] = []
    champion_successes: List[float] = []
    top_20_shares: List[float] = []
    lucky_count_stds: List[float] = []
    unlucky_count_stds: List[float] = []
    highest_talent_successes: List[float] = []
    highest_talent_is_champion: List[float] = []
    global_best = None

    for run_idx in range(count):
        seed = base_seed + run_idx
        result = simulate_once(
            config,
            np.random.default_rng(seed),
            funding_strategy=funding_strategy,
            record_histories=capture_global_best_history,
        )
        successes = result["successes"]
        talents = result["talents"]
        lucky_counts = result["lucky_counts"]
        unlucky_counts = result["unlucky_counts"]
        if collect_all_successes:
            all_successes.append(successes.copy())
        best_index = int(np.argmax(successes))
        top_n = max(1, int(successes.shape[0] * 0.2))
        highest_talent_index = int(np.argmax(talents))
        best_talents.append(float(talents[best_index]))
        champion_successes.append(float(successes[best_index]))
        top_20_shares.append(float(np.sort(successes)[-top_n:].sum() / successes.sum()))
        lucky_count_stds.append(float(np.std(lucky_counts)))
        unlucky_count_stds.append(float(np.std(unlucky_counts)))
        highest_talent_successes.append(float(successes[highest_talent_index]))
        highest_talent_is_champion.append(float(best_index == highest_talent_index))
        if collect_best_records:
            best_records.append(
                {
                    "talent": float(talents[best_index]),
                    "success": float(successes[best_index]),
                }
            )

        talented_mask = talents > (config.mean_talent + config.stdev_talent)
        qualified = successes[talented_mask] > config.initial_success
        qualified_rates.append(float(qualified.mean() * 100.0))

        if capture_global_best_history:
            current = float(successes[best_index])
            if global_best is None or current > global_best["success"]:
                global_best = {
                    "success": current,
                    "best_index": best_index,
                    "result": result,
                }

    return {
        "all_successes": np.concatenate(all_successes) if all_successes else np.array([]),
        "best_talents": np.array(best_talents),
        "best_records": best_records,
        "qualified_rates": np.array(qualified_rates),
        "champion_successes": np.array(champion_successes),
        "top_20_shares": np.array(top_20_shares),
        "lucky_count_stds": np.array(lucky_count_stds),
        "unlucky_count_stds": np.array(unlucky_count_stds),
        "highest_talent_successes": np.array(highest_talent_successes),
        "highest_talent_is_champion": np.array(highest_talent_is_champion),
        "qualified_rate_mean": float(np.mean(qualified_rates)),
        "global_best": global_best,
    }


def run_batch(
    config: ModelConfig,
    runs: int,
    base_seed: int,
    funding_strategy: FundingStrategy | None = None,
    capture_global_best_history: bool = False,
    collect_all_successes: bool = False,
    collect_best_records: bool = True,
) -> Dict[str, object]:
    workers = min(max(1, (os.cpu_count() or 4) - 1), 8)
    use_parallel = runs >= max(400, workers * 50)
    if not use_parallel:
        return _run_batch_chunk(
            {
                "config": config,
                "count": runs,
                "base_seed": base_seed,
                "funding_strategy": funding_strategy,
                "capture_global_best_history": capture_global_best_history,
                "collect_all_successes": collect_all_successes,
                "collect_best_records": collect_best_records,
            }
        )

    payloads = []
    for start, size in _chunk_slices(runs, workers):
        payloads.append(
            {
                "config": config,
                "count": size,
                "base_seed": base_seed + start,
                "funding_strategy": funding_strategy,
                "capture_global_best_history": capture_global_best_history,
                "collect_all_successes": collect_all_successes,
                "collect_best_records": collect_best_records,
            }
        )

    parts = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for part in executor.map(_run_batch_chunk, payloads):
            parts.append(part)

    all_successes = (
        np.concatenate([part["all_successes"] for part in parts if part["all_successes"].size])
        if collect_all_successes
        else np.array([])
    )
    best_talents = np.concatenate([part["best_talents"] for part in parts])
    best_records: List[Dict[str, float]] = []
    qualified_rates = np.concatenate([part["qualified_rates"] for part in parts])
    champion_successes = np.concatenate([part["champion_successes"] for part in parts])
    top_20_shares = np.concatenate([part["top_20_shares"] for part in parts])
    lucky_count_stds = np.concatenate([part["lucky_count_stds"] for part in parts])
    unlucky_count_stds = np.concatenate([part["unlucky_count_stds"] for part in parts])
    highest_talent_successes = np.concatenate([part["highest_talent_successes"] for part in parts])
    highest_talent_is_champion = np.concatenate([part["highest_talent_is_champion"] for part in parts])
    global_best = None
    run_offset = 0

    for part in parts:
        for record in part["best_records"]:
            record["run"] = run_offset
            run_offset += 1
            best_records.append(record)
        if not part["best_records"]:
            run_offset += len(part["best_talents"])

        if capture_global_best_history and part["global_best"] is not None:
            if global_best is None or part["global_best"]["success"] > global_best["success"]:
                global_best = part["global_best"]

    return {
        "all_successes": all_successes,
        "best_talents": best_talents,
        "best_records": best_records,
        "qualified_rates": qualified_rates,
        "champion_successes": champion_successes,
        "top_20_shares": top_20_shares,
        "lucky_count_stds": lucky_count_stds,
        "unlucky_count_stds": unlucky_count_stds,
        "highest_talent_successes": highest_talent_successes,
        "highest_talent_is_champion": highest_talent_is_champion,
        "qualified_rate_mean": float(np.mean(qualified_rates)),
        "global_best": global_best,
    }


def _strategy_total_funding(config: ModelConfig, strategy: FundingStrategy) -> float:
    if strategy.kind == "none":
        return 0.0
    rounds = config.simulation_steps // config.funding_interval_steps
    population = config.number_of_individuals
    if strategy.fixed_total_per_round is not None:
        return strategy.fixed_total_per_round * rounds
    if strategy.kind == "all_equal":
        return population * strategy.amount_per_recipient * rounds
    if strategy.kind in {"random", "best"}:
        return round(population * strategy.recipient_share) * strategy.amount_per_recipient * rounds
    if strategy.kind == "mixed":
        recipients = round(population * strategy.recipient_share)
        others = population - recipients
        return (
            recipients * strategy.amount_per_recipient + others * strategy.others_amount_per_recipient
        ) * rounds
    raise ValueError(strategy.kind)


def evaluate_funding_strategies(
    config: ModelConfig,
    strategies: List[FundingStrategy],
    base_seed: int,
    runs: int = 100,
) -> List[Dict[str, float]]:
    workers = min(max(1, (os.cpu_count() or 4) - 1), min(8, len(strategies)))
    payloads = [
        {
            "config": config,
            "count": runs,
            "base_seed": base_seed + offset * 1000,
            "funding_strategy": None if strategy.kind == "none" else strategy,
            "capture_global_best_history": False,
            "collect_all_successes": False,
            "collect_best_records": False,
            "strategy_name": strategy.name,
            "strategy_total": _strategy_total_funding(config, strategy),
            "is_baseline": strategy.kind == "none",
        }
        for offset, strategy in enumerate(strategies)
    ]

    raw_rows = []
    baseline_rate = None
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for payload, batch in zip(payloads, executor.map(_run_batch_chunk, payloads)):
            p_t = batch["qualified_rate_mean"]
            if payload["is_baseline"]:
                baseline_rate = p_t
            raw_rows.append(
                {
                    "name": payload["strategy_name"],
                    "P_T": p_t,
                    "F_T": payload["strategy_total"],
                }
            )

    for row in raw_rows:
        p_star = row["P_T"] - baseline_rate
        efficiency = 0.0 if row["F_T"] == 0 else p_star / row["F_T"]
        row["P_star"] = p_star
        row["E"] = efficiency

    max_efficiency = max(row["E"] for row in raw_rows) or 1.0
    for row in raw_rows:
        row["E_norm"] = row["E"] / max_efficiency if row["F_T"] != 0 else 0.0

    rows = sorted(raw_rows, key=lambda item: item["E_norm"], reverse=True)
    return rows


def build_animation_payload(single_run: Dict[str, object], config: ModelConfig) -> Dict[str, object]:
    final_successes = np.asarray(single_run["successes"])
    final_talents = np.asarray(single_run["talents"])
    best_index = int(np.argmax(final_successes))
    highest_talent_index = int(np.argmax(final_talents))
    frames = []
    for frame in single_run["world_frames"]:
        events = np.asarray(frame["events"])
        event_types = np.asarray(frame["event_is_lucky"])
        individuals = np.asarray(frame["individuals"])
        frames.append(
            {
                "step": frame["step"],
                "individuals": individuals.tolist(),
                "events": [
                    {"x": float(x), "y": float(y), "lucky": bool(event_types[idx])}
                    for idx, (x, y) in enumerate(events)
                ],
            }
        )
    return {
        "world_size": config.world_size,
        "individual_positions": np.asarray(single_run["individual_positions"]).tolist(),
        "frames": frames,
        "highlighted": [
            {"index": best_index, "kind": "best"},
            {"index": highest_talent_index, "kind": "highest_talent"},
        ],
    }


def variant_best_scatter(
    config: ModelConfig,
    base_seed: int,
    variants: List[Tuple[str, ModelConfig]],
    runs: int = 100,
) -> List[Dict[str, object]]:
    rows = []
    for idx, (label, variant_config) in enumerate(variants):
        batch = run_batch(variant_config, runs=runs, base_seed=base_seed + idx * 2000)
        rows.append(
            {
                "label": label,
                "talents": [row["talent"] for row in batch["best_records"]],
                "successes": [row["success"] for row in batch["best_records"]],
            }
        )
    return rows


def compare_mobility_variants(
    base_seed: int,
    runs: int = 300,
) -> List[Dict[str, object]]:
    variants = [
        ("原版", ModelConfig()),
        (
            "人物移动版",
            ModelConfig(
                individuals_move=True,
                individual_movement_distance=2.0,
            ),
        ),
        (
            "人物游走、幸运不动版",
            ModelConfig(
                individuals_move=True,
                individual_movement_distance=2.0,
                lucky_event_movement_distance=0.0,
            ),
        ),
        (
            "人物游走、幸运和倒霉都不动版",
            ModelConfig(
                individuals_move=True,
                individual_movement_distance=2.0,
                lucky_event_movement_distance=0.0,
                unlucky_event_movement_distance=0.0,
            ),
        ),
        (
            "人物移动+事件闪烁耗尽版",
            ModelConfig(
                individuals_move=True,
                individual_movement_distance=2.0,
                blinking_events=True,
            ),
        ),
    ]

    rows = []
    for idx, (label, variant_config) in enumerate(variants):
        batch = run_batch(
            variant_config,
            runs=runs,
            base_seed=base_seed + idx * 10000,
            collect_best_records=False,
            collect_all_successes=False,
        )
        rows.append(
            {
                "name": label,
                "runs": runs,
                "best_talent_mean": float(np.mean(batch["best_talents"])),
                "best_talent_std": float(np.std(batch["best_talents"])),
                "champion_success_mean": float(np.mean(batch["champion_successes"])),
                "champion_success_median": float(np.median(batch["champion_successes"])),
                "top20_share_mean": float(np.mean(batch["top_20_shares"])),
                "qualified_rate_mean": float(np.mean(batch["qualified_rates"])),
                "lucky_std_mean": float(np.mean(batch["lucky_count_stds"])),
                "unlucky_std_mean": float(np.mean(batch["unlucky_count_stds"])),
                "highest_talent_success_mean": float(np.mean(batch["highest_talent_successes"])),
                "highest_talent_is_champion_rate": float(np.mean(batch["highest_talent_is_champion"]) * 100.0),
            }
        )
    return rows


def _summarize_batch_row(name: str, batch: Dict[str, object]) -> Dict[str, object]:
    return {
        "name": name,
        "best_talent_mean": float(np.mean(batch["best_talents"])),
        "champion_success_mean": float(np.mean(batch["champion_successes"])),
        "top20_share_mean": float(np.mean(batch["top_20_shares"])),
        "qualified_rate_mean": float(np.mean(batch["qualified_rates"])),
        "lucky_std_mean": float(np.mean(batch["lucky_count_stds"])),
        "highest_talent_is_champion_rate": float(
            np.mean(batch["highest_talent_is_champion"]) * 100.0
        ),
    }


def build() -> None:
    from .plots import (
        PAPER_FIG10,
        PAPER_FIG12,
        save_animation_gif,
        save_best_talent_distribution,
        save_extreme_histories,
        save_funding_bar_chart,
        save_global_best_history,
        save_initial_world_snapshot,
        save_luck_relationship,
        save_mobility_comparison,
        save_multiple_runs_distribution,
        save_strategy_comparison_table,
        save_success_distribution,
        save_talent_histogram,
        save_talent_success_scatter,
        save_variant_scatter,
    )
    from .reporting import (
        build_embedded_report_sections,
        build_comprehensive_report_page,
        build_grid_blinking_special_page,
        build_grid_blinking_special_report,
        build_report,
        build_variant_report_pages,
        write_json,
        write_json_script,
    )

    ensure_dirs()
    config = ModelConfig()

    single_run = simulate_once(
        config,
        np.random.default_rng(20260422),
        record_world=True,
        record_histories=True,
    )

    successes = np.asarray(single_run["successes"])
    talents = np.asarray(single_run["talents"])
    lucky_counts = np.asarray(single_run["lucky_counts"])
    unlucky_counts = np.asarray(single_run["unlucky_counts"])
    success_history = np.asarray(single_run["success_history"])
    event_log = np.asarray(single_run["time_event_log"])

    best_index = int(np.argmax(successes))
    worst_index = int(np.argmin(successes))
    highest_talent_index = int(np.argmax(talents))
    top_n = max(1, int(config.number_of_individuals * 0.2))
    top_20_share = float(np.sort(successes)[-top_n:].sum() / successes.sum())

    save_initial_world_snapshot(single_run, FIGURES / "fig01_initial_world.png", config.world_size)
    save_talent_histogram(talents, config.mean_talent, config.stdev_talent, FIGURES / "fig02_talent_hist.png")
    save_success_distribution(successes, FIGURES / "fig03_success_distribution.png")
    save_talent_success_scatter(talents, successes, FIGURES / "fig04_talent_success.png")
    save_luck_relationship(successes, lucky_counts, unlucky_counts, FIGURES / "fig05_luck_relationship.png")
    save_extreme_histories(
        success_history,
        event_log,
        best_index,
        worst_index,
        FIGURES / "fig06_extreme_histories.png",
    )

    batch_100 = run_batch(
        config,
        runs=100,
        base_seed=300000,
        capture_global_best_history=True,
        collect_all_successes=True,
    )
    batch_10000 = run_batch(
        config,
        runs=10000,
        base_seed=600000,
        collect_all_successes=False,
        collect_best_records=False,
    )
    save_multiple_runs_distribution(
        batch_100["all_successes"],
        batch_100["best_records"],
        FIGURES / "fig07_multiple_runs.png",
    )
    save_best_talent_distribution(
        batch_100["best_talents"],
        batch_10000["best_talents"],
        FIGURES / "fig08_best_talent_distribution.png",
    )
    global_best_result = batch_100["global_best"]["result"]
    save_global_best_history(
        np.asarray(global_best_result["success_history"]),
        np.asarray(global_best_result["time_event_log"]),
        int(batch_100["global_best"]["best_index"]),
        FIGURES / "fig09_global_best_history.png",
    )

    funding_table = evaluate_funding_strategies(
        config,
        default_funding_strategies(),
        base_seed=900000,
        runs=100,
    )
    save_funding_bar_chart(funding_table, FIGURES / "fig11_funding_ranking.png")
    save_strategy_comparison_table(
        PAPER_FIG10,
        funding_table,
        FIGURES / "fig10_funding_table_comparison.png",
        "Funding strategy comparison: paper vs replay",
    )

    fixed_funding_table = evaluate_funding_strategies(
        config,
        fixed_total_funding_strategies(),
        base_seed=1200000,
        runs=100,
    )
    save_strategy_comparison_table(
        PAPER_FIG12,
        fixed_funding_table,
        FIGURES / "fig12_fixed_funding_table_comparison.png",
        "Fixed total funding comparison: paper vs replay",
    )

    education_variants = variant_best_scatter(
        config,
        base_seed=1500000,
        variants=[
            ("mean=0.6, stdev=0.2", ModelConfig(stdev_talent=0.2)),
            ("mean=0.7, stdev=0.1", ModelConfig(mean_talent=0.7)),
        ],
        runs=100,
    )
    save_variant_scatter(
        education_variants,
        FIGURES / "fig13_education_variants.png",
        "Education / training variants",
    )

    environment_variants = variant_best_scatter(
        config,
        base_seed=1800000,
        variants=[
            ("lucky share = 80%", ModelConfig(lucky_event_share=0.8)),
            ("lucky share = 20%", ModelConfig(lucky_event_share=0.2)),
        ],
        runs=100,
    )
    save_variant_scatter(
        environment_variants,
        FIGURES / "fig14_environment_variants.png",
        "Environment luck variants",
    )

    mobility_comparison = compare_mobility_variants(
        base_seed=2100000,
        runs=300,
    )
    save_mobility_comparison(
        mobility_comparison,
        FIGURES / "fig15_mobility_comparison.png",
    )
    specific_people_summary = build_specific_people_summary(
        runs=1000,
        base_seed=3100000,
        sensitivity_runs=400,
    )

    animation_payload = build_animation_payload(single_run, config)
    write_json(DATA / "animation.json", animation_payload)
    save_animation_gif(animation_payload, MEDIA / "world_animation.gif")

    interesting_cases = [
        {
            "title": "单次实验冠军",
            "talent": float(talents[best_index]),
            "success": float(successes[best_index]),
            "lucky_events": int(lucky_counts[best_index]),
            "unlucky_events": int(unlucky_counts[best_index]),
            "comment": "不是最有天赋的人，但吃到了足够多的好运。",
        },
        {
            "title": "单次实验最高天赋者",
            "talent": float(talents[highest_talent_index]),
            "success": float(successes[highest_talent_index]),
            "lucky_events": int(lucky_counts[highest_talent_index]),
            "unlucky_events": int(unlucky_counts[highest_talent_index]),
            "comment": "天赋最高，不代表最后站上顶点。",
        },
        {
            "title": "单次实验最倒霉者",
            "talent": float(talents[worst_index]),
            "success": float(successes[worst_index]),
            "lucky_events": int(lucky_counts[worst_index]),
            "unlucky_events": int(unlucky_counts[worst_index]),
            "comment": "连着吃坏运气，success 会一路被腰斩。",
        },
        {
            "title": "100 次实验总冠军",
            "talent": float(batch_100["global_best"]["result"]["talents"][batch_100["global_best"]["best_index"]]),
            "success": float(batch_100["global_best"]["success"]),
            "lucky_events": int(batch_100["global_best"]["result"]["lucky_counts"][batch_100["global_best"]["best_index"]]),
            "unlucky_events": int(batch_100["global_best"]["result"]["unlucky_counts"][batch_100["global_best"]["best_index"]]),
            "comment": "这是 100 次实验里最夸张的一次幸运叠加。",
        },
    ]

    summary = {
        "config": asdict(config),
        "single_run_best_success": float(successes[best_index]),
        "single_run_max_talent": float(talents[highest_talent_index]),
        "top_20_share": top_20_share,
        "best_talent_100_mean": float(np.mean(batch_100["best_talents"])),
        "best_talent_10000_mean": float(np.mean(batch_10000["best_talents"])),
        "best_talent_10000_std": float(np.std(batch_10000["best_talents"])),
        "interesting_cases": interesting_cases,
        "funding_table": funding_table,
        "fixed_funding_table": fixed_funding_table,
        "mobility_comparison": mobility_comparison,
        "specific_people_mvp": specific_people_summary,
        "figure_paths": {
            "fig01": "generated/figures/fig01_initial_world.png",
            "fig02": "generated/figures/fig02_talent_hist.png",
            "fig03": "generated/figures/fig03_success_distribution.png",
            "fig04": "generated/figures/fig04_talent_success.png",
            "fig05": "generated/figures/fig05_luck_relationship.png",
            "fig06": "generated/figures/fig06_extreme_histories.png",
            "fig07": "generated/figures/fig07_multiple_runs.png",
            "fig08": "generated/figures/fig08_best_talent_distribution.png",
            "fig09": "generated/figures/fig09_global_best_history.png",
            "fig10": "generated/figures/fig10_funding_table_comparison.png",
            "fig11": "generated/figures/fig11_funding_ranking.png",
            "fig12": "generated/figures/fig12_fixed_funding_table_comparison.png",
            "fig13": "generated/figures/fig13_education_variants.png",
            "fig14": "generated/figures/fig14_environment_variants.png",
            "fig15": "generated/figures/fig15_mobility_comparison.png",
        },
        "gif_path": "generated/media/world_animation.gif",
    }

    write_json(DATA / "site_data.json", summary)
    write_json_script(DATA / "site_data.js", "__TVL_SITE_DATA__", summary)
    write_json_script(DATA / "animation.js", "__TVL_ANIMATION_DATA__", animation_payload)
    variant_pages = build_variant_report_pages(summary, WEB_REPORTS)
    comprehensive_page = build_comprehensive_report_page(
        summary,
        WEB_REPORTS / "00_综合分析报告.html",
        variant_pages,
    )
    summary["report_pages"] = [comprehensive_page, *variant_pages]
    summary["report_sections"] = build_embedded_report_sections(WEB, summary["report_pages"])
    write_json(DATA / "site_data.json", summary)
    write_json_script(DATA / "site_data.js", "__TVL_SITE_DATA__", summary)
    build_report(ROOT, summary, REPORT_PATH)

    grid_blinking_config = ModelConfig(
        number_of_individuals=100,
        number_of_events=50,
        individuals_move=True,
        individual_initial_layout="grid",
        individual_grid_columns=10,
        blinking_events=True,
    )
    random_blinking_config = ModelConfig(
        number_of_individuals=100,
        number_of_events=50,
        individuals_move=True,
        blinking_events=True,
    )

    grid_single_run = simulate_once(
        grid_blinking_config,
        np.random.default_rng(26042026),
        record_world=True,
        record_histories=True,
    )
    grid_successes = np.asarray(grid_single_run["successes"])
    grid_talents = np.asarray(grid_single_run["talents"])
    grid_lucky_counts = np.asarray(grid_single_run["lucky_counts"])
    grid_unlucky_counts = np.asarray(grid_single_run["unlucky_counts"])

    grid_best_index = int(np.argmax(grid_successes))
    grid_worst_index = int(np.argmin(grid_successes))
    grid_highest_talent_index = int(np.argmax(grid_talents))
    grid_top_n = max(1, int(grid_blinking_config.number_of_individuals * 0.2))

    save_initial_world_snapshot(
        grid_single_run,
        FIGURES / "grid_blinking_100_initial_world.png",
        grid_blinking_config.world_size,
    )
    save_success_distribution(
        grid_successes,
        FIGURES / "grid_blinking_100_success_distribution.png",
    )
    save_talent_success_scatter(
        grid_talents,
        grid_successes,
        FIGURES / "grid_blinking_100_talent_success.png",
    )

    grid_animation_payload = build_animation_payload(grid_single_run, grid_blinking_config)
    write_json(DATA / "grid_blinking_100_animation.json", grid_animation_payload)
    write_json_script(
        DATA / "grid_blinking_100_animation.js",
        "__TVL_GRID_BLINKING_100_ANIMATION__",
        grid_animation_payload,
    )
    save_animation_gif(
        grid_animation_payload,
        MEDIA / "grid_blinking_100_animation.gif",
    )

    grid_batch_100 = run_batch(
        grid_blinking_config,
        runs=100,
        base_seed=26100000,
        capture_global_best_history=True,
    )
    grid_batch_300 = run_batch(
        grid_blinking_config,
        runs=300,
        base_seed=26200000,
        collect_best_records=False,
        collect_all_successes=False,
    )
    random_batch_300 = run_batch(
        random_blinking_config,
        runs=300,
        base_seed=26300000,
        collect_best_records=False,
        collect_all_successes=False,
    )

    comparison_rows = [
        _summarize_batch_row("随机起点 + 人物移动 + 事件闪烁耗尽", random_batch_300),
        _summarize_batch_row("10×10 网格起点 + 人物移动 + 事件闪烁耗尽", grid_batch_300),
    ]

    grid_summary = {
        "title": "100人网格起点 + 人物移动 + 事件闪烁耗尽",
        "headline": "这个版本单独看的重点不是天赋，而是规则整齐的起点，在事件会耗尽的世界里到底还能影响多大。",
        "config": asdict(grid_blinking_config),
        "single_run_best_success": float(grid_successes[grid_best_index]),
        "single_run_max_talent": float(grid_talents[grid_highest_talent_index]),
        "top_20_share": float(np.sort(grid_successes)[-grid_top_n:].sum() / grid_successes.sum()),
        "best_talent_100_mean": float(np.mean(grid_batch_100["best_talents"])),
        "champion_success_100_mean": float(np.mean(grid_batch_100["champion_successes"])),
        "comparison_rows": comparison_rows,
        "interesting_cases": [
            {
                "title": "单次实验冠军",
                "talent": float(grid_talents[grid_best_index]),
                "success": float(grid_successes[grid_best_index]),
                "lucky_events": int(grid_lucky_counts[grid_best_index]),
                "unlucky_events": int(grid_unlucky_counts[grid_best_index]),
                "comment": "起点再整齐，最后冲到前面的也还是更会接住好运的人。",
            },
            {
                "title": "单次实验最高天赋者",
                "talent": float(grid_talents[grid_highest_talent_index]),
                "success": float(grid_successes[grid_highest_talent_index]),
                "lucky_events": int(grid_lucky_counts[grid_highest_talent_index]),
                "unlucky_events": int(grid_unlucky_counts[grid_highest_talent_index]),
                "comment": "天赋最高的人，依旧不保证是冠军。",
            },
            {
                "title": "单次实验最倒霉者",
                "talent": float(grid_talents[grid_worst_index]),
                "success": float(grid_successes[grid_worst_index]),
                "lucky_events": int(grid_lucky_counts[grid_worst_index]),
                "unlucky_events": int(grid_unlucky_counts[grid_worst_index]),
                "comment": "事件会耗尽，但坏运照样足够把人压到很低。",
            },
            {
                "title": "100 次实验总冠军",
                "talent": float(
                    grid_batch_100["global_best"]["result"]["talents"][
                        grid_batch_100["global_best"]["best_index"]
                    ]
                ),
                "success": float(grid_batch_100["global_best"]["success"]),
                "lucky_events": int(
                    grid_batch_100["global_best"]["result"]["lucky_counts"][
                        grid_batch_100["global_best"]["best_index"]
                    ]
                ),
                "unlucky_events": int(
                    grid_batch_100["global_best"]["result"]["unlucky_counts"][
                        grid_batch_100["global_best"]["best_index"]
                    ]
                ),
                "comment": "100 次里最夸张的一次，还是靠连续吃到好运。",
            },
        ],
        "figure_paths": {
            "initial": "generated/figures/grid_blinking_100_initial_world.png",
            "success_distribution": "generated/figures/grid_blinking_100_success_distribution.png",
            "talent_success": "generated/figures/grid_blinking_100_talent_success.png",
        },
        "gif_path": "generated/media/grid_blinking_100_animation.gif",
    }

    write_json(DATA / "grid_blinking_100_summary.json", grid_summary)
    write_json_script(
        DATA / "grid_blinking_100_summary.js",
        "__TVL_GRID_BLINKING_100_SUMMARY__",
        grid_summary,
    )
    build_grid_blinking_special_page(
        ROOT,
        grid_summary,
        WEB / "grid_blinking_100.html",
    )
    build_grid_blinking_special_report(
        ROOT,
        grid_summary,
        GRID_BLINKING_REPORT_PATH,
    )


if __name__ == "__main__":
    build()
