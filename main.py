"""A deterministic capacity-pricing bidder for a small sealed-bid arena.

The policy treats unused capacity as a resource with changing value. Early
rounds reserve room for future jobs; the final rounds turn remaining room into
an invitation to bid more assertively. Nothing here consults a clock, global
random state, or iteration order from a mapping.
"""

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Sequence, Tuple


COST_PER_UNIT = 3
START_CAPACITY = 24
ORDER_COUNT = 30


def _field(source, names, default=None):
    """Return the first present field from a mapping-like or object input."""
    for name in names:
        if isinstance(source, dict) and name in source:
            return source[name]
        if hasattr(source, name):
            return getattr(source, name)
    return default


def _clean_size(value):
    """Normalize an order size to the arena's documented integral range."""
    try:
        amount = int(value)
    except (TypeError, ValueError):
        return None
    if amount != value or amount < 1 or amount > 5:
        return None
    return amount


@dataclass(frozen=True)
class OrderView:
    """The small amount of public information needed to price a job."""

    size: int
    ceiling: int
    index: int
    orders_left: int
    capacity: int
    total_orders: int = ORDER_COUNT


class Strategy:
    """Stateful wrapper whose decision is reproducible for every input.

    A fresh instance is normally used for one seat in one match. The strategy
    also accepts a direct order description so it can be exercised outside the
    game runner without needing a special adapter.
    """

    def __init__(self, capacity=START_CAPACITY):
        self.capacity = int(capacity)
        self.initial_capacity = int(capacity)
        self.turns_seen = 0

    def _view(self, state):
        """Build a normalized view from common arena state field names."""
        size = _field(state, ("size", "order_size", "units"))
        ceiling = _field(state, ("ceiling", "price_ceiling", "max_bid"))
        index = _field(state, ("index", "order_index", "round"), self.turns_seen)
        orders_left = _field(state, ("orders_left", "remaining_orders"))
        capacity = _field(state, ("capacity", "remaining_capacity"), self.capacity)
        total = _field(state, ("total_orders",), ORDER_COUNT)

        size = _clean_size(size)
        try:
            ceiling = int(ceiling)
            index = max(0, int(index))
            capacity = max(0, int(capacity))
            total = max(1, int(total))
        except (TypeError, ValueError):
            return None
        if orders_left is None:
            orders_left = max(1, total - index)
        else:
            try:
                orders_left = max(1, int(orders_left))
            except (TypeError, ValueError):
                return None
        if size is None:
            return None
        return OrderView(size, ceiling, index, orders_left, capacity, total)

    def bid(self, state):
        """Choose a legal price, or pass when this job is a poor fit."""
        view = self._view(state)
        self.turns_seen += 1
        if view is None:
            return None
        if view.size > view.capacity or view.ceiling <= COST_PER_UNIT:
            return None

        margin = self._margin(view)
        if margin < 0:
            return None
        offer = COST_PER_UNIT + margin
        if offer > view.ceiling:
            offer = view.ceiling
        if offer <= COST_PER_UNIT or offer > view.ceiling:
            return None
        return offer

    def _margin(self, view):
        """Price a unit of capacity using scarcity and time remaining.

        The estimated future demand uses a stable midpoint for the known size
        range. When current capacity exceeds likely remaining demand, the
        discount increases toward the finish. When capacity is tight, each
        unit becomes more valuable and the offer approaches the ceiling.
        """
        future_average = 3.0
        expected_demand = max(0.0, (view.orders_left - 1) * future_average)
        available_after = max(0, view.capacity - view.size)
        if expected_demand <= 0:
            scarcity = 1.0
        else:
            scarcity = max(0.0, min(1.0, expected_demand / max(1, available_after)))

        ceiling_room = max(0, view.ceiling - COST_PER_UNIT)
        ceiling_pressure = ceiling_room / 25.0
        base = 1 + int(ceiling_pressure * 5)
        scarcity_bonus = int(scarcity * 8)

        # In the closing rounds, favor filling otherwise stranded room.
        late_fraction = max(0.0, min(1.0, 1.0 - (view.orders_left - 1) / 8.0))
        surplus = max(0.0, available_after - expected_demand)
        waste_discount = int(min(5.0, surplus / max(1, view.orders_left)) * late_fraction)
        endgame_push = int(late_fraction * (2 + min(4, view.capacity // 5)))

        return max(0, min(ceiling_room, base + scarcity_bonus + endgame_push - waste_discount))

    def __call__(self, state):
        """Allow the instance itself to be used as a bid callback."""
        return self.bid(state)


def bid(state):
    """Arena entry point: price the supplied state with a new policy object."""
    return Strategy().bid(state)


def _order_state(size, ceiling, index, remaining, capacity):
    """Create the plain, explicit input shape used by local match examples."""
    return {
        "size": size,
        "ceiling": ceiling,
        "index": index,
        "orders_left": remaining,
        "capacity": capacity,
        "total_orders": ORDER_COUNT,
    }


class Marge:
    """Reference bidder that prefers comfortable margins on smaller jobs."""

    def bid(self, state):
        size = _clean_size(_field(state, ("size", "order_size", "units")))
        ceiling = _field(state, ("ceiling", "price_ceiling", "max_bid"), 0)
        capacity = _field(state, ("capacity", "remaining_capacity"), START_CAPACITY)
        if size is None:
            return None
        try:
            ceiling, capacity = int(ceiling), int(capacity)
        except (TypeError, ValueError):
            return None
        if size > capacity or ceiling <= COST_PER_UNIT:
            return None
        desired = COST_PER_UNIT + 4 + (2 if size <= 2 else 0)
        return min(ceiling, desired) if ceiling >= COST_PER_UNIT + 1 else None


class Taktik:
    """Reference bidder that saves room until a deadline becomes visible."""

    def bid(self, state):
        size = _clean_size(_field(state, ("size", "order_size", "units")))
        ceiling = _field(state, ("ceiling", "price_ceiling", "max_bid"), 0)
        index = _field(state, ("index", "order_index", "round"), 0)
        capacity = _field(state, ("capacity", "remaining_capacity"), START_CAPACITY)
        try:
            ceiling, index, capacity = int(ceiling), int(index), int(capacity)
        except (TypeError, ValueError):
            return None
        if size is None or size > capacity or ceiling <= COST_PER_UNIT:
            return None
        urgency = max(0, min(10, index // 3))
        return min(ceiling, COST_PER_UNIT + 2 + urgency)


class FixedRandom:
    """A tiny private linear generator for repeatable example behavior."""

    def __init__(self, seed=1):
        self.state = int(seed) & 0x7FFFFFFF

    def _next(self):
        self.state = (1103515245 * self.state + 12345) & 0x7FFFFFFF
        return self.state

    def bid(self, state):
        size = _clean_size(_field(state, ("size", "order_size", "units")))
        ceiling = _field(state, ("ceiling", "price_ceiling", "max_bid"), 0)
        capacity = _field(state, ("capacity", "remaining_capacity"), START_CAPACITY)
        try:
            ceiling, capacity = int(ceiling), int(capacity)
        except (TypeError, ValueError):
            return None
        if size is None or size > capacity or ceiling <= COST_PER_UNIT:
            return None
        room = ceiling - COST_PER_UNIT
        return COST_PER_UNIT + 1 + self._next() % room


ZufallFix = FixedRandom
Zufall_fix = FixedRandom


def _call_bidder(opponent, state):
    """Call either a policy object or a simple function in the same way."""
    if hasattr(opponent, "bid"):
        return opponent.bid(state)
    return opponent(state)


def simulate(orders, opponent, seat=0, capacity=START_CAPACITY):
    """Run a compact two-seat auction and report wins plus leftover capacity.

    Each order is a ``(size, ceiling)`` pair. The supplied opponent plays one
    seat and this strategy plays the other. Lowest legal price wins; equal
    prices go to seat zero. Swapping the seat parameter therefore exposes the
    exact tie-priority effect without changing any auction rules.
    """
    own_capacity = int(capacity)
    other_capacity = int(capacity)
    policy = Strategy(own_capacity)
    # Keep a caller's seeded reference unchanged so replaying a match starts
    # from precisely the same private generator state each time.
    active_opponent = FixedRandom(opponent.state) if isinstance(opponent, FixedRandom) else opponent
    other_wins = 0
    own_wins = 0
    for index, (size, ceiling) in enumerate(orders):
        state0 = _order_state(size, ceiling, index, len(orders) - index, own_capacity)
        state1 = _order_state(size, ceiling, index, len(orders) - index, other_capacity)
        if seat == 0:
            own_state, other_state = state0, state1
        else:
            own_state, other_state = state1, state0
        own_offer = policy.bid(own_state)
        other_offer = _call_bidder(active_opponent, other_state)
        own_valid = _valid_offer(own_offer, size, ceiling, own_capacity)
        other_valid = _valid_offer(other_offer, size, ceiling, other_capacity)
        if own_valid and (not other_valid or own_offer < other_offer or (own_offer == other_offer and seat == 0)):
            own_capacity -= size
            own_wins += 1
        elif other_valid:
            other_capacity -= size
            other_wins += 1
    return {
        "wins": own_wins,
        "opponent_wins": other_wins,
        "capacity_left": own_capacity,
        "opponent_capacity_left": other_capacity,
    }


def _valid_offer(offer, size, ceiling, capacity):
    """Check the auction's full legality rule, including an explicit pass."""
    if offer is None:
        return False
    return isinstance(offer, int) and COST_PER_UNIT < offer <= ceiling and size <= capacity


def _fixed_orders(seed):
    """Generate the same bounded order list from a private local generator."""
    source = FixedRandom(seed)
    orders = []
    for _ in range(ORDER_COUNT):
        size = 1 + source._next() % 5
        ceiling = 8 + source._next() % 21
        orders.append((size, ceiling))
    return tuple(orders)


def _self_test():
    """Check repeatability and offer legality over a small fixed tournament."""
    opponents = (Marge(), Taktik(), FixedRandom(73))
    wins = 0
    matches = 0
    for seed in range(20):
        orders = _fixed_orders(seed + 101)
        for opponent_index, opponent in enumerate(opponents):
            left = simulate(orders, opponent, seat=seed % 2)
            repeat = simulate(orders, opponent, seat=seed % 2)
            assert left == repeat
            capacity = START_CAPACITY
            strategy = Strategy()
            for index, (size, ceiling) in enumerate(orders):
                state = _order_state(size, ceiling, index, ORDER_COUNT - index, capacity)
                first = strategy.bid(state)
                second = Strategy().bid(state)
                assert first == second
                assert first is None or _valid_offer(first, size, ceiling, capacity)
                reference_offer = _call_bidder(opponents[opponent_index], state)
                assert reference_offer is None or _valid_offer(reference_offer, size, ceiling, capacity)
                if first is not None:
                    capacity -= size
            wins += int(left["wins"] > left["opponent_wins"])
            matches += 1
    print("Self-test passed: deterministic bids; win rate {:.1%} over {} matches.".format(wins / matches, matches))


if __name__ == "__main__":
    _self_test()

