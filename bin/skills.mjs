#!/usr/bin/env node
// Zero-dependency skills CLI: list / search / add skills from this repo.
// Usage:
//   npx github:FelipeMiiller/skills list
//   npx github:FelipeMiiller/skills search postgres
//   npx github:FelipeMiiller/skills add sql-expert [--target .agents/skills] [--force]
// Local checkout / tests: --from <repo-dir>  (or env SKILLS_SOURCE)
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const REPO = process.env.SKILLS_REPO || 'FelipeMiiller/skills';
const BRANCH = process.env.SKILLS_BRANCH || 'main';
const RAW = `https://raw.githubusercontent.com/${REPO}/${BRANCH}`;

const args = process.argv.slice(2);
const cmd = args[0];
const flags = {};
const positional = [];
for (let i = 1; i < args.length; i++) {
  if (args[i] === '--target') flags.target = args[++i];
  else if (args[i] === '--from') flags.from = args[++i];
  else if (args[i] === '--force') flags.force = true;
  else positional.push(args[i]);
}

// Local source: --from, env, or this script's repo root when skills/ sits beside bin/.
function localRoot() {
  const candidates = [flags.from, process.env.SKILLS_SOURCE,
    join(dirname(fileURLToPath(import.meta.url)), '..')].filter(Boolean);
  return candidates.map((c) => resolve(c)).find((c) => existsSync(join(c, 'skills'))) || null;
}

async function loadRegistry() {
  const root = localRoot();
  if (root && existsSync(join(root, 'registry.json')))
    return { root, registry: JSON.parse(readFileSync(join(root, 'registry.json'), 'utf8')) };
  const res = await fetch(`${RAW}/registry.json`);
  if (!res.ok) throw new Error(`registry fetch failed: ${res.status} ${RAW}/registry.json`);
  return { root: null, registry: await res.json() };
}

function printSkills(skills) {
  for (const s of skills) console.log(`${s.name}  (${s.category})  ${s.description.split('. Use when')[0]}`);
  console.log(`\n${skills.length} skill(s)`);
}

async function addSkill(root, skill, target) {
  const dest = join(target, skill.name);
  if (existsSync(dest) && !flags.force)
    throw new Error(`${dest} already exists (use --force to overwrite)`);
  if (flags.force) rmSync(dest, { recursive: true, force: true });
  if (root) {
    cpSync(join(root, skill.path), dest, { recursive: true });
  } else {
    // GitHub git-trees API lists every file; download each via raw URL. No tar, no deps.
    const api = `https://api.github.com/repos/${REPO}/git/trees/${BRANCH}?recursive=1`;
    const res = await fetch(api, { headers: { accept: 'application/vnd.github+json' } });
    if (!res.ok) throw new Error(`tree fetch failed: ${res.status}`);
    const files = (await res.json()).tree.filter(
      (t) => t.type === 'blob' && t.path.startsWith(skill.path + '/'));
    if (!files.length) throw new Error(`no files found for ${skill.path}`);
    for (const f of files) {
      const r = await fetch(`${RAW}/${f.path.split('/').map(encodeURIComponent).join('/')}`);
      if (!r.ok) throw new Error(`download failed: ${f.path} (${r.status})`);
      const out = join(dest, f.path.slice(skill.path.length + 1));
      mkdirSync(dirname(out), { recursive: true });
      writeFileSync(out, Buffer.from(await r.arrayBuffer()));
    }
  }
  console.log(`added ${skill.name} -> ${dest}`);
}

try {
  if (!cmd || cmd === '--help' || cmd === '-h') {
    console.log('Usage: skills <list|search <term>|add <name...> [--target dir] [--force]>');
    process.exit(cmd ? 0 : 2);
  }
  const { root, registry } = await loadRegistry();
  if (cmd === 'list') printSkills(registry.skills);
  else if (cmd === 'search') {
    const term = positional.join(' ').toLowerCase();
    if (!term) throw new Error('search needs a term');
    printSkills(registry.skills.filter((s) =>
      `${s.name} ${s.category} ${s.description}`.toLowerCase().includes(term)));
  } else if (cmd === 'add') {
    if (!positional.length) throw new Error('add needs at least one skill name (see: list)');
    const target = resolve(flags.target || '.agents/skills');
    for (const name of positional) {
      const skill = registry.skills.find((s) => s.name === name);
      if (!skill) throw new Error(`unknown skill: ${name} (see: list)`);
      await addSkill(root, skill, target);
    }
  } else throw new Error(`unknown command: ${cmd}`);
} catch (e) {
  console.error(`error: ${e.message}`);
  process.exit(1);
}
