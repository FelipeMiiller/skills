import { execFileSync } from 'node:child_process';
import { existsSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import assert from 'node:assert';

const bin = new URL('../bin/skills.mjs', import.meta.url).pathname;
const run = (args, cwd) => execFileSync('node', [bin, ...args], { cwd, encoding: 'utf8' });

test('list shows catalog', () => {
  assert.match(run(['list']), /13 skill\(s\)/);
});
test('search filters', () => {
  assert.match(run(['search', 'postgres']), /sql-expert/);
});
test('add installs into .agents/skills and refuses overwrite', () => {
  const cwd = mkdtempSync(join(tmpdir(), 'skills-test-'));
  run(['add', 'grilling'], cwd);
  assert.ok(existsSync(join(cwd, '.agents/skills/grilling/SKILL.md')));
  assert.throws(() => run(['add', 'grilling'], cwd));
  run(['add', 'grilling', '--force'], cwd);
});
test('unknown skill fails', () => {
  assert.throws(() => run(['add', 'nope']));
});
