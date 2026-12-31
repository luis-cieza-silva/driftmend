[Guide](README.md)

# Use it with an AI agent

Add `--ai` to get plain text with exact values, or `--json` for programs:

```
drm run transform.py february.xlsx --out february_table.csv --ai
```

You can paste this in your `AGENTS.md` or `CLAUDE.md`:

```markdown
## Excel reports
- Get the tables with `drm run <script> <file> --out <table>.csv --ai`, not by running the script alone.
- If the table was not created, tell the user what changed.
- If it says that the change is clear, you can use `--fix`. Then show the user what changed in the script.
- If it asks "Is it the same data?", ask the user. Never use `drm confirm`, `drm accept` or `--accept-doubts` on your own.
- To see an Excel file, use `drm inspect <file> --ai`.
```

The exit code of `run` is 0 if the table was created, 1 if it would be wrong and 2 if it is not sure. [Here](README.md#exit-codes) are the others.
