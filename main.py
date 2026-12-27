"""Deterministic bidding strategy and small local arena simulator."""

from dataclasses import dataclass
from typing import Callable, Optional, Sequence


COST = 3
START_CAPACITY = 24
ORDER_COUNT = 30


def _get(state, name, default=None):
    if isinstance(state, dict):
        return state.get(name, default)
    return getattr(state, name, default)


class Strategy:
    """A deterministic scarcity-pricing bidder."""

    def bid(self, state) -> Optional[int]:
        remaining = int(_get(state, "capacity", _get(state, "remaining_capacity",
                                                       _get(state, "capacity_left", 0))))
        size = int(_get(state, "size", _get(state, "order_size",
                                            _get(state, "current_order_size", 0))))
        ceiling = int(_get(state, "ceiling", _get(state, "price_ceiling", 0)))
        orders_left = max(1, int(_get(state, "orders_left",
                                      _get(state, "remaining_orders", ORDER_COUNT))))
        avg_size = float(_get(state, "average_future_size", 3.0))
        if size < 1 or size > remaining or ceiling <= COST:
            return None
        scarcity = (orders_left * avg_size - remaining) / max(1.0, orders_left * avg_size)
        scarcity = min(1.0, max(0.0, scarcity))
        margin = int(round(1 + 7 * scarcity + max(0, ceiling - 18) // 3))
        if orders_left <= 3:
            # The last available opportunities should use capacity that cannot
            # be carried forward, while retaining enough room for later orders.
            unavoidable_surplus = max(0, remaining - (orders_left - 1) * 5)
            margin += (unavoidable_surplus + orders_left - 1) // orders_left
        elif remaining > orders_left * avg_size:
            margin -= min(3, int((remaining - orders_left * avg_size) / max(1, orders_left)))
        if margin < 0:
            return None
        return min(ceiling, COST + max(1, margin))


def bid(state) -> Optional[int]:
    """Arena entry point. Returns a valid integer bid or passes with None."""
    return Strategy().bid(state)


def simulate(orders: Sequence[tuple], opponent: Callable, strategy: Callable = bid,
            strategy_seat: int = 0) -> bool:
    """Play a sequence of (size, ceiling) orders; return whether our seat wins."""
    capacities = [START_CAPACITY, START_CAPACITY]
    wins = [0, 0]
    for index, (size, ceiling) in enumerate(orders):
        left = len(orders) - index
        seats = [strategy, opponent] if strategy_seat == 0 else [opponent, strategy]
        bids = []
        for seat, fn in enumerate(seats):
            state = {"capacity": capacities[seat], "size": size, "ceiling": ceiling,
                     "orders_left": left, "average_future_size": 3.0}
            offer = fn(state)
            bids.append(offer if isinstance(offer, int) and not isinstance(offer, bool)
                        and COST < offer <= ceiling and size <= capacities[seat] else None)
        eligible = [s for s, offer in enumerate(bids) if offer is not None]
        if eligible:
            winner = min(eligible, key=lambda s: (bids[s], s))
            capacities[winner] -= size
            wins[winner] += 1
    return wins[0] > wins[1]


def marge(state):
    if state["size"] > state["capacity"] or state["ceiling"] <= COST:
        return None
    return min(state["ceiling"], COST + 2)


def taktik(state):
    if state["size"] > state["capacity"] or state["ceiling"] <= COST:
        return None
    room = state["capacity"] - state["size"]
    return min(state["ceiling"], COST + (7 if room < 5 else 3))


def zufall_fix(state):
    """Seeded reference bidder; derives its pseudo-random choice from state."""
    if state["size"] > state["capacity"] or state["ceiling"] <= COST:
        return None
    key = (state["capacity"] * 31 + state["size"] * 17 + state["ceiling"] * 13
           + state["orders_left"] * 7)
    value = (key * 1103515245 + 12345) & 0x7fffffff
    return min(state["ceiling"], COST + 1 + value % max(1, state["ceiling"] - COST))


def _orders(seed):
    value = seed
    result = []
    for _ in range(ORDER_COUNT):
        value = (value * 1664525 + 1013904223) & 0xffffffff
        size = 1 + value % 5
        value = (value * 1664525 + 1013904223) & 0xffffffff
        ceiling = 8 + value % 21
        result.append((size, ceiling))
    return result


if __name__ == "__main__":
    assert bid({"capacity": 1, "size": 2, "ceiling": 20}) is None
    for fn in (marge, taktik, zufall_fix, bid):
        for state in ({"capacity": 24, "size": 2, "ceiling": 15, "orders_left": 20},
                      {"capacity": 1, "size": 5, "ceiling": 8, "orders_left": 1}):
            offer = fn(state)
            assert offer is None or (isinstance(offer, int) and not isinstance(offer, bool)
                                     and COST < offer <= state["ceiling"]
                                     and state["size"] <= state["capacity"])
    opponents = (marge, taktik, zufall_fix)
    total = 0
    played = 0
    for seed in range(20):
        orders = _orders(seed)
        opponent = opponents[seed % len(opponents)]
        first = simulate(orders, opponent, bid, seed % 2)
        second = simulate(orders, opponent, bid, seed % 2)
        assert first == second
        total += int(first)
        played += 1
    print("win rate: {}/{} ({:.0%})".format(total, played, total / played))
