# Script patterns

Treat findings as a failure — `51` fails the step automatically:

```bash
sonar analyze secrets <paths>          # fails on findings, passes otherwise
```

Distinguish "no findings" from "command broke":

```bash
sonar analyze --staged
case $? in
  0)   echo "Clean, no new issues." ;;
  51)  echo "Issues found, but analysis succeeded." ;;
  *)   echo "Analysis failed (exit $?)." ; exit 1 ;;
esac
```

Gate a CI step on the quality gate — `51` fails the step:

```bash
sonar quality-gate status -p <project>
```

Omit `--branch`/`--pull-request` and the command auto-detects a PR when exactly one matches, else a non-default branch with analysis, else the default. Pass them when the pipeline must check a specific scope. For a path, exit `51` means that path has failing conditions; `0` also covers `[· Not applicable]`; an unresolvable path exits `2`.

Tolerate `Ctrl+C` cleanly and avoid retrying:

```bash
sonar analyze
rc=$?
if [ "$rc" -eq 130 ]; then
  echo "Cancelled."; exit 130
fi
```
