/**
 * Deterministic sealed-bid policy for a small capacity auction.
 * All prices are integer credits and all randomness lives in the demo opponent.
 */

export type BidState = {
  order: number;
  size: number;
  ceiling: number;
  capacity: number;
  seat: number;
  remainingOrders?: number;
};

const START_CAPACITY = 24;
const UNIT_COST = 3;
const LAST_ORDER = 30;

function clamp(value: number, low: number, high: number): number {
  return Math.max(low, Math.min(high, value));
}

function validState(state: BidState): boolean {
  return Number.isInteger(state.order) &&
    Number.isInteger(state.size) &&
    Number.isInteger(state.ceiling) &&
    Number.isInteger(state.capacity) &&
    Number.isInteger(state.seat);
}

/** Pick a legal amount with a premium tied to scarcity and auction stage. */
export function bid(state: BidState): number | null {
  if (!validState(state)) return null;
  if (state.size < 1 || state.size > 5) return null;
  if (state.size > state.capacity) return null;
  if (state.ceiling <= UNIT_COST) return null;

  const order = clamp(state.order, 1, LAST_ORDER);
  const ordersLeft = clamp(
    state.remainingOrders ?? LAST_ORDER - order + 1,
    1,
    LAST_ORDER,
  );
  const capacityAfter = state.capacity - state.size;
  const scarcity = 1 - state.capacity / START_CAPACITY;
  const ceilingRoom = state.ceiling - UNIT_COST;
  const ceilingHeat = ceilingRoom / 25;
  const stage = (LAST_ORDER - order) / (LAST_ORDER - 1);

  // Early cash is useful; late unused capacity has no value at all.
  const expectedDemand = Math.min(ordersLeft * 2.15, 10);
  const slack = state.capacity - expectedDemand;
  const wastePressure = clamp(slack / 10, 0, 1);
  const lateFraction = clamp((order - 18) / 12, 0, 1);
  const strandedCapacity = clamp((state.capacity - ordersLeft * 1.5) / 8, 0, 1);
  const endgamePush = lateFraction * strandedCapacity;
  const roomToSpend = capacityAfter >= 0;

  let premium = 1.15 + 4.2 * scarcity + 2.0 * ceilingHeat;
  premium += 2.4 * wastePressure * stage;
  premium += endgamePush * (2.2 + 1.2 * scarcity);
  if (state.capacity <= 6) premium += 1.0;
  if (!roomToSpend) premium = 0;

  // Larger jobs merit a small increment, but should not exhaust the wallet.
  const sizeWeight = state.size >= 4 ? 0.55 : state.size >= 2 ? 0.25 : 0;
  const affordableTop = state.ceiling;
  const chosen = Math.floor(UNIT_COST + premium + sizeWeight);
  return clamp(chosen, UNIT_COST + 1, affordableTop);
}

export class Strategy {
  bid(state: BidState): number | null {
    return bid(state);
  }
}

export type Order = { size: number; ceiling: number };
export type Opponent = (state: BidState) => number | null;

/** A steady bidder that protects room for later orders. */
export const Marge: Opponent = (state) => {
  if (state.size > state.capacity || state.ceiling <= UNIT_COST) return null;
  const offer = UNIT_COST + 1 + Math.floor(state.ceiling * 0.18);
  return Math.min(state.ceiling, offer);
};

/** A tactical bidder that raises offers when its wallet gets tight. */
export const Taktik: Opponent = (state) => {
  if (state.size > state.capacity || state.ceiling <= UNIT_COST) return null;
  const spentShare = (START_CAPACITY - state.capacity) / START_CAPACITY;
  const offer = UNIT_COST + 2 + Math.floor(state.ceiling * (0.12 + spentShare * 0.18));
  return Math.min(state.ceiling, offer);
};

/** Mulberry32 gives reproducible pseudo-random values from a 32-bit seed. */
export function mulberry32(seed: number): () => number {
  let value = seed >>> 0;
  return () => {
    value += 0x6D2B79F5;
    let mixed = value;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

/** Create one seeded opponent closure; the same seed repeats every choice. */
export function ZufallFix(seed: number): Opponent {
  const random = mulberry32(seed);
  return (state) => {
    if (state.size > state.capacity || state.ceiling <= UNIT_COST) return null;
    const fraction = 0.12 + random() * 0.38;
    const amount = UNIT_COST + 1 + Math.floor(state.ceiling * fraction);
    return Math.min(state.ceiling, amount);
  };
}

export type DuelResult = {
  aScore: number;
  bScore: number;
  aCapacity: number;
  bCapacity: number;
  aWins: number;
  bWins: number;
  ties: number;
};

function makeOrders(seed: number): Order[] {
  const random = mulberry32(seed ^ 0xA5A5A5A5);
  return Array.from({ length: LAST_ORDER }, () => ({
    size: 1 + Math.floor(random() * 5),
    ceiling: 8 + Math.floor(random() * 21),
  }));
}

function legalOffer(value: number | null, state: BidState): number | null {
  if (value === null || !Number.isInteger(value)) return null;
  if (value <= UNIT_COST || value > state.ceiling || state.size > state.capacity) return null;
  return value;
}

/**
 * Run a full auction; seat assignment flips on alternating orders.
 * A seat numbered zero wins an equal offer, and only that winner pays in
 * capacity units. This keeps tie priority from quietly favoring one player.
 */
export function simulateDuel(
  orders: Order[],
  a: Opponent,
  b: Opponent,
): DuelResult {
  let aCapacity = START_CAPACITY;
  let bCapacity = START_CAPACITY;
  let aScore = 0;
  let bScore = 0;
  let aWins = 0;
  let bWins = 0;
  let ties = 0;

  for (let index = 0; index < orders.length; index += 1) {
    const item = orders[index];
    const aSeat = index % 2;
    const bSeat = 1 - aSeat;
    const remainingOrders = orders.length - index;
    const aState: BidState = {
      order: index + 1,
      size: item.size,
      ceiling: item.ceiling,
      capacity: aCapacity,
      seat: aSeat,
      remainingOrders,
    };
    const bState: BidState = { ...aState, capacity: bCapacity, seat: bSeat };
    const aOffer = legalOffer(a(aState), aState);
    const bOffer = legalOffer(b(bState), bState);

    if (aOffer === null && bOffer === null) continue;
    let winner: "a" | "b";
    if (aOffer === null) winner = "b";
    else if (bOffer === null) winner = "a";
    else if (aOffer < bOffer) winner = "a";
    else if (bOffer < aOffer) winner = "b";
    else {
      ties += 1;
      winner = aSeat < bSeat ? "a" : "b";
    }

    if (winner === "a") {
      aCapacity -= item.size;
      aScore += item.size;
      aWins += 1;
    } else {
      bCapacity -= item.size;
      bScore += item.size;
      bWins += 1;
    }
  }

  return { aScore, bScore, aCapacity, bCapacity, aWins, bWins, ties };
}

function assert(condition: boolean, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

function assertSame(left: unknown, right: unknown, message: string): void {
  assert(JSON.stringify(left) === JSON.stringify(right), message);
}

function checkPolicy(): void {
  const policy = new Strategy();
  for (let order = 1; order <= LAST_ORDER; order += 1) {
    for (let size = 1; size <= 5; size += 1) {
      for (let ceiling = 8; ceiling <= 28; ceiling += 1) {
        const state: BidState = {
          order,
          size,
          ceiling,
          capacity: (order * 7 + size * 3) % (START_CAPACITY + 1),
          seat: order % 2,
        };
        const offer = policy.bid(state);
        if (state.size > state.capacity || state.ceiling <= UNIT_COST) {
          assert(offer === null, "policy must pass on impossible work");
        } else {
          assert(offer !== null, "policy should make a legal affordable offer");
          assert(Number.isInteger(offer), "offer should use whole credits");
          assert(offer > UNIT_COST, "offer must exceed unit cost");
          assert(offer <= state.ceiling, "offer must respect the ceiling");
        }
      }
    }
  }
}

function runDemo(): void {
  checkPolicy();
  let totalWins = 0;
  let totalGames = 0;
  for (let seed = 1; seed <= 20; seed += 1) {
    const orders = makeOrders(seed);
    const rival = seed % 3 === 0 ? Taktik : seed % 3 === 1 ? Marge : ZufallFix(seed * 101);
    const rivalAgain = seed % 3 === 0 ? Taktik : seed % 3 === 1 ? Marge : ZufallFix(seed * 101);
    const result = simulateDuel(orders, bid, rival);
    const repeat = simulateDuel(orders, bid, rivalAgain);
    assertSame(result, repeat, "fixed seed must produce the same duel");
    assert(result.aCapacity >= 0 && result.bCapacity >= 0, "capacity cannot go below zero");
    totalWins += result.aWins;
    totalGames += result.aWins + result.bWins;
  }
  const rate = totalGames === 0 ? 0 : (100 * totalWins) / totalGames;
  console.log(`20 fixed seeds; win rate ${rate.toFixed(1)}% (${totalWins}/${totalGames} won orders)`);
}

const runtimeProcess = (globalThis as { process?: { argv?: string[] } }).process;
const entryUrl = import.meta.url;
const invokedPath = runtimeProcess?.argv?.[1];
if (invokedPath && entryUrl.endsWith(invokedPath.replaceAll("\\", "/"))) {
  runDemo();
}
