# dsh-fault-find-ops

Monthly fault-finding: attack one of your own tools with bad inputs to catch compiles-fine-logic-wrong defects that passive discovery misses.

Ships the `fault-find-ops` skill for DeepSeek Harness as a DSH bundle: install once, the skill registers itself into your DSH session.

## Install

```
dsh plugin install dsh-fault-find-ops
```

## What is inside

- `skills/fault-find-ops/SKILL.md` - the operating procedure (Chinese, with trigger words)
- `index.js` - registers the skill via `ctx.skills.register()` at plugin load
- MIT licensed. No telemetry, no network calls.

## Author

ZZR-rui-997
