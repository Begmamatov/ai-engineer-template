# Skill selection

After initialization, use `python3 tools/engine.py skills TASK`. Choose plan, feature, bug or review. For a monorepo add `--area frontend` or `--area backend` to narrow the scope. Omit the flag for cross-stack work.

Read the returned SKILL.md files in order. Example for a frontend defect:

```sh
python3 tools/engine.py skills bug --area frontend
```

Expected order: debug-regression, web-design, react-check. Planning loads only system-design. Review begins with code-review. The CLI recommends skills and does not launch a model.

[Registry](catalog/registry.json) entries declare a version, compatible profiles and required skills. Keep one directory per skill. Increment the version on behavior changes. Keep catalog sources and both installed copies identical. Test the selection with `python3 -m unittest discover -s tests -k Routing`.

| Diagnostic | Action |
|---|---|
| SKILL-01 | Match every catalog folder to a registry entry |
| SKILL-02 | Check the name, description, version and verification command |
| SKILL-03 | Resolve missing or incompatible dependencies |
| SKILL-04 | Remove dependency cycles |
| SKILL-05 | Select a supported skill for the profile |
