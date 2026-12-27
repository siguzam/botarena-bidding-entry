import math
import os
from pathlib import Path


OUTPUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

STATE = "BID RULE (deterministic, no randomness). State: order size s (1-5), ceiling c (8-20), my free capacity f, orders left r including this one, seat (first wins ties). Cost is 3 per unit, so profit if I win at bid b is b-3s."
PASS = "Pass if s>f or c<=3s."

SCARCITY = "Scarcity price p = 3 + ceil(9 * max(0, (24-f) / 24)) + (2 if r<=6 else 0): empty capacity bids near cost, tight capacity charges rent. Target margin m = s * p. Bid b = min(c, 3s + m). If b<=3s pass."
TIE_SEAT = "Tie seat: if I am second seat and b<c, bid b+1 only when profit stays >=4, because ties go to first seat."

ENDGAME = "Endgame: when r<=3 and f>=s, drop p to 4 (use capacity or lose it); when r==1 bid 3s+2 if c allows."
CAPACITY = "Capacity discipline: never take s=5 when f<10 and r>10 unless b>=3s+15; reserve at least 5 capacity while r>8. Same state always gives same bid."


def build_text():
    text = " ".join((STATE, PASS, SCARCITY, TIE_SEAT, ENDGAME, CAPACITY))
    assert 1 <= len(text) <= 1000
    return text


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    text = build_text()
    (OUTPUT_DIR / "entry.txt").write_text(text, encoding="utf-8")
    print(len(text))


if __name__ == "__main__":
    main()
