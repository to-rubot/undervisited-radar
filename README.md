# Undervisited Radar

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/to-rubot/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/to-rubot/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A forecaster for make.fun's "Undervisited Radar: Rank the Next Roblox
Breakout" bounty ($500 in USDC):
https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4

`main.py` (Python 3, standard library only) reads each snapshot JSON from
the input directory and writes `{"ranked": [...]}` to the output directory:
at most 10 game ids with total visits under 25,000, ranked by how likely
they are to pass 100,000 total visits within the 30 days after the
snapshot.

## How it ranks

- **Level**: a trimmed mean of the game's last days (the single biggest
  day is dropped), so a one-day spike cannot inflate it.
- **Growth**: the log-linear slope of daily visits, with each day capped
  at 2.5x the series median and pre-release zero days skipped.
- **Projection**: the level is grown at that rate (capped at +18%/day)
  for 22 days and held flat for the rest of the 30 days, then scaled by a
  quality factor from the favorites share and average session length,
  which carry a game's staying power.
- **Discounts**: games aged two days or less are heavily discounted
  outside viral weeks, and very noisy series (cv > 1.2) are halved as
  spike-driven.
- **Week kind**: the established games' median last-week/first-week
  visit ratio identifies dead weeks (under 0.89), which are answered with
  an empty list. Otherwise every game whose projected 30-day visits reach
  1.3x the visits it still needs is listed, best first.

The parameters were fitted and checked on the 12 public practice
snapshots shipped in the competition kit: the program passes 11 of the 13
public examples (the sponsor's example plus 10 of 12 practice snapshots
at the 0.4 bar), runs each case in well under a tenth of the 2-second
cap, and is fully deterministic.

## License

MIT — see `LICENSE`.
