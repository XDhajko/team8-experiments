import numpy as np
import pytest

from model.params import Estimate
from model.simulate import Settings, break_even, make_histories, simulate, stack_estimates


def estimate(success=(1, 1, 1)):
    return stack_estimates([Estimate(
        base=np.full(10, 1000),
        excess=np.array([0, 300, 500, 700, 300, 500, 0, 300, 700, 500]),
        initial=np.array([600, 800, 400]),
        late=np.array([900, 1100, 600]),
        success=np.asarray(success),
        breakage=np.ones(3),
        events=np.ones(3),
        clean_events=np.zeros(3),
        opportunities=np.array([3, 3, 2]),
        clean_opportunities=np.array([3, 3, 2]),
    )])


@pytest.mark.parametrize(("policy", "expected", "breakages", "security"), [
    ("P0", [2300, 5500, 8300, 10600, 13800], 8, 1),
    ("P1", [3100, 6500, 9000, 11000, 13000], 2, 0),
    ("P2", [2600, 5500, 8400, 10400, 12400], 1, 0),
    ("P3", [2700, 5900, 8800, 10800, 12800], 2, 0),
    ("P4", [2600, 5800, 8700, 10700, 13400], 3, 0),
])
def test_exact_release_accounting(policy, expected, breakages, security):
    histories = make_histories(np.random.default_rng(42), (1, 3))
    result = simulate(estimate(), histories, policy)
    np.testing.assert_array_equal(result.cumulative, [[expected] * 3])
    np.testing.assert_array_equal(result.breakages, [[breakages] * 3])
    np.testing.assert_array_equal(result.security, [[security] * 3])


def test_failed_repayment_keeps_debt_and_costs_retry_in_free_slot():
    histories = make_histories(np.random.default_rng(15), (1, 1))
    histories.repayment_uniform[0, 0, :, 0] = [0.9, 0.1, 0.9, 0.9, 0.9]
    params = estimate((0.5, 1, 1))
    result = simulate(params, histories, "P4")
    np.testing.assert_array_equal(result.cumulative[0, 0], [2900, 6800, 9700, 11700, 14400])
    # A failed attempt uses capacity, so D2 cannot be repaid here.
    budget = simulate(params, histories, "P4", Settings(budget=2))
    np.testing.assert_array_equal(budget.cumulative[0, 0], [2900, 6800, 9300, 11300, 14500])
    assert budget.security.item() == 1


def test_principal_extension_and_sustained_break_even():
    histories = make_histories(np.random.default_rng(83), (1, 1), [0, 1, 0, 0])
    held = simulate(estimate((0, 1, 1)), histories, "P4").cumulative
    extended = simulate(estimate((0, 1, 1)), histories, "P4",
                        Settings(extend_principal=True)).cumulative
    np.testing.assert_array_equal(extended - held, [[[0, 0, 0, 300, 800]]])
    assert break_even(np.array([2, 2, 4, 6, 8]), [1, 3, 5, 5, 7]) == 4
    assert break_even(np.arange(5), np.arange(5)) == float("inf")
