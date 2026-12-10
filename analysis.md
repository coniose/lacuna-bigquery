# First read: Lacuna Shorts, 10 Dec 2026

Data: 21 Lacuna Shorts published 25 Oct to 16 Nov 2026, YouTube Analytics daily views up to 9 Dec. Small sample, young channel: treat everything below as hypotheses to test, not findings.

## What the data shows
- **Launch is almost everything.** 96% of all views came in each video's first 7 days. Feed (Shorts feed, browse, subscribers) is about 90% of views on every video.
- **After launch every Short settles at 1 to 7 views a day,** whether it launched with 1,000 or 20,000 views.
- **The tail is still falling.** Views per day after day 14 drop with age (Spearman rho -0.81 against age), so at 3 to 6 weeks the tail has not levelled off yet.

## What it does not show
- **Search share does not explain staying power here.** Rank correlation between search share and keeps_pace is 0.23 (permutation p about 0.32, n=20). Not supported with this data.
- **keeps_pace is a weak metric for this channel.** It is mostly 1 / launch size (rho -0.77 with week-1 views), because the tail is nearly flat across videos. Use `per_day_d14_20` (views per day at the same age for every video) instead.

## Hypothesis worth tracking
- Videos with higher average view percentage keep more views per day later (rho 0.67 between avg_view_pct and per-day tail). Retention may matter more than topic for the long run. Needs the age-matched metric and more videos.

## What would answer "what works long term"
1. Daily snapshots for 14+ days (register_daily.ps1), so `still_growing.sql` can measure old videos on Lacuna and the benchmark channels.
2. Compare at fixed ages (day 14-20, later day 30-60), never across different ages.
3. Long videos, where search usually matters more than in Shorts; Lacuna has only 2.
4. Model features to add: title phrased as a search query (question or "how/why" wording), evergreen topic vs news (e.g. GTA 6 launch news), avg_view_pct.
