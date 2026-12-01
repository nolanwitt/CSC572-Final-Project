"""The roster selection problem, feasibility checks and repair.

A roster is a list of player indices. Its slots are ordered by position
(all goalkeepers, then defenders, midfielders, forwards).
"""
from bisect import bisect_left
from collections import Counter

import numpy as np

from data import POSITIONS

COUNTS = (2, 5, 5, 3)   # GK, DEF, MID, FWD
BUDGET = 1000           # 100.0 million pounds, in tenths
MAX_CLUB = 3


class Instance:
    """Prices, positions and clubs of one gameweek's player pool."""

    def __init__(self, price, pos, club, counts=COUNTS, budget=BUDGET,
                 max_club=MAX_CLUB):
        self.price = [int(p) for p in price]
        self.pos = [int(p) for p in pos]
        self.club = [int(c) for c in club]
        self.n = len(self.price)
        self.counts = tuple(counts)
        self.budget = budget
        self.max_club = max_club
        self.slot_pos = [p for p, k in enumerate(self.counts) for _ in range(k)]
        self.size = len(self.slot_pos)
        # Players of each position sorted by price (used to find cheaper ones).
        self.by_pos = [sorted((i for i in range(self.n) if self.pos[i] == p),
                              key=lambda i: (self.price[i], i))
                       for p in range(len(self.counts))]
        self.pos_prices = [[self.price[i] for i in g] for g in self.by_pos]

    def cost(self, roster):
        return sum(self.price[i] for i in roster)

    def club_counts(self, roster):
        return Counter(self.club[i] for i in roster)

    def is_feasible(self, roster):
        return (len(roster) == self.size
                and len(set(roster)) == self.size
                and [self.pos[i] for i in roster] == self.slot_pos
                and self.cost(roster) <= self.budget
                and max(self.club_counts(roster).values()) <= self.max_club)

    def _pick(self, rng, group, limit, taken, clubs, tries=60):
        """Random player from group[:limit] that is unused and club-legal."""
        for _ in range(tries):
            j = group[rng.randrange(limit)]
            if j not in taken and clubs[self.club[j]] < self.max_club:
                return j
        ok = [j for j in group[:limit]
              if j not in taken and clubs[self.club[j]] < self.max_club]
        return rng.choice(ok) if ok else None

    def repair(self, roster, rng):
        """Make a roster feasible. Uses prices and clubs only, never values,
        so repair gives no method information about the objective."""
        roster = list(roster)
        taken, clubs = set(), Counter()
        bad = []
        # 1) Remove duplicates and club-limit violations.
        for s in rng.sample(range(self.size), self.size):
            i = roster[s]
            if i in taken or clubs[self.club[i]] >= self.max_club:
                bad.append(s)
            else:
                taken.add(i)
                clubs[self.club[i]] += 1
        for s in bad:
            group = self.by_pos[self.slot_pos[s]]
            j = self._pick(rng, group, len(group), taken, clubs)
            if j is None:
                raise ValueError("cannot repair: pool too small")
            roster[s] = j
            taken.add(j)
            clubs[self.club[j]] += 1
        # 2) Swap in cheaper players until the budget holds.
        cost = self.cost(roster)
        stuck = 0
        while cost > self.budget:
            s = rng.randrange(self.size)
            i, p = roster[s], self.slot_pos[s]
            limit = bisect_left(self.pos_prices[p], self.price[i])
            clubs[self.club[i]] -= 1
            j = self._pick(rng, self.by_pos[p], limit, taken, clubs) \
                if limit else None
            if j is None:
                clubs[self.club[i]] += 1
                stuck += 1
                if stuck > 1000:
                    raise ValueError("cannot repair: budget too tight")
                continue
            taken.discard(i)
            taken.add(j)
            clubs[self.club[j]] += 1
            roster[s] = j
            cost += self.price[j] - self.price[i]
        return roster

    def random_roster(self, rng):
        raw = [rng.choice(self.by_pos[p]) for p in self.slot_pos]
        return self.repair(raw, rng)


def from_frame(frame):
    """Build an Instance from the rows of one season and gameweek."""
    pos = frame["position"].map(POSITIONS.index).to_numpy()
    club = np.unique(frame["team"].to_numpy(), return_inverse=True)[1]
    return Instance(frame["price"].to_numpy(), pos, club)
