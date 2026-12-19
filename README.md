# Skills — Felipe Miiller

Personal skills for AI coding agents. Search and install with npx — no clone, no build:

```bash
npx github:FelipeMiiller/skills list
npx github:FelipeMiiller/skills search postgres
npx github:FelipeMiiller/skills add sql-expert            # -> .agents/skills/sql-expert
npx github:FelipeMiiller/skills add grilling create-adr --target .muse/skills
```

`add` refuses to overwrite an existing skill; pass `--force` to replace it.

## Structure

- `skills/(category)/<name>/SKILL.md` — the 20 skills (kit, tools, architecture, database, backend, frontend, communication, language)
- `bin/skills.mjs` — the whole CLI: one zero-dependency Node file (list / search / add)
- `registry.json` — generated catalog the CLI reads
- `tools/` — Python validators (stdlib only) + registry generator

## Adding a skill

Create `skills/(category)/my-skill/SKILL.md` plus a `NOTICE.md` crediting
the author and any source the skill is based on, then:

```bash
python3 tools/generate-registry.py
python3 tools/validate.py
npm test
```

## Credits

- Every skill carries a `NOTICE.md` with its author and, when it is based
  on someone else's work, a reference/credit to that source (CC-BY-4.0 /
  MIT / Apache-2.0 as applicable) — keep it when copying.
- `skill-creator` (in `(tools)`) comes from [anthropics/skills](https://github.com/anthropics/skills), Apache-2.0 — see its `LICENSE.txt`.

## License

MIT — see [LICENSE](LICENSE).
