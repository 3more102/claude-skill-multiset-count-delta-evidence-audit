# Contract

Input is one UTF-8 JSON object with required `before` and `after` arrays of literal strings and optional `observed` array of observations. Unknown keys and duplicate JSON object keys are invalid. Each input array contains at most 512 tokens; observed has at most 1024 rows. Tokens contain 0–128 Unicode code points, excluding surrogate code points. Empty strings, spaces, case and canonical-equivalent Unicode sequences are all literal distinct tokens where strings differ. Input file maximum 262144 bytes.

An observation has required `token` and optional integer fields `before`, `after`, `delta`. Every observed token must be unique. Count fields are nonnegative, at most 2147483647; delta is signed with magnitude at most 2147483647. Null, boolean, decimal and string-valued integers are invalid. Extra keys are invalid.

Rows follow first appearance in the before array, then previously unseen tokens from after, then unexpected tokens in observed order. The expected row is an object containing the number of literal occurrences in each array and delta = after minus before. Missing from one explicit array means expected count zero. Unexpected observed tokens are outside the union of input arrays, so their expected row is null even if the reported values are all zero.

For every expected row:
- Provided observations are compared field-by-field with the expected integers. Any wrong field => FAIL.
- If no wrong field exists but one or more observations are absent => REVIEW.
- Exact, complete three-field match => PASS.

A missing observation row is represented by observed=null. A token-only observation is represented by observed={}. An unexpected observed row always FAILs. Report:
`{"status":"PASS|FAIL|REVIEW","rows":[{"token":"...","expected":{"before":0,"after":1,"delta":1},"observed":{"after":1},"status":"REVIEW"}],"summary":{"PASS":0,"FAIL":0,"REVIEW":1}}`.
Overall status FAIL if any row fails, else REVIEW if any row needs review, else PASS (including two empty arrays with no observations). This last case means only that explicit empty inputs have no expected discrepancies, not that any external inventory is empty.

The CLI prints a JSON report only for valid input and returns 0/1/3 as documented. Invalid input returns 2, diagnostic on stderr and no report. File paths must name regular files; special files and final symlinks are rejected. The helper is deliberately offline, read-only and does not infer missing data.
