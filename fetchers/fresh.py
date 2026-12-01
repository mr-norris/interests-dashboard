"""Is a data file fresh? Used by the fetch workflows' gate job.

cron-job.org starts the hourly and daily runs on time (CLAUDE.md, "Scheduled runs"); GitHub's own schedule is
only a backup, and a backup run should do nothing when the data was updated recently.

    python3 fetchers/fresh.py data/weather.json 45

prints "run=false" when the file's fetched_at is less than 45 minutes old, otherwise "run=true" (also when the
file is missing or unreadable, so a problem here never stops an update).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone


def main() -> int:
    path, max_age_min = sys.argv[1], float(sys.argv[2])
    try:
        stamp = json.load(open(path))["fetched_at"]
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds() / 60
    except Exception as e:  # noqa: BLE001
        print(f"[fresh] {path}: {type(e).__name__}: {e}; running", file=sys.stderr)
        print("run=true")
        return 0
    fresh = 0 <= age < max_age_min
    print(f"[fresh] {path} is {age:.0f} minutes old (limit {max_age_min:.0f}): {'skipping' if fresh else 'running'}", file=sys.stderr)
    print("run=false" if fresh else "run=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
