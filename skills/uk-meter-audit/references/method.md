# UK Meter Audit | Technical notes

## Calendar and units

Supply UTF-8 CSV with meter_id, timestamp and kwh. Keep leading zeros as delivered. Values are signed interval kWh, never cumulative registers or kW. A period-ending feed must first be converted on an absolute timeline by subtracting 30 minutes. Use YYYY-MM-DDTHH:MM:SSZ or an explicit offset. A space may replace T. Seconds are optional.

For each identifier, take its first and last parseable London dates, including the entire boundary days. Convert each local midnight and its successor to UTC. Enumerate the half-open interval in 30-minute increments. The resulting sizes are 46, 48 or 50 for modern GB dates. In autumn, 01:00+01:00 and 01:00+00:00 are distinct. For unzoned data, --naive-zone supplies an IANA zone. Round-trip both folds through UTC. Reject zero or two possible instants. Explicit offsets take precedence.

## Coverage and streaks

A unique finite value makes a slot usable. Identical duplicates count once, conflicting or invalid observations make that slot unusable. Each repeated observation is traceable via the record numbers in the finding. Off-grid times never round into a slot. Per day and per meter the missing fraction is unusable or absent slots divided by expected slots. A missing whole day contributes all its slots. No parseable date means an unknown denominator, reported as null. Unplaceable timestamps remain record findings.

A zero day must have every slot, all exactly zero, without repeats or off-grid points on that date. Count consecutive qualifying dates, reset on any interruption and warn once per run. No padding. Negative energy may reflect exports. No inference about intent or meter failure. The observation window cannot expose missing days outside both endpoints. Split spans over 3,661 days. This is an in-memory data-quality check for modern GB calendars, excluding Northern Ireland market rules.

## Report format

Each JSON report records the input SHA-256, tool version, options, issue count and status. Findings carry where, code, severity, expected, actual and action. CSV record numbers start at one after the header. The Markdown summary includes the first 20 findings. JSON has the complete list. Files must fit in memory.

[Elexon settlement periods](https://www.elexon.co.uk/bsc/settlement/) for local day lengths.
