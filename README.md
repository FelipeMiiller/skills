# Skills — Felipe Miiller

Personal skills repository for AI coding agents (Claude Code, Cursor, Copilot, OpenCode, etc.), with a CLI to install, update and remove skills, an MCP server, and catalog validation.

## Structure

- `packages/cli` — CLI for installing/managing skills
- `packages/mcp` — MCP server to search and install skills
- `packages/skills-catalog/skills/` — the skills (one folder per category, `SKILL.md` per skill)
- `libs/core` — shared library
- `tools/` — new-skill generator and validator

## Usage

```bash
npm install
npm run build
npm run validate        # validate catalog skills
npm run generate:skill  # create a new skill
```

## Adding a skill

Create `packages/skills-catalog/skills/(category)/my-skill/SKILL.md` with `name`, `description` and `metadata.version/author` frontmatter, then run `npm run validate` and `npm run generate:registry`.

## Credits

- `skill-creator` (in `(tools)`) comes from [anthropics/skills](https://github.com/anthropics/skills), Apache-2.0 — see its `LICENSE.txt`.
- The management/installer codebase is based on an MIT-licensed open-source project — see [LICENSE](LICENSE).

## License

MIT — see [LICENSE](LICENSE).
