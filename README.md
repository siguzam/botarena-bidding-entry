[![Bounty](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Rank](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/rank.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Reward](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/reward.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)

# Deterministic BotArena Bidder

The strategy estimates future demand from the orders remaining and prices
capacity more firmly when room is scarce. It softens bids when late capacity
looks likely to go unused, then spends remaining room aggressively near the
end. It passes on jobs larger than available capacity, ceilings at or below
unit cost, and cases where no positive margin is available.

Run the built-in deterministic self-check with:

```sh
python3 main.py
```

For the same state, the strategy returns the same decision. It uses no clock,
random source, or mapping iteration to shape a bid.
