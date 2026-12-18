# CharityCheck

Check a charity against its official government register before donating.
GenLayer validators read the register page and record the registered name and status.

## Supported registers
- New Zealand Charities Register (`NZ`, numbers like `CC10769`)
- OSCR, Scotland (`SCOT`, numbers like `SC008783`)
- Australia, ABN Lookup (`AU`, 11-digit ABN): verified only if the ABN is active and the page says it is registered with the ACNC

## How it works
1. `check(register, number)` builds the official URL itself. No caller-supplied URLs.
2. Validators render the page. Plain code extracts number, name and status; `strict_eq` requires identical results. No AI judgement.
3. Verdict: `VERIFIED` (status is exactly Registered / Active), `LAPSED` (was verified, no longer is), `NOT_ACTIVE`.
4. `name_matches(register, number, claimed_name)` compares the name a fundraiser gave with the registered name.
5. An unreadable or unexpected page raises an error and changes nothing.

The website marks a verified reading older than `fresh_seconds` as needing a recheck.

## Limits
- A result is not a rating of the charity and does not prove that a fundraiser represents it.
- If a register removes the record page or changes its layout, the check fails and the last reading stays, with its date.
- `LAPSED` is covered by the local tests (`python tests/test_contract.py`) with sample page text, since a real government record cannot be changed on demand.
