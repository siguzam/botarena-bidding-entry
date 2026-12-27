[![Bounty](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Rank](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/rank.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Reward](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/reward.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)

# Deterministic BotArena Bidding Strategy

The strategy prices each order using capacity scarcity, the remaining orders, and the ceiling. It spends leftover capacity more aggressively in the final orders. It passes when the order is larger than remaining capacity, the ceiling is at or below the unit cost, or a computed margin would be negative. Every returned bid is capped at the ceiling.

Run the built-in deterministic self-test with:

```sh
python3 main.py
```

The strategy and simulator use no randomness or clock state, and the self-test checks repeatability across 20 fixed input seeds.
