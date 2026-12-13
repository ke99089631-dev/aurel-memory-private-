# rf105 probe - grid / staleness conventions of the npz used by c105a/c105b

Why: c105a builds r = diff(log(close)) over CONSECUTIVE ROWS and keeps a pair (t,t+1)
whenever |r_t|>0 and |r_t+1|>0 and both are weekdays. It never checks whether row t-1
carried a live quote. If the npz is a padded regular grid, then the first live bar after a
session break / holiday / data hole has an increment that spans the WHOLE hole and is
mechanically large. This probe establishes whether such rows exist and how many.

## XAU
- rows = 1,728,576  span = 2010-01-01T00:00:00 .. 2026-06-30T23:55:00
- dt between consecutive rows: 300s x1,728,556, 86700s x17, 173100s x1, 345900s x1
- weekday rows = 1,234,368 (71.4%)  weekend rows = 494,208
- flat rows (|dclose|==0): all 32.56%  weekday 7.05%
- XAU OHLC 'dead bar' (high==low) : all 32.08%  weekday 6.37%
  (dead&flat 32.05% / dead&moved 0.03% / live&flat 0.51%)
- flat-runs ('holes') = 13,185; reopening on a weekday = 11,657
    holes with length >=  1 bars reopening on weekday: 11,657
    holes with length >=  2 bars reopening on weekday: 3,353
    holes with length >=  3 bars reopening on weekday: 2,985
    holes with length >=  6 bars reopening on weekday: 2,840
    holes with length >= 12 bars reopening on weekday: 2,414
    holes with length >= 60 bars reopening on weekday: 62
    reopen hour (UTC) of holes>=6 bars, top5: 22h x1,804, 23h x993, 21h x7, 0h x6, 20h x5

## US500
- rows = 1,481,760  span = 2012-01-01T00:00:00 .. 2026-06-09T23:55:00
- dt between consecutive rows: 300s x1,481,735, 86700s x16, 173100s x1, 259500s x2, 777900s x1 (+3 more)
- weekday rows = 1,056,960 (71.3%)  weekend rows = 424,800
- flat rows (|dclose|==0): all 46.42%  weekday 25.74%
- flat-runs ('holes') = 24,173; reopening on a weekday = 23,480
    holes with length >=  1 bars reopening on weekday: 23,480
    holes with length >=  2 bars reopening on weekday: 6,701
    holes with length >=  3 bars reopening on weekday: 4,652
    holes with length >=  6 bars reopening on weekday: 3,401
    holes with length >= 12 bars reopening on weekday: 2,918
    holes with length >= 60 bars reopening on weekday: 1,275
    reopen hour (UTC) of holes>=6 bars, top5: 22h x1,289, 23h x728, 6h x523, 7h x279, 13h x219

## US100
- rows = 1,521,504  span = 2012-01-01T00:00:00 .. 2026-06-30T23:55:00
- dt between consecutive rows: 300s x1,521,495, 86700s x6, 259500s x2
- weekday rows = 1,086,048 (71.4%)  weekend rows = 435,456
- flat rows (|dclose|==0): all 45.12%  weekday 23.99%
- flat-runs ('holes') = 7,814; reopening on a weekday = 7,270
    holes with length >=  1 bars reopening on weekday: 7,270
    holes with length >=  2 bars reopening on weekday: 4,315
    holes with length >=  3 bars reopening on weekday: 3,981
    holes with length >=  6 bars reopening on weekday: 3,375
    holes with length >= 12 bars reopening on weekday: 2,961
    holes with length >= 60 bars reopening on weekday: 1,256
    reopen hour (UTC) of holes>=6 bars, top5: 22h x1,354, 23h x736, 6h x515, 7h x272, 13h x227

[probe 1.2s]