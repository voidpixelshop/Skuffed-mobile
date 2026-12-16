"""Posting schedule from the channel's own data.

What the data says (vidIQ, pulled 16 Dec 2026):
- Subscriber activity by hour (US Central) peaks every day between 2 and 5 pm, highest on
  Saturday 3-6 pm, then Tuesday 3-9 pm. ACTIVITY below is that table.
- Upload hour and weekday barely moved views on their own (medians 1,100-1,500 across every slot).
- Gaps do: with no uploads from 5 Nov to 7 Dec, the channel fell from ~3,000 views a day to ~25.
- Bursts hurt: of the five Shorts posted 15 minutes apart on 15 Dec, two got 2 and 12 views.
So: post every day, two a day at most, at least 4 hours apart, about an hour before the day's peaks.
"""
import datetime as dt
import json
import sys

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
# Sampled subscriber activity, US Central, hours 0-23 (vidIQ subscriber insights).
ACTIVITY = {
    "Mon": [13, 17, 9, 7, 14, 10, 16, 17, 33, 32, 22, 14, 25, 28, 41, 35, 54, 19, 25, 25, 20, 19, 7, 11],
    "Tue": [9, 12, 11, 20, 21, 57, 38, 26, 18, 19, 31, 19, 38, 45, 16, 30, 59, 38, 30, 41, 55, 16, 13, 8],
    "Wed": [8, 3, 4, 4, 8, 16, 4, 11, 37, 28, 15, 16, 16, 14, 7, 30, 43, 30, 17, 19, 21, 9, 16, 8],
    "Thu": [12, 8, 4, 11, 2, 12, 11, 17, 38, 19, 20, 16, 18, 34, 41, 12, 17, 19, 12, 11, 13, 36, 32, 12],
    "Fri": [11, 11, 0, 5, 5, 12, 21, 18, 6, 14, 15, 35, 34, 21, 19, 65, 20, 26, 24, 16, 41, 17, 26, 17],
    "Sat": [17, 24, 22, 24, 20, 30, 12, 17, 46, 10, 9, 24, 30, 27, 36, 49, 92, 27, 18, 23, 24, 18, 14, 10],
    "Sun": [20, 15, 19, 4, 15, 54, 14, 35, 31, 56, 24, 22, 35, 48, 25, 38, 25, 20, 20, 36, 38, 19, 18, 23],
}
LEAD = 1          # post this many hours before the peak, so the first push lands on it
MIN_GAP = 4       # hours between two posts on the same day
EARLIEST, LATEST = 7, 22  # no posts before 7 am or after 10 pm Central


def slots(day, n=2):
    """The n best posting hours for a weekday: smoothed activity peaks, posted LEAD hours early, MIN_GAP apart."""
    a = ACTIVITY[day]
    score = {h: a[h - 1] + 2 * a[h] + a[(h + 1) % 24] for h in range(24)}  # peak hour h, smoothed
    picks = []
    for h in sorted(score, key=score.get, reverse=True):
        post = h - LEAD
        if EARLIEST <= post <= LATEST and all(abs(post - p) >= MIN_GAP for p, _ in picks):
            picks.append((post, score[h]))
        if len(picks) == n:
            break
    return sorted(picks)


def plan(videos, start, per_day=2):
    """videos: (file, label, kind) in priority order. The day's best slot gets the next video."""
    out, i, day = [], 0, start
    while i < len(videos):
        wd = DAYS[day.weekday()]
        todays = slots(wd, per_day)
        best_first = sorted(todays, key=lambda s: -s[1])
        for hour, score in best_first:
            if i >= len(videos):
                break
            f, label, kind = videos[i]
            out.append(dict(file=f, label=label, kind=kind, when=dt.datetime.combine(day, dt.time(hour)), score=score))
            i += 1
        day += dt.timedelta(days=1)
    return sorted(out, key=lambda r: r["when"])


def fmt(t):
    return t.strftime("%a %b %-d, %-I %p CT").replace("AM", "am").replace("PM", "pm")


if __name__ == "__main__":
    for d in DAYS:
        print(d, [f"{h}:00" for h, _ in slots(d)])
    if len(sys.argv) > 1:
        vids = json.load(open(sys.argv[1]))
        for r in plan(vids, dt.date.fromisoformat(sys.argv[2])):
            print(fmt(r["when"]), r["label"])
