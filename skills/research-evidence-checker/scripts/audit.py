"""Offline checks on user-supplied evidence snapshots."""

import ipaddress
import json
import re
from urllib.parse import urlsplit

from audit_io import cli, issue

REQUIRED = "id claim title source_url quote source_text location".split()


def url_ok(raw):
    if not isinstance(raw, str) or re.search(r"[\s\x00-\x1f\x7f\\]", raw):
        return False
    try:
        u = urlsplit(raw)
        if u.scheme not in {"http", "https"} or not u.hostname or u.username is not None:
            return False
        if u.netloc.endswith(":") or u.port == 0:
            return False
        if "[" in u.netloc:
            if not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::[0-9]+)?", u.netloc):
                return False
            ipaddress.IPv6Address(u.hostname)
            return True
        host = (
            u.hostname.rstrip(".")
            if u.hostname.endswith(".") and not u.hostname.endswith("..")
            else u.hostname
        )
        if re.fullmatch(r"[0-9.]+", host):
            ipaddress.IPv4Address(host)
            return True
        host = host.encode("idna").decode("ascii")
        return len(host) <= 253 and all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part, re.I)
            for part in host.split(".")
        )
    except ValueError:
        return False


def normalize(raw):
    if isinstance(raw, str):
        doi = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", raw.strip().lower())
        if re.fullmatch(r"10\.[0-9]{4,9}/[a-z0-9._();:/-]+", doi):
            return doi
    return None


def audit(text, a):
    def unique(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"Repeated JSON key {key!r}. Use unique field names")
            obj[key] = value
        return obj

    records = json.loads(text, object_pairs_hook=unique)
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty JSON array of objects. Wrap your records in brackets")
    seen = {}
    issues = []
    results = []
    for i, raw in enumerate(records):
        path = f"$[{i}]"
        r = raw if isinstance(raw, dict) else {}
        invalid = [k for k in REQUIRED if not isinstance(r.get(k), str) or not r[k].strip()]
        if "authors" in r and (
            not isinstance(r["authors"], list)
            or not r["authors"]
            or not all(isinstance(v, str) and v.strip() for v in r["authors"])
        ):
            invalid.append("authors")
        if "year" in r and (type(r["year"]) is not int or not 1000 <= r["year"] <= 9999):
            invalid.append("year")
        for key in invalid:
            issue(
                issues,
                f"{path}.{key}",
                "metadata",
                {"authors": "nonempty string array", "year": "four-digit integer"}.get(
                    key, "nonempty text"
                ),
                type(r.get(key)).__name__ if r.get(key) else "missing or empty",
                "Check the snapshot and metadata.",
            )
        valid = url_ok(r.get("source_url"))
        if not valid and "source_url" not in invalid:
            issue(
                issues,
                path + ".source_url",
                "url",
                "HTTP(S) host and optional valid port",
                r["source_url"],
                "Review the URL locally.",
            )
        doi = normalize(r.get("doi"))
        if "doi" in r and not doi:
            issue(
                issues,
                path + ".doi",
                "doi_format",
                "supported DOI syntax",
                str(r["doi"])[:200],
                "Verify identifier and punctuation.",
            )
        repeats = {}
        for k, value in (("id", None if "id" in invalid else r["id"].strip()), ("doi", doi)):
            if value:
                first = seen.setdefault((k, value), i)
                if first != i:
                    repeats[k] = first
                    issue(
                        issues,
                        path + "." + k,
                        "duplicate_" + k,
                        "unique or explained",
                        value,
                        f"Compare with $[{first}]. Keep distinct claims if warranted.",
                        "warning",
                    )
        match = "unavailable"
        if not {"quote", "source_text"}.intersection(invalid):
            q, s = r["quote"], r["source_text"]
            if q in s:
                match = "exact"
            elif " ".join(q.split()) in " ".join(s.split()):
                match = "whitespace_only"
            else:
                match = "absent"
                issue(
                    issues,
                    path + ".quote",
                    "quote",
                    "verbatim or whitespace match",
                    "absent",
                    "Check spelling, scope and source version.",
                )
        results.append(
            dict(
                index=i,
                record=raw,
                metadata_complete=not invalid,
                invalid_fields=invalid,
                url_syntax=valid,
                doi_normalized=doi,
                duplicate_of=repeats,
                quote_match=match,
                semantic_support="human_review_required",
            )
        )
    return dict(issues=issues, records=results), [
        f"{len(records)} record(s). Exact excerpts: {sum(x['quote_match'] == 'exact' for x in results)}.",
        f"Whitespace-only matches: {sum(x['quote_match'] == 'whitespace_only' for x in results)}.",
        "Human review required for every claim. Compare negation, quantities, context and source identity. No network access.",
    ]


if __name__ == "__main__":
    raise SystemExit(cli("research-evidence-checker", audit, lambda p: None))
