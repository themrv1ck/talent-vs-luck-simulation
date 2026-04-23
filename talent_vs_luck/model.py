from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np


@dataclass(frozen=True)
class ModelConfig:
    world_size: int = 201
    number_of_individuals: int = 1000
    number_of_events: int = 500
    lucky_event_share: float = 0.5
    mean_talent: float = 0.6
    stdev_talent: float = 0.1
    initial_success: float = 10.0
    simulation_steps: int = 80
    movement_distance: float = 2.0
    lucky_event_movement_distance: Optional[float] = None
    unlucky_event_movement_distance: Optional[float] = None
    interaction_radius: float = 1.0
    funding_interval_steps: int = 10
    individuals_move: bool = False
    individual_initial_layout: str = "random"
    individual_grid_columns: Optional[int] = None
    individual_movement_distance: float = 2.0
    individual_speed_stdev: float = 0.5
    individual_direction_stdev: float = np.pi / 8.0
    blinking_events: bool = False
    event_appearance_probability: float = 0.08
    event_disappearance_probability: float = 0.18


@dataclass(frozen=True)
class FundingStrategy:
    name: str
    kind: str
    recipient_share: float = 1.0
    amount_per_recipient: float = 0.0
    others_amount_per_recipient: float = 0.0
    fixed_total_per_round: Optional[float] = None
    best_share_in_mixed_pool: float = 0.5
    notes: str = ""


def sample_truncated_normal(
    rng: np.random.Generator,
    mean: float,
    stdev: float,
    size: int,
) -> np.ndarray:
    values = rng.normal(mean, stdev, size)
    mask = (values < 0.0) | (values > 1.0)
    while np.any(mask):
        values[mask] = rng.normal(mean, stdev, mask.sum())
        mask = (values < 0.0) | (values > 1.0)
    return values


def _wrap(values: np.ndarray, world_size: int) -> np.ndarray:
    return np.mod(values, world_size)


def _random_walk_positions(
    positions: np.ndarray,
    rng: np.random.Generator,
    distance: float,
    world_size: int,
) -> np.ndarray:
    if distance == 0.0 or positions.shape[0] == 0:
        return positions.copy()
    headings = rng.uniform(0.0, 2.0 * np.pi, positions.shape[0])
    vectors = np.column_stack((np.cos(headings), np.sin(headings))) * distance
    return _wrap(positions + vectors, world_size)


def _move_events(
    event_positions: np.ndarray,
    event_is_lucky: np.ndarray,
    config: ModelConfig,
    rng: np.random.Generator,
) -> np.ndarray:
    lucky_distance = (
        config.movement_distance
        if config.lucky_event_movement_distance is None
        else config.lucky_event_movement_distance
    )
    unlucky_distance = (
        config.movement_distance
        if config.unlucky_event_movement_distance is None
        else config.unlucky_event_movement_distance
    )

    if lucky_distance == unlucky_distance:
        return _random_walk_positions(
            event_positions,
            rng,
            lucky_distance,
            config.world_size,
        )

    next_positions = event_positions.copy()
    lucky_mask = event_is_lucky
    unlucky_mask = ~event_is_lucky
    if np.any(lucky_mask):
        next_positions[lucky_mask] = _random_walk_positions(
            event_positions[lucky_mask],
            rng,
            lucky_distance,
            config.world_size,
        )
    if np.any(unlucky_mask):
        next_positions[unlucky_mask] = _random_walk_positions(
            event_positions[unlucky_mask],
            rng,
            unlucky_distance,
            config.world_size,
        )
    return next_positions


def _move_individuals_with_normal_motion(
    positions: np.ndarray,
    headings: np.ndarray,
    rng: np.random.Generator,
    mean_speed: float,
    speed_stdev: float,
    direction_stdev: float,
    world_size: int,
) -> tuple[np.ndarray, np.ndarray]:
    heading_noise = rng.normal(0.0, direction_stdev, positions.shape[0])
    next_headings = np.mod(headings + heading_noise, 2.0 * np.pi)
    speeds = np.maximum(0.0, rng.normal(mean_speed, speed_stdev, positions.shape[0]))
    vectors = np.column_stack((np.cos(next_headings), np.sin(next_headings))) * speeds[:, None]
    return _wrap(positions + vectors, world_size), next_headings


def _torus_delta(a: np.ndarray, b: np.ndarray, world_size: int) -> np.ndarray:
    delta = np.abs(a - b)
    return np.minimum(delta, world_size - delta)


def _grid_initial_positions(
    count: int,
    world_size: int,
    columns: Optional[int],
) -> np.ndarray:
    if count <= 0:
        return np.empty((0, 2), dtype=float)

    grid_columns = columns or int(np.ceil(np.sqrt(count)))
    grid_columns = max(1, grid_columns)
    grid_rows = int(np.ceil(count / grid_columns))

    x_coords = (np.arange(1, grid_columns + 1, dtype=float) * world_size) / (grid_columns + 1)
    y_coords = (np.arange(1, grid_rows + 1, dtype=float) * world_size) / (grid_rows + 1)
    mesh_x, mesh_y = np.meshgrid(x_coords, y_coords)
    positions = np.column_stack((mesh_x.ravel(), mesh_y.ravel()))
    return positions[:count]


def create_initial_state(
    config: ModelConfig,
    rng: np.random.Generator,
) -> Dict[str, np.ndarray]:
    world_patch_count = config.world_size * config.world_size
    if config.individual_initial_layout == "grid":
        individual_positions = _grid_initial_positions(
            config.number_of_individuals,
            config.world_size,
            config.individual_grid_columns,
        )
        if config.individuals_move:
            patch_lookup = None
        else:
            patch_lookup = np.full((config.world_size, config.world_size), -1, dtype=np.int32)
            individual_x = np.rint(individual_positions[:, 0]).astype(int)
            individual_y = np.rint(individual_positions[:, 1]).astype(int)
            patch_lookup[individual_x, individual_y] = np.arange(
                config.number_of_individuals,
                dtype=np.int32,
            )
    elif config.individuals_move:
        individual_positions = rng.uniform(
            0.0,
            config.world_size,
            size=(config.number_of_individuals, 2),
        )
        patch_lookup = None
    else:
        individual_cells = rng.choice(
            world_patch_count,
            size=config.number_of_individuals,
            replace=False,
        )
        individual_x = individual_cells % config.world_size
        individual_y = individual_cells // config.world_size
        individual_positions = np.column_stack((individual_x, individual_y)).astype(float)
        patch_lookup = np.full((config.world_size, config.world_size), -1, dtype=np.int32)
        patch_lookup[individual_x, individual_y] = np.arange(config.number_of_individuals, dtype=np.int32)

    if config.blinking_events:
        event_positions = rng.uniform(
            0.0,
            config.world_size,
            size=(config.number_of_events, 2),
        )
        event_is_active = rng.random(config.number_of_events) < min(
            0.9,
            max(0.0, config.event_appearance_probability * 3.0),
        )
    else:
        event_cells = rng.choice(
            world_patch_count,
            size=config.number_of_events,
            replace=False,
        )
        event_x = (event_cells % config.world_size).astype(float)
        event_y = (event_cells // config.world_size).astype(float)
        event_positions = np.column_stack((event_x, event_y))
        event_is_active = np.ones(config.number_of_events, dtype=bool)

    talents = sample_truncated_normal(
        rng,
        config.mean_talent,
        config.stdev_talent,
        config.number_of_individuals,
    )
    event_is_lucky = rng.random(config.number_of_events) < config.lucky_event_share
    individual_headings = rng.uniform(0.0, 2.0 * np.pi, config.number_of_individuals)
    event_is_alive = np.ones(config.number_of_events, dtype=bool)

    return {
        "individual_positions": individual_positions,
        "individual_headings": individual_headings,
        "event_positions": event_positions,
        "patch_lookup": patch_lookup,
        "talents": talents.astype(float),
        "event_is_lucky": event_is_lucky,
        "event_is_active": event_is_active,
        "event_is_alive": event_is_alive,
    }


def _select_top_indices(
    successes: np.ndarray,
    count: int,
    rng: np.random.Generator,
) -> np.ndarray:
    shuffled = rng.permutation(successes.shape[0])
    shuffled_successes = successes[shuffled]
    order = np.argsort(-shuffled_successes, kind="stable")
    return shuffled[order[:count]]


def _grant_fixed_total(
    successes: np.ndarray,
    rng: np.random.Generator,
    strategy: FundingStrategy,
) -> np.ndarray:
    count = int(round(successes.shape[0] * strategy.recipient_share))
    count = max(1, min(successes.shape[0], count))
    grants = np.zeros_like(successes, dtype=float)

    if strategy.kind == "all_equal":
        grants[:] = strategy.fixed_total_per_round / successes.shape[0]
        return grants

    if strategy.kind == "random":
        selected = rng.choice(successes.shape[0], size=count, replace=False)
        grants[selected] = strategy.fixed_total_per_round / count
        return grants

    if strategy.kind == "best":
        selected = _select_top_indices(successes, count, rng)
        grants[selected] = strategy.fixed_total_per_round / count
        return grants

    if strategy.kind == "mixed":
        selected = _select_top_indices(successes, count, rng)
        grants[selected] += (
            strategy.fixed_total_per_round * strategy.best_share_in_mixed_pool / count
        )
        remaining = np.setdiff1d(np.arange(successes.shape[0]), selected, assume_unique=False)
        grants[remaining] += (
            strategy.fixed_total_per_round * (1.0 - strategy.best_share_in_mixed_pool)
            / remaining.shape[0]
        )
        return grants

    raise ValueError(f"Unsupported funding kind: {strategy.kind}")


def apply_funding(
    successes: np.ndarray,
    rng: np.random.Generator,
    strategy: FundingStrategy,
) -> np.ndarray:
    if strategy.fixed_total_per_round is not None:
        return _grant_fixed_total(successes, rng, strategy)

    grants = np.zeros_like(successes, dtype=float)
    individual_count = successes.shape[0]

    if strategy.kind == "all_equal":
        grants[:] = strategy.amount_per_recipient
        return grants

    selected_count = int(round(individual_count * strategy.recipient_share))
    selected_count = max(1, min(individual_count, selected_count))

    if strategy.kind == "random":
        selected = rng.choice(individual_count, size=selected_count, replace=False)
        grants[selected] = strategy.amount_per_recipient
        return grants

    if strategy.kind == "best":
        selected = _select_top_indices(successes, selected_count, rng)
        grants[selected] = strategy.amount_per_recipient
        return grants

    if strategy.kind == "mixed":
        selected = _select_top_indices(successes, selected_count, rng)
        grants[selected] = strategy.amount_per_recipient
        others = np.setdiff1d(np.arange(individual_count), selected, assume_unique=False)
        grants[others] = strategy.others_amount_per_recipient
        return grants

    raise ValueError(f"Unsupported funding kind: {strategy.kind}")


def default_funding_strategies() -> List[FundingStrategy]:
    return [
        FundingStrategy(name="NO FUNDING", kind="none"),
        FundingStrategy(name="ALL EQUAL 1u", kind="all_equal", amount_per_recipient=1.0),
        FundingStrategy(name="ALL EQUAL 2u", kind="all_equal", amount_per_recipient=2.0),
        FundingStrategy(name="ALL EQUAL 5u", kind="all_equal", amount_per_recipient=5.0),
        FundingStrategy(name="10% RANDOM 5u", kind="random", recipient_share=0.10, amount_per_recipient=5.0),
        FundingStrategy(name="25% RANDOM 5u", kind="random", recipient_share=0.25, amount_per_recipient=5.0),
        FundingStrategy(name="50% RANDOM 5u", kind="random", recipient_share=0.50, amount_per_recipient=5.0),
        FundingStrategy(name="25% RANDOM 20u", kind="random", recipient_share=0.25, amount_per_recipient=20.0),
        FundingStrategy(name="50% BEST 5u", kind="best", recipient_share=0.50, amount_per_recipient=5.0),
        FundingStrategy(name="25% BEST 5u", kind="best", recipient_share=0.25, amount_per_recipient=5.0),
        FundingStrategy(name="25% BEST 10u", kind="best", recipient_share=0.25, amount_per_recipient=10.0),
        FundingStrategy(name="25% BEST 15u", kind="best", recipient_share=0.25, amount_per_recipient=15.0),
        FundingStrategy(name="25% BEST 20u", kind="best", recipient_share=0.25, amount_per_recipient=20.0),
        FundingStrategy(name="10% BEST 5u", kind="best", recipient_share=0.10, amount_per_recipient=5.0),
        FundingStrategy(name="10% BEST 10u", kind="best", recipient_share=0.10, amount_per_recipient=10.0),
        FundingStrategy(name="10% BEST 20u", kind="best", recipient_share=0.10, amount_per_recipient=20.0),
        FundingStrategy(
            name="25% BEST 5u, OTHERS 1u",
            kind="mixed",
            recipient_share=0.25,
            amount_per_recipient=5.0,
            others_amount_per_recipient=1.0,
        ),
        FundingStrategy(
            name="25% BEST 10u, OTHERS 1u",
            kind="mixed",
            recipient_share=0.25,
            amount_per_recipient=10.0,
            others_amount_per_recipient=1.0,
        ),
        FundingStrategy(
            name="25% BEST 10u, OTHERS 5u",
            kind="mixed",
            recipient_share=0.25,
            amount_per_recipient=10.0,
            others_amount_per_recipient=5.0,
        ),
    ]


def fixed_total_funding_strategies(total_per_round: float = 10000.0) -> List[FundingStrategy]:
    return [
        FundingStrategy(name="NO FUNDING", kind="none"),
        FundingStrategy(
            name="ALL EQUAL",
            kind="all_equal",
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="50% RANDOM",
            kind="random",
            recipient_share=0.50,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="25% RANDOM",
            kind="random",
            recipient_share=0.25,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="10% RANDOM",
            kind="random",
            recipient_share=0.10,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="50% BEST",
            kind="best",
            recipient_share=0.50,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="25% BEST",
            kind="best",
            recipient_share=0.25,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="10% BEST",
            kind="best",
            recipient_share=0.10,
            fixed_total_per_round=total_per_round,
        ),
        FundingStrategy(
            name="HALF 25% BEST, HALF TO OTHERS",
            kind="mixed",
            recipient_share=0.25,
            fixed_total_per_round=total_per_round,
            best_share_in_mixed_pool=0.5,
        ),
    ]


def _find_contacts_general(
    individual_positions: np.ndarray,
    event_positions: np.ndarray,
    config: ModelConfig,
) -> List[List[int]]:
    dx = _torus_delta(
        event_positions[:, None, 0],
        individual_positions[None, :, 0],
        config.world_size,
    )
    dy = _torus_delta(
        event_positions[:, None, 1],
        individual_positions[None, :, 1],
        config.world_size,
    )
    close_mask = (dx * dx + dy * dy) <= (config.interaction_radius ** 2)
    contacts: List[List[int]] = [[] for _ in range(individual_positions.shape[0])]
    event_indices, individual_indices = np.nonzero(close_mask)
    for event_index, individual_index in zip(event_indices.tolist(), individual_indices.tolist()):
        contacts[individual_index].append(event_index)
    return contacts


def _find_consumable_contacts(
    individual_positions: np.ndarray,
    event_positions: np.ndarray,
    active_event_indices: np.ndarray,
    config: ModelConfig,
    rng: np.random.Generator,
) -> List[tuple[int, int]]:
    if active_event_indices.size == 0:
        return []

    active_positions = event_positions[active_event_indices]
    dx = _torus_delta(
        active_positions[:, None, 0],
        individual_positions[None, :, 0],
        config.world_size,
    )
    dy = _torus_delta(
        active_positions[:, None, 1],
        individual_positions[None, :, 1],
        config.world_size,
    )
    distance_sq = dx * dx + dy * dy
    close_mask = distance_sq <= (config.interaction_radius ** 2)
    event_slots, individual_indices = np.nonzero(close_mask)
    if event_slots.size == 0:
        return []

    actual_event_indices = active_event_indices[event_slots]
    pair_distances = distance_sq[event_slots, individual_indices]
    tie_break = rng.random(pair_distances.shape[0])
    order = np.lexsort((tie_break, pair_distances))

    event_claimed = np.zeros(config.number_of_events, dtype=bool)
    pairs: List[tuple[int, int]] = []

    for pair_index in order.tolist():
        event_index = int(actual_event_indices[pair_index])
        individual_index = int(individual_indices[pair_index])
        if event_claimed[event_index]:
            continue
        event_claimed[event_index] = True
        pairs.append((individual_index, event_index))

    return pairs


def _update_blinking_events(
    event_positions: np.ndarray,
    event_is_active: np.ndarray,
    event_is_alive: np.ndarray,
    config: ModelConfig,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    alive_active = event_is_alive & event_is_active
    alive_inactive = event_is_alive & ~event_is_active

    if np.any(alive_active):
        deactivate_mask = rng.random(alive_active.sum()) < config.event_disappearance_probability
        event_is_active[np.flatnonzero(alive_active)[deactivate_mask]] = False

    if np.any(alive_inactive):
        activate_mask = rng.random(alive_inactive.sum()) < config.event_appearance_probability
        activate_indices = np.flatnonzero(alive_inactive)[activate_mask]
        if activate_indices.size:
            event_is_active[activate_indices] = True
            event_positions[activate_indices] = rng.uniform(
                0.0,
                config.world_size,
                size=(activate_indices.size, 2),
            )

    return event_positions, event_is_active


def _find_contacts_fixed_individuals(
    patch_lookup: np.ndarray,
    individual_positions: np.ndarray,
    event_positions: np.ndarray,
    config: ModelConfig,
) -> List[List[int]]:
    rounded = np.rint(event_positions).astype(int)
    neighbor_offsets = np.array(
        [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)],
        dtype=np.int16,
    )
    candidate_coords = rounded[:, None, :] + neighbor_offsets[None, :, :]
    candidate_coords = np.mod(candidate_coords, config.world_size)
    candidate_ids = patch_lookup[candidate_coords[:, :, 0], candidate_coords[:, :, 1]]
    valid_candidates = candidate_ids >= 0

    contacts: List[List[int]] = [[] for _ in range(individual_positions.shape[0])]
    event_indices, slot_indices = np.nonzero(valid_candidates)
    if not event_indices.size:
        return contacts

    candidate_indices = candidate_ids[event_indices, slot_indices]
    candidate_positions = individual_positions[candidate_indices]
    dx = _torus_delta(event_positions[event_indices, 0], candidate_positions[:, 0], config.world_size)
    dy = _torus_delta(event_positions[event_indices, 1], candidate_positions[:, 1], config.world_size)
    close_mask = (dx * dx + dy * dy) <= (config.interaction_radius ** 2)
    for event_index, individual_index in zip(event_indices[close_mask], candidate_indices[close_mask]):
        contacts[int(individual_index)].append(int(event_index))
    return contacts


def simulate_once(
    config: ModelConfig,
    rng: np.random.Generator,
    funding_strategy: Optional[FundingStrategy] = None,
    record_world: bool = False,
    record_histories: bool = False,
) -> Dict[str, object]:
    initial_state = create_initial_state(config, rng)
    individual_positions = initial_state["individual_positions"]
    individual_headings = initial_state["individual_headings"].copy()
    event_positions = initial_state["event_positions"].copy()
    patch_lookup = initial_state["patch_lookup"]
    talents = initial_state["talents"]
    event_is_lucky = initial_state["event_is_lucky"]
    event_is_active = initial_state["event_is_active"].copy()
    event_is_alive = initial_state["event_is_alive"].copy()

    successes = np.full(config.number_of_individuals, config.initial_success, dtype=float)
    lucky_counts = np.zeros(config.number_of_individuals, dtype=np.int32)
    unlucky_counts = np.zeros(config.number_of_individuals, dtype=np.int32)

    success_history = None
    if record_histories:
        success_history = np.empty((config.simulation_steps + 1, config.number_of_individuals), dtype=float)
        success_history[0] = successes

    event_log: List[List[Dict[str, int]]] = []
    world_frames: List[Dict[str, object]] = []
    if record_world:
        world_frames.append(
            {
                "step": 0,
                "events": event_positions[event_is_alive & event_is_active].tolist(),
                "individuals": individual_positions.tolist(),
                "event_is_lucky": event_is_lucky[event_is_alive & event_is_active].astype(bool).tolist(),
                "event_active_count": int(np.sum(event_is_alive & event_is_active)),
                "event_alive_count": int(np.sum(event_is_alive)),
            }
        )

    time_event_log = np.zeros((config.simulation_steps, config.number_of_individuals), dtype=np.int8)

    for step in range(1, config.simulation_steps + 1):
        if config.individuals_move:
            individual_positions, individual_headings = _move_individuals_with_normal_motion(
                individual_positions,
                individual_headings,
                rng,
                config.individual_movement_distance,
                config.individual_speed_stdev,
                config.individual_direction_stdev,
                config.world_size,
            )

        if config.blinking_events:
            event_positions, event_is_active = _update_blinking_events(
                event_positions,
                event_is_active,
                event_is_alive,
                config,
                rng,
            )
            contact_pairs = _find_consumable_contacts(
                individual_positions,
                event_positions,
                np.flatnonzero(event_is_alive & event_is_active),
                config,
                rng,
            )
        else:
            event_positions = _move_events(
                event_positions,
                event_is_lucky,
                config,
                rng,
            )
            if config.individuals_move:
                event_contacts = _find_contacts_general(
                    individual_positions,
                    event_positions,
                    config,
                )
            else:
                event_contacts = _find_contacts_fixed_individuals(
                    patch_lookup,
                    individual_positions,
                    event_positions,
                    config,
                )
            contact_pairs = []
            for individual_index, contacts in enumerate(event_contacts):
                if not contacts:
                    continue
                chosen_event = contacts[int(rng.integers(0, len(contacts)))]
                contact_pairs.append((individual_index, chosen_event))

        for individual_index, chosen_event in contact_pairs:
            if event_is_lucky[chosen_event]:
                lucky_counts[individual_index] += 1
                time_event_log[step - 1, individual_index] = 1
                if rng.random() < talents[individual_index]:
                    successes[individual_index] *= 2.0
            else:
                unlucky_counts[individual_index] += 1
                time_event_log[step - 1, individual_index] = -1
                successes[individual_index] /= 2.0

            if config.blinking_events:
                event_is_active[chosen_event] = False
                event_is_alive[chosen_event] = False

        if funding_strategy is not None and funding_strategy.kind != "none":
            if step % config.funding_interval_steps == 0:
                successes += apply_funding(successes, rng, funding_strategy)

        if record_histories:
            success_history[step] = successes
        if record_world:
            world_frames.append(
                {
                    "step": step,
                    "events": event_positions[event_is_alive & event_is_active].tolist(),
                    "individuals": individual_positions.tolist(),
                    "event_is_lucky": event_is_lucky[event_is_alive & event_is_active].astype(bool).tolist(),
                    "event_active_count": int(np.sum(event_is_alive & event_is_active)),
                    "event_alive_count": int(np.sum(event_is_alive)),
                }
            )
        event_log.append(
            [
                {
                    "individual": individual_index,
                    "event": event_index,
                    "lucky": int(event_is_lucky[event_index]),
                }
                for individual_index, event_index in contact_pairs
            ]
        )

    return {
        "talents": talents,
        "successes": successes,
        "lucky_counts": lucky_counts,
        "unlucky_counts": unlucky_counts,
        "individual_positions": individual_positions,
        "event_positions": event_positions,
        "event_is_lucky": event_is_lucky,
        "event_is_active": event_is_active,
        "event_is_alive": event_is_alive,
        "success_history": success_history,
        "time_event_log": time_event_log,
        "world_frames": world_frames,
        "event_log": event_log,
    }
