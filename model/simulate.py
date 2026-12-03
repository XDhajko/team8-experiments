"""Simulate five releases of two features each, with repayment before features."""
from dataclasses import dataclass, fields
from pathlib import Path

import numpy as np
import yaml

from .params import CALIBRATED, TEMPLATES, TOUCH, Estimate

RELEASES = 5
FEATURES = 2
SCHEDULES = {
    "P0": {},
    "P1": {1: 1, 2: 0, 3: 2},
    "P2": {1: 0, 2: 2, 3: 1},
    "P3": {1: 2, 2: 0, 3: 1},
    "P4": {1: 0, 3: 1},
}
POOLS = tuple(np.flatnonzero(TOUCH == label) for label in range(4))


@dataclass(frozen=True)
class Settings:
    extend_principal: bool = False
    rule_of_three: bool = False
    multi_touch: bool = False
    arrangement: str = "random"
    budget: int | None = None
    residual_per_release: float = 0


@dataclass(frozen=True)
class Histories:
    # Each entry in debt_templates is a template index, or -1 for no touch.
    templates: np.ndarray
    debt_templates: np.ndarray
    repayment_uniform: np.ndarray
    breakage_uniform: np.ndarray


@dataclass(frozen=True)
class Result:
    cumulative: np.ndarray
    breakages: np.ndarray
    security: np.ndarray


def profiles():
    with Path(__file__).with_name("profiles.yaml").open(encoding="utf-8") as source:
        return yaml.safe_load(source)


def _template_indices(labels, uniforms):
    templates = np.empty(labels.shape, dtype=int)
    for label, pool in enumerate(POOLS):
        mask = labels == label
        templates[mask] = pool[(uniforms[mask] * len(pool)).astype(int)]
    return templates


def make_histories(rng, shape, shares=None, settings=Settings()):
    """Sample profiles, or use the frozen validation sequence when shares is None."""
    step_shape = (*shape, len(TEMPLATES))
    if shares is None:
        templates = np.broadcast_to(np.arange(len(TEMPLATES)), step_shape)
        labels = TOUCH[templates]
    else:
        labels = rng.choice(4, size=step_shape, p=shares)
        if settings.arrangement != "random":
            # Use a random group order per history so no debt is always early.
            ranks = np.argsort(rng.random((*shape, 4)), axis=-1)
            priority = np.take_along_axis(ranks, labels, axis=-1)
            if settings.arrangement == "dispersed":
                occurrence = np.sum(
                    (labels[..., :, None] == labels[..., None, :])
                    & np.tril(np.ones((len(TEMPLATES), len(TEMPLATES)), dtype=bool), -1),
                    axis=-1,
                )
                priority = 4 * occurrence + priority
            elif settings.arrangement != "clustered":
                raise ValueError(f"Unknown touch arrangement: {settings.arrangement}")
            labels = np.take_along_axis(labels, np.argsort(priority, axis=-1), axis=-1)
        templates = _template_indices(labels, rng.random(step_shape))
    debt_templates = np.where(labels[..., None] == np.arange(1, 4), templates[..., None], -1)
    if shares is not None and settings.multi_touch:
        # Draw one additional independent label for each touching CR.
        secondary = rng.choice(4, size=step_shape, p=shares)
        additional = (labels != 0) & (secondary != labels)
        extra = _template_indices(secondary, rng.random(step_shape))
        debt_templates = np.where(
            additional[..., None] & (secondary[..., None] == np.arange(1, 4)),
            extra[..., None], debt_templates,
        )
    return Histories(templates, debt_templates,
                     rng.random((*shape, RELEASES, 3)), rng.random((*step_shape, 3)))


def stack_estimates(estimates):
    return Estimate(**{
        field.name: np.stack([getattr(estimate, field.name) for estimate in estimates])
        for field in fields(Estimate)
    })


def simulate(estimate, histories, policy, settings=Settings(), *, zero_event_mask=None):
    """Evaluate every draw/history pair for a policy using pre-generated randomness."""
    shape = histories.templates.shape[:-1]
    draw = np.arange(shape[0])[:, None]
    paid = np.zeros((*shape, 3), dtype=bool)
    touches = np.zeros((*shape, 3), dtype=int)
    attempts = np.zeros(shape, dtype=int)
    scheduled = SCHEDULES[policy]
    priority = np.full(3, RELEASES + 1)
    for release, item in scheduled.items():
        priority[item] = release
    costs = np.zeros((*shape, RELEASES))
    breakages = np.zeros(shape, dtype=int)
    security = np.zeros(shape, dtype=int)
    breakage_rate = estimate.breakage
    if settings.rule_of_three:
        # Eligibility is fixed from the original observations by the caller.
        if zero_event_mask is None:
            zero_event_mask = estimate.events == 0
        breakage_rate = np.where(zero_event_mask,
                                 np.minimum(1, 3 / estimate.opportunities), breakage_rate)
    for release in range(1, RELEASES + 1):
        cost = costs[..., release - 1]
        cost += settings.residual_per_release
        if scheduled:
            eligible = (priority <= release) & ~paid
            # A scheduled repayment keeps its slot. Otherwise retry the oldest failure.
            order = np.where(eligible, np.where(priority == release, 0, priority), RELEASES + 1)
            item = order.argmin(axis=-1)
            attempt = eligible.any(axis=-1)
            if settings.budget is not None:
                attempt &= attempts < settings.budget
            count = np.take_along_axis(touches, item[..., None], axis=-1)[..., 0]
            if not settings.extend_principal:
                count = np.minimum(count, CALIBRATED[item])
            initial = estimate.initial[draw, item]
            increment = estimate.late[draw, item] - initial
            principal = np.maximum(0, initial + increment * count / CALIBRATED[item])
            cost += np.where(attempt, principal, 0)
            attempts += attempt
            uniform = np.take_along_axis(
                histories.repayment_uniform[..., release - 1, :], item[..., None], axis=-1
            )[..., 0]
            succeeded = attempt & (uniform < estimate.success[draw, item])
            paid |= succeeded[..., None] & (item[..., None] == np.arange(3))

        for step in range((release - 1) * FEATURES, release * FEATURES):
            template = histories.templates[..., step]
            debt = histories.debt_templates[..., step, :]
            active = (debt >= 0) & ~paid
            excess = estimate.excess[draw[..., None], np.maximum(debt, 0)]
            cost += estimate.base[draw, template] + np.where(active, excess, 0).sum(axis=-1)
            events = active & (histories.breakage_uniform[..., step, :] < breakage_rate[:, None, :])
            breakages += events.any(axis=-1)
            touches += active
            if step == len(TEMPLATES) - 1:
                security += ~paid[..., 1]
    return Result(costs.cumsum(axis=-1), breakages, security)


def break_even(p0, policy):
    """First release followed only by releases where P0 costs strictly more."""
    ahead = np.logical_and.accumulate((p0 > policy)[::-1])[::-1]
    return int(np.flatnonzero(ahead)[0] + 1) if ahead.any() else float("inf")


if __name__ == "__main__":
    from .report import main

    main()
