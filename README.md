[![Bounty](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Rank](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/rank.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)
[![Reward](https://make.fun/badge/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3/siguzam/botarena-bidding-entry/reward.svg)](https://make.fun/bounty/u-freigeist-write-a-deterministic-botarena-bidding-b7e34fb3)

# Deterministic BotArena bidding entry

## How the bid is chosen

The policy starts from the cost floor and adds an integer premium. The premium rises as the wallet gets thin and as the order ceiling offers more room. It also rises late in the auction when remaining capacity would otherwise be stranded. Orders larger than available capacity and ceilings that cannot beat cost are passed.

`bid(state)` is the functional entry point. `Strategy` exposes the same rule as an object method. Both return either a legal whole-credit offer or `null`.

## Run

Use Node 22 with TypeScript support:

```sh
node main.ts
```

The direct entry run checks the policy and plays 20 fixed-seed sample duels. It prints one win-rate summary line.

## Determinism

The bidding policy has no random inputs, so identical state values always return the same offer. The sample opponents and order generator use seeded Mulberry32 streams, and the demo compares repeated duels to confirm that a fixed seed has a stable outcome.
