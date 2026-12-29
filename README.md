# Multiset Count Delta Evidence Audit

A Claude Code skill for reconciling repeated literal labels against observed before/after/delta counts. Python 3 standard library only. The tool does not normalize strings or infer missing observations.

## Install into a project

From the repository root, copy only the skill folder to your target project. The following shell commands require an existing target project and refuse to replace an installed skill.

```sh
SRC="$PWD/.claude/skills/multiset-count-delta-evidence-audit"
DEST="/path/to/project/.claude/skills/multiset-count-delta-evidence-audit"
test -d "/path/to/project" && test ! -e "$DEST" && test ! -L "$DEST" && mkdir -p "$(dirname "$DEST")" && cp -R "$SRC" "$DEST"
```

Ask Claude Code to audit your evidence or invoke `/multiset-count-delta-evidence-audit`. For discovery details see the [official Claude Code skills documentation](https://code.claude.com/docs/en/skills).

## Local verification

```sh
python3 .claude/skills/multiset-count-delta-evidence-audit/scripts/audit.py .claude/skills/multiset-count-delta-evidence-audit/examples/reconciliation.json
python3 -m unittest discover -s .claude/skills/multiset-count-delta-evidence-audit/tests -v
```

The example intentionally returns FAIL (one incorrect delta, one missing delta), demonstrating separate expected and observed counts. Its exact expected CLI report is in `.claude/skills/multiset-count-delta-evidence-audit/examples/reconciliation-report.json`. See the skill's contract for exit codes, bounds and full output. No live agent runtime is required or claimed tested.
