"""Check GB interval-start meter exports on a civil-day grid."""

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from audit_io import cli, instant, issue, number, rows

DAY = timedelta(days=1)
STEP = timedelta(minutes=30)


def setup(p):
    p.add_argument(
        "--naive-zone",
        help="IANA zone for timestamps without offsets, e.g. Europe/London or UTC",
    )


def audit(text, a):
    london = ZoneInfo("Europe/London")
    zone = ZoneInfo(a.naive_zone) if a.naive_zone else None
    issues = []
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    rejected = set()
    for n, r in rows(text, ["meter_id", "timestamp", "kwh"]):
        key = r["meter_id"]
        where = f"record {n}"
        if not key.strip():
            issue(
                issues,
                where,
                "meter_id",
                "nonempty text",
                key,
                "Recover the original identifier.",
            )
            continue
        days = data[key]
        try:
            ts = instant(r["timestamp"], zone)
            local = ts.astimezone(london)
        except (ValueError, OverflowError) as exc:
            issue(
                issues,
                where,
                "timestamp",
                "unique instant",
                r["timestamp"],
                f"{exc}. Export UTC or include the offset.",
            )
            continue
        day = days[local.date()]
        if local.minute not in (0, 30) or local.second or local.microsecond:
            issue(
                issues,
                where,
                "off_grid",
                "HH:00 or HH:30",
                r["timestamp"],
                "Check the interval start. Do not round.",
            )
            rejected.add((key, local.date()))
            continue
        try:
            value = number(r["kwh"])
        except ValueError:
            value = None
            issue(
                issues,
                where,
                "kwh",
                "finite interval energy",
                r["kwh"],
                "Check source reading in kWh.",
            )
        day[ts].append((n, value))

    reports = []
    for key, days in sorted(data.items()):
        details = []
        run = best = total = valid = 0
        if days and (max(days) - min(days)).days > 3660:
            raise ValueError("Meter span exceeds 3661 days. Check timestamps or split the export")
        date = min(days) if days else None
        end = max(days) if days else None
        while date and date <= end:
            start, stop = [
                datetime.combine(x, datetime.min.time(), london).astimezone(UTC)
                for x in (date, date + DAY)
            ]
            count = (stop - start) // STEP
            slots = days[date]
            missing = []
            good = []
            anomaly = (key, date) in rejected
            for j in range(count):
                ts = start + j * STEP
                points = slots.get(ts, [])
                values = {v for _, v in points}
                if len(points) > 1:
                    anomaly = True
                    issue(
                        issues,
                        f"{key} {ts.isoformat()}",
                        "conflict" if len(values) > 1 else "duplicate",
                        "one reading",
                        points,
                        "Reconcile original rows before aggregation.",
                    )
                if len(values) != 1 or None in values:
                    missing.append(ts.isoformat())
                else:
                    good.append(next(iter(values)))
            label = f"{key} {date}"
            if missing:
                issue(
                    issues,
                    label,
                    "incomplete",
                    count,
                    len(good),
                    "Inspect missing or unusable UTC slots and file boundaries.",
                )
            zero = not anomaly and not missing and all(v == 0 for v in good)
            if zero and run == 0:
                issue(
                    issues,
                    label,
                    "zero_run",
                    "review complete zero days",
                    "all slots zero",
                    "Check equipment and source records. No inference about behaviour.",
                    "warning",
                )
            run = run + 1 if zero else 0
            best = max(best, run)
            total += count
            valid += len(good)
            details.append(
                dict(
                    date=str(date),
                    valid=len(good),
                    expected=count,
                    missing_ratio=len(missing) / count,
                    missing_utc=missing,
                    zero_day=zero,
                    flagged=bool(anomaly or missing or zero),
                )
            )
            date += DAY
        reports.append(
            dict(
                meter_id=key,
                days=details,
                valid=valid,
                expected=total,
                missing_ratio=1 - valid / total if total else None,
                longest_zero_days=best,
                flagged_dates=[d["date"] for d in details if d["flagged"]],
            )
        )
    return dict(issues=issues, records=n, meters=reports), [
        f"{n} readings across {len(reports)} identifiers. Europe/London interval starts.",
        f"Valid slots: {sum(m['valid'] for m in reports)} / {sum(m['expected'] for m in reports)}.",
        f"Longest complete zero run: {max((m['longest_zero_days'] for m in reports), default=0)} day(s).",
        "Review coverage and equipment. No attribution of intent.",
    ]


if __name__ == "__main__":
    raise SystemExit(cli("uk-meter-audit", audit, setup))
