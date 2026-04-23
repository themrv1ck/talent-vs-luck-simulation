from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Sequence

import numpy as np

from .model import _grid_initial_positions, _move_events, _torus_delta, ModelConfig


PROFILE_FIELD_META: List[Dict[str, str]] = [
    {"key": "growth_environment", "label": "成长/资源环境"},
    {"key": "learning_foundation", "label": "学习与技能基础"},
    {"key": "career_leverage", "label": "职业路径与行业杠杆"},
    {"key": "execution_consistency", "label": "执行一致性"},
    {"key": "persistence", "label": "持续投入"},
    {"key": "risk_preference", "label": "风险偏好"},
    {"key": "resilience", "label": "挫折恢复力"},
    {"key": "network_access", "label": "社会/资源网络"},
    {"key": "opportunity_recognition", "label": "机会识别"},
    {"key": "opportunity_conversion", "label": "机会转化"},
]


PARAMETER_META: List[Dict[str, str]] = [
    {"key": "talent_base", "label": "基础能力"},
    {"key": "execution", "label": "执行"},
    {"key": "risk_tolerance", "label": "风险容忍"},
    {"key": "shock_resistance", "label": "抗打击"},
    {"key": "opportunity_recognition", "label": "识别机会"},
    {"key": "opportunity_conversion", "label": "转化机会"},
]


@dataclass(frozen=True)
class SpecificPeopleConfig:
    world_size: int = 81
    number_of_events: int = 72
    lucky_event_share: float = 0.5
    simulation_steps: int = 80
    initial_success: float = 10.0
    event_movement_distance: float = 1.8
    interaction_radius: float = 2.2
    base_agent_speed: float = 1.75
    agent_speed_stdev: float = 0.35
    base_direction_stdev: float = np.pi / 7.5


def _unit_scale(value: int) -> float:
    if value < 1 or value > 5:
        raise ValueError(f"Profile rating must be in 1-5, got {value}")
    return (value - 1.0) / 4.0


def _clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return float(min(upper, max(lower, value)))


def default_specific_people_profiles() -> List[Dict[str, object]]:
    raw_profiles = [
        {
            "id": "P1",
            "label": "P1",
            "tagline": "高技能、稳执行、低风险",
            "summary": "技能底盘强，执行稳定，但探索偏保守，网络资源弱。",
            "highlights": ["技能高", "执行稳", "风险低"],
            "fields": {
                "growth_environment": 3,
                "learning_foundation": 5,
                "career_leverage": 3,
                "execution_consistency": 5,
                "persistence": 4,
                "risk_preference": 2,
                "resilience": 3,
                "network_access": 2,
                "opportunity_recognition": 3,
                "opportunity_conversion": 4,
            },
        },
        {
            "id": "P2",
            "label": "P2",
            "tagline": "平台资源强、机会转化高",
            "summary": "基础能力不错，平台杠杆和网络资源强，机会转化效率最高。",
            "highlights": ["平台强", "网络强", "转化高"],
            "fields": {
                "growth_environment": 4,
                "learning_foundation": 4,
                "career_leverage": 5,
                "execution_consistency": 4,
                "persistence": 3,
                "risk_preference": 3,
                "resilience": 4,
                "network_access": 5,
                "opportunity_recognition": 4,
                "opportunity_conversion": 5,
            },
        },
        {
            "id": "P3",
            "label": "P3",
            "tagline": "高探索、高识别、高波动",
            "summary": "更愿意冒险，识别机会快，但执行与抗打击都不够稳。",
            "highlights": ["探索高", "识别高", "波动大"],
            "fields": {
                "growth_environment": 3,
                "learning_foundation": 3,
                "career_leverage": 4,
                "execution_consistency": 3,
                "persistence": 3,
                "risk_preference": 5,
                "resilience": 2,
                "network_access": 3,
                "opportunity_recognition": 5,
                "opportunity_conversion": 3,
            },
        },
        {
            "id": "P4",
            "label": "P4",
            "tagline": "逆境韧性强、长期主义、慢热",
            "summary": "起点资源弱，但抗打击和长期投入强，吃亏后更能慢慢爬回来。",
            "highlights": ["韧性高", "持续强", "网络弱"],
            "fields": {
                "growth_environment": 2,
                "learning_foundation": 4,
                "career_leverage": 3,
                "execution_consistency": 4,
                "persistence": 5,
                "risk_preference": 2,
                "resilience": 5,
                "network_access": 2,
                "opportunity_recognition": 3,
                "opportunity_conversion": 4,
            },
        },
    ]
    return [attach_parameters(profile) for profile in raw_profiles]


def attach_parameters(profile: Dict[str, object]) -> Dict[str, object]:
    fields = profile["fields"]
    learning = _unit_scale(fields["learning_foundation"])
    execution = _unit_scale(fields["execution_consistency"])
    risk_tolerance = _unit_scale(fields["risk_preference"])
    growth = _unit_scale(fields["growth_environment"])
    resilience = _unit_scale(fields["resilience"])
    network = _unit_scale(fields["network_access"])
    career = _unit_scale(fields["career_leverage"])
    recognition = _unit_scale(fields["opportunity_recognition"])
    conversion = _unit_scale(fields["opportunity_conversion"])

    network_bonus = 0.6 * network + 0.4 * career
    parameters = {
        "talent_base": _clamp(learning),
        "execution": _clamp(execution),
        "risk_tolerance": _clamp(risk_tolerance),
        "shock_resistance": _clamp(0.7 * resilience + 0.3 * growth),
        "opportunity_recognition": _clamp(0.5 * recognition + 0.3 * learning + 0.2 * career),
        "opportunity_conversion": _clamp(0.5 * conversion + 0.3 * execution + 0.2 * network_bonus),
    }
    lucky_capture_probability = _clamp(
        0.40 * parameters["talent_base"]
        + 0.20 * parameters["execution"]
        + 0.20 * parameters["opportunity_recognition"]
        + 0.20 * parameters["opportunity_conversion"]
    )

    enriched = dict(profile)
    enriched["parameters"] = parameters
    enriched["lucky_capture_probability"] = lucky_capture_probability
    return enriched


def _copy_people_with_overrides(
    people: Sequence[Dict[str, object]],
    parameter: str | None = None,
    delta: float = 0.0,
) -> List[Dict[str, object]]:
    copied: List[Dict[str, object]] = []
    for person in people:
        cloned = dict(person)
        parameters = {key: float(value) for key, value in person["parameters"].items()}
        if parameter is not None:
            parameters[parameter] = _clamp(parameters[parameter] + delta)
        cloned["parameters"] = parameters
        cloned["lucky_capture_probability"] = _clamp(
            0.40 * parameters["talent_base"]
            + 0.20 * parameters["execution"]
            + 0.20 * parameters["opportunity_recognition"]
            + 0.20 * parameters["opportunity_conversion"]
        )
        copied.append(cloned)
    return copied


def _rank_positions(values: np.ndarray) -> np.ndarray:
    order = np.argsort(-values, kind="stable")
    ranks = np.empty_like(order)
    ranks[order] = np.arange(1, values.shape[0] + 1)
    return ranks


def _move_people(
    positions: np.ndarray,
    headings: np.ndarray,
    people: Sequence[Dict[str, object]],
    config: SpecificPeopleConfig,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    next_positions = positions.copy()
    next_headings = headings.copy()

    for index, person in enumerate(people):
        parameters = person["parameters"]
        risk = parameters["risk_tolerance"]
        execution = parameters["execution"]
        speed_mean = config.base_agent_speed * (0.8 + 0.45 * risk)
        speed_sigma = max(0.08, config.agent_speed_stdev * (0.8 + 0.4 * risk))
        direction_sigma = config.base_direction_stdev * (1.1 - 0.25 * execution + 0.25 * risk)

        next_headings[index] = np.mod(headings[index] + rng.normal(0.0, direction_sigma), 2.0 * np.pi)
        speed = max(0.0, rng.normal(speed_mean, speed_sigma))
        next_positions[index, 0] = np.mod(
            positions[index, 0] + np.cos(next_headings[index]) * speed,
            config.world_size,
        )
        next_positions[index, 1] = np.mod(
            positions[index, 1] + np.sin(next_headings[index]) * speed,
            config.world_size,
        )

    return next_positions, next_headings


def _find_contacts(
    positions: np.ndarray,
    event_positions: np.ndarray,
    config: SpecificPeopleConfig,
    rng: np.random.Generator,
) -> List[tuple[int, int]]:
    dx = _torus_delta(
        event_positions[:, None, 0],
        positions[None, :, 0],
        config.world_size,
    )
    dy = _torus_delta(
        event_positions[:, None, 1],
        positions[None, :, 1],
        config.world_size,
    )
    close_mask = (dx * dx + dy * dy) <= (config.interaction_radius ** 2)
    pairs: List[tuple[int, int]] = []

    for person_index in range(positions.shape[0]):
        event_indices = np.flatnonzero(close_mask[:, person_index])
        if event_indices.size == 0:
            continue
        chosen = int(event_indices[int(rng.integers(0, event_indices.size))])
        pairs.append((person_index, chosen))

    return pairs


def simulate_specific_people_once(
    config: SpecificPeopleConfig,
    people: Sequence[Dict[str, object]],
    rng: np.random.Generator,
    lucky_disabled_for: frozenset[int] | None = None,
    unlucky_disabled_for: frozenset[int] | None = None,
    record_history: bool = True,
    record_events: bool = True,
) -> Dict[str, object]:
    lucky_disabled_for = lucky_disabled_for or frozenset()
    unlucky_disabled_for = unlucky_disabled_for or frozenset()
    person_count = len(people)

    positions = _grid_initial_positions(person_count, config.world_size, 2)
    positions = np.mod(positions + rng.uniform(0.0, config.world_size, size=(1, 2)), config.world_size)
    positions = positions[rng.permutation(person_count)]
    headings = rng.uniform(0.0, 2.0 * np.pi, person_count)

    model_like = ModelConfig(
        world_size=config.world_size,
        number_of_events=config.number_of_events,
        movement_distance=config.event_movement_distance,
        lucky_event_share=config.lucky_event_share,
    )
    event_positions = rng.uniform(0.0, config.world_size, size=(config.number_of_events, 2))
    event_is_lucky = rng.random(config.number_of_events) < config.lucky_event_share

    successes = np.full(person_count, config.initial_success, dtype=float)
    lucky_hits = np.zeros(person_count, dtype=np.int32)
    lucky_captures = np.zeros(person_count, dtype=np.int32)
    unlucky_hits = np.zeros(person_count, dtype=np.int32)
    success_history = np.empty((config.simulation_steps + 1, person_count), dtype=float)
    success_history[0] = successes
    event_steps: List[Dict[str, object]] = []

    for step in range(1, config.simulation_steps + 1):
        positions, headings = _move_people(positions, headings, people, config, rng)
        event_positions = _move_events(event_positions, event_is_lucky, model_like, rng)
        contact_pairs = _find_contacts(positions, event_positions, config, rng)
        step_hits: List[Dict[str, object]] = []

        for person_index, event_index in contact_pairs:
            person = people[person_index]
            parameters = person["parameters"]
            success_before = float(successes[person_index])
            if event_is_lucky[event_index]:
                lucky_hits[person_index] += 1
                captured = False
                if person_index not in lucky_disabled_for:
                    if rng.random() < person["lucky_capture_probability"]:
                        successes[person_index] *= 2.0
                        lucky_captures[person_index] += 1
                        captured = True

                if record_events:
                    step_hits.append(
                        {
                            "person_id": person["id"],
                            "person_label": person["label"],
                            "type": "lucky",
                            "captured": captured,
                            "success_before": success_before,
                            "success_after": float(successes[person_index]),
                        }
                    )
            else:
                unlucky_hits[person_index] += 1
                retention = 1.0 if person_index in unlucky_disabled_for else (0.5 + 0.3 * parameters["shock_resistance"])
                successes[person_index] *= retention
                if record_events:
                    step_hits.append(
                        {
                            "person_id": person["id"],
                            "person_label": person["label"],
                            "type": "unlucky",
                            "captured": False,
                            "success_before": success_before,
                            "success_after": float(successes[person_index]),
                        }
                    )

        success_history[step] = successes
        if record_events and step_hits:
            event_steps.append({"step": step, "hits": step_hits})

    final_ranks = _rank_positions(successes)
    rank_history = np.vstack([_rank_positions(row) for row in success_history])

    return {
        "successes": successes,
        "success_history": success_history,
        "rank_history": rank_history,
        "positions": positions,
        "lucky_hits": lucky_hits,
        "lucky_captures": lucky_captures,
        "unlucky_hits": unlucky_hits,
        "event_steps": event_steps,
        "final_ranks": final_ranks,
    }


def run_specific_people_batch(
    config: SpecificPeopleConfig,
    people: Sequence[Dict[str, object]],
    runs: int,
    base_seed: int,
    lucky_disabled_for: frozenset[int] | None = None,
    unlucky_disabled_for: frozenset[int] | None = None,
    capture_representative: bool = False,
) -> Dict[str, object]:
    person_count = len(people)
    final_successes = np.empty((runs, person_count), dtype=float)
    final_ranks = np.empty((runs, person_count), dtype=np.int32)
    mean_success_history = np.zeros((config.simulation_steps + 1, person_count), dtype=float)
    lucky_hits = np.zeros(person_count, dtype=float)
    lucky_captures = np.zeros(person_count, dtype=float)
    unlucky_hits = np.zeros(person_count, dtype=float)
    representative_result = None
    representative_seed = None
    representative_score = -np.inf

    for run_index in range(runs):
        seed = base_seed + run_index
        result = simulate_specific_people_once(
            config,
            people,
            np.random.default_rng(seed),
            lucky_disabled_for=lucky_disabled_for,
            unlucky_disabled_for=unlucky_disabled_for,
            record_history=True,
            record_events=capture_representative,
        )
        final_successes[run_index] = result["successes"]
        final_ranks[run_index] = result["final_ranks"]
        mean_success_history += result["success_history"]
        lucky_hits += result["lucky_hits"]
        lucky_captures += result["lucky_captures"]
        unlucky_hits += result["unlucky_hits"]

        if capture_representative:
            score = float(np.std(np.log2(result["successes"] + 1.0))) + 0.02 * len(result["event_steps"])
            if score > representative_score:
                representative_result = result
                representative_seed = seed
                representative_score = score

    mean_success_history /= runs
    winner_counts = np.array([(final_ranks[:, index] == 1).sum() for index in range(person_count)], dtype=float)
    rank_matrix = np.array(
        [[(final_ranks[:, index] == rank).mean() for rank in range(1, person_count + 1)] for index in range(person_count)],
        dtype=float,
    )

    quantiles = {
        "p10": np.percentile(final_successes, 10, axis=0),
        "p25": np.percentile(final_successes, 25, axis=0),
        "p50": np.percentile(final_successes, 50, axis=0),
        "p75": np.percentile(final_successes, 75, axis=0),
        "p90": np.percentile(final_successes, 90, axis=0),
    }

    return {
        "runs": runs,
        "final_successes": final_successes,
        "mean_success_history": mean_success_history,
        "winner_rates": winner_counts / runs,
        "rank_matrix": rank_matrix,
        "mean_final_success": np.mean(final_successes, axis=0),
        "quantiles": quantiles,
        "mean_lucky_hits": lucky_hits / runs,
        "mean_lucky_captures": lucky_captures / runs,
        "mean_unlucky_hits": unlucky_hits / runs,
        "representative_result": representative_result,
        "representative_seed": representative_seed,
    }


def _build_single_run_payload(
    people: Sequence[Dict[str, object]],
    result: Dict[str, object],
    seed: int,
) -> Dict[str, object]:
    counts = []
    for index, person in enumerate(people):
        counts.append(
            {
                "person_id": person["id"],
                "person_label": person["label"],
                "final_success": float(result["successes"][index]),
                "final_rank": int(result["final_ranks"][index]),
                "lucky_hits": int(result["lucky_hits"][index]),
                "lucky_captures": int(result["lucky_captures"][index]),
                "unlucky_hits": int(result["unlucky_hits"][index]),
            }
        )

    return {
        "seed": seed,
        "success_history": np.asarray(result["success_history"]).tolist(),
        "rank_history": np.asarray(result["rank_history"]).tolist(),
        "event_steps": result["event_steps"],
        "counts": counts,
    }


def _build_multi_run_payload(
    people: Sequence[Dict[str, object]],
    batch: Dict[str, object],
) -> Dict[str, object]:
    summaries = []
    for index, person in enumerate(people):
        samples = batch["final_successes"][:, index]
        summaries.append(
            {
                "person_id": person["id"],
                "person_label": person["label"],
                "mean_final_success": float(batch["mean_final_success"][index]),
                "winner_rate": float(batch["winner_rates"][index]),
                "rank_rates": [float(value) for value in batch["rank_matrix"][index]],
                "mean_lucky_hits": float(batch["mean_lucky_hits"][index]),
                "mean_lucky_captures": float(batch["mean_lucky_captures"][index]),
                "mean_unlucky_hits": float(batch["mean_unlucky_hits"][index]),
                "samples": [float(value) for value in samples.tolist()],
                "box_stats": {
                    "p10": float(batch["quantiles"]["p10"][index]),
                    "p25": float(batch["quantiles"]["p25"][index]),
                    "p50": float(batch["quantiles"]["p50"][index]),
                    "p75": float(batch["quantiles"]["p75"][index]),
                    "p90": float(batch["quantiles"]["p90"][index]),
                },
            }
        )

    return {
        "runs": int(batch["runs"]),
        "average_trajectory": np.asarray(batch["mean_success_history"]).tolist(),
        "people": summaries,
    }


def _build_sensitivity_payload(
    people: Sequence[Dict[str, object]],
    config: SpecificPeopleConfig,
    baseline_batch: Dict[str, object],
    base_seed: int,
    runs: int,
) -> List[Dict[str, object]]:
    rows = []
    baseline_means = baseline_batch["mean_final_success"]

    for index, person in enumerate(people):
        lucky_removed = run_specific_people_batch(
            config,
            people,
            runs=runs,
            base_seed=base_seed + index * 2000,
            lucky_disabled_for=frozenset({index}),
            capture_representative=False,
        )
        unlucky_removed = run_specific_people_batch(
            config,
            people,
            runs=runs,
            base_seed=base_seed + 10000 + index * 2000,
            unlucky_disabled_for=frozenset({index}),
            capture_representative=False,
        )
        baseline_mean = float(baseline_means[index])
        lucky_removed_mean = float(lucky_removed["mean_final_success"][index])
        unlucky_removed_mean = float(unlucky_removed["mean_final_success"][index])
        lucky_drop_pct = 0.0 if baseline_mean == 0 else max(0.0, (baseline_mean - lucky_removed_mean) / baseline_mean * 100.0)
        unlucky_relief_pct = 0.0 if baseline_mean == 0 else max(0.0, (unlucky_removed_mean - baseline_mean) / baseline_mean * 100.0)

        rows.append(
            {
                "person_id": person["id"],
                "person_label": person["label"],
                "lucky_drop_pct": lucky_drop_pct,
                "bad_luck_relief_pct": unlucky_relief_pct,
            }
        )

    return rows


def _build_parameter_influence_payload(
    people: Sequence[Dict[str, object]],
    config: SpecificPeopleConfig,
    baseline_batch: Dict[str, object],
    base_seed: int,
    runs: int,
) -> List[Dict[str, object]]:
    baseline_median_center = np.mean(baseline_batch["quantiles"]["p50"])
    rows = []
    for offset, meta in enumerate(PARAMETER_META):
        boosted_people = _copy_people_with_overrides(people, parameter=meta["key"], delta=0.1)
        boosted_batch = run_specific_people_batch(
            config,
            boosted_people,
            runs=runs,
            base_seed=base_seed + offset * 2000,
            capture_representative=False,
        )
        boosted_median_center = np.mean(boosted_batch["quantiles"]["p50"])
        gain_pct = (
            0.0
            if baseline_median_center == 0
            else (boosted_median_center - baseline_median_center) / baseline_median_center * 100.0
        )
        rows.append(
            {
                "parameter": meta["key"],
                "label": meta["label"],
                "avg_gain_pct": float(gain_pct),
            }
        )
    rows.sort(key=lambda row: row["avg_gain_pct"], reverse=True)
    return rows


def build_specific_people_summary(
    runs: int = 1000,
    base_seed: int = 3100000,
    sensitivity_runs: int = 400,
) -> Dict[str, object]:
    config = SpecificPeopleConfig()
    people = default_specific_people_profiles()
    baseline_batch = run_specific_people_batch(
        config,
        people,
        runs=runs,
        base_seed=base_seed,
        capture_representative=True,
    )
    representative = baseline_batch["representative_result"]
    representative_seed = baseline_batch["representative_seed"] or base_seed

    if representative is None:
        representative = simulate_specific_people_once(
            config,
            people,
            np.random.default_rng(representative_seed),
            record_history=True,
            record_events=True,
        )

    sensitivity = _build_sensitivity_payload(
        people,
        config,
        baseline_batch,
        base_seed=base_seed + 40000,
        runs=sensitivity_runs,
    )
    parameter_influence = _build_parameter_influence_payload(
        people,
        config,
        baseline_batch,
        base_seed=base_seed + 80000,
        runs=sensitivity_runs,
    )

    return {
        "definition": "4 个固定画像共享同一套随机事件世界，用重复实验比较谁更能接住好运、扛住坏运。",
        "config": asdict(config),
        "field_meta": PROFILE_FIELD_META,
        "parameter_meta": PARAMETER_META,
        "profiles": people,
        "single_run": _build_single_run_payload(people, representative, representative_seed),
        "multi_run": _build_multi_run_payload(people, baseline_batch),
        "sensitivity": {
            "runs": sensitivity_runs,
            "people": sensitivity,
        },
        "parameter_influence": {
            "runs": sensitivity_runs,
            "rows": parameter_influence,
        },
    }
