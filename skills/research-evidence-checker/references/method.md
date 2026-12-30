# Research Evidence Checker | Technical notes

## Evidence contract

The root is a nonempty array. The required keys id, claim, title, source_url, quote, source_text and location each hold nonblank text. Optional authors is an array of nonempty names, year is a four-digit integer and doi is text. Repeated JSON object keys are rejected during parsing. Bad array elements generate findings without suppressing later records. metadata_complete and invalid_fields cover presence and type only. Check url_syntax and doi_normalized separately. Output paths and duplicate indices start at zero. The record field preserves the parsed input including its source text and locator. Treat reports as private.

## Decisions

Trim surrounding whitespace for ID comparison. For DOI comparison strip a doi: or DOI resolver prefix and lowercase the identifier. Accept a 10. prefix, four to nine digits, slash and a conservative ASCII suffix. This heuristic may reject older forms and cannot determine whether punctuation belongs to an identifier. A repeated DOI can reasonably support distinct claims. Compare records before merging.

URL syntax screens HTTP(S) authorities, ports 1–65535, IDNA host labels and IP literals. It excludes credentials, whitespace, scoped IPv6 and malformed brackets. It does not check every path escape, DNS, reachability, page content or safety. No URL is opened.

First test a case-sensitive substring, then collapse successive whitespace and trim both strings. No case folding, OCR correction, paraphrase matching or sentence-boundary detection. A missing quote or snapshot gives unavailable. An unmatched supplied quote gives absent. Exact substrings can omit a nearby negation. Check the original publication, passage, attribution, population, quantities, uncertainty and logical direction before using any claim.

## Report format

Each JSON report records the input SHA-256, tool version, options, issue count and status. Findings carry where, code, severity, expected, actual and action. CSV record numbers start at one after the header. The Markdown summary includes the first 20 findings. JSON has the complete list. Files must fit in memory.

[Crossref on DOI matching limitations](https://www.crossref.org/blog/dois-and-matching-regular-expressions/) for identifier screening.
