import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { check } from './check-links.mjs';
import { collect, convert } from './sync-docs.mjs';

function tree(files) {
  const root = mkdtempSync(join(tmpdir(), 'site-test-'));
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(join(root, path, '..'), { recursive: true });
    writeFileSync(join(root, path), text);
  }
  return root;
}

test('sync-docs はリンクを直し、コードの中は触らない', () => {
  const root = tree({
    'doc/robot/README.md': '', 'doc/robot/10-flat.md': '', 'doc/textbook/fig/a.png': '',
    'cad/dimensions.csv': '', 'site/public/breadboard/index.html': '',
  });
  const md = [
    '# 題 `x`',
    '[章](README.md) [次](10-flat.md#a) [表](../../cad/dimensions.csv) [道具](../../site/public/breadboard/index.html)',
    '![図](../textbook/fig/a.png) [まだ](99-none.md) `[コード](README.md)`',
    '```', '[ブロック](README.md)', '```',
    '| a | https://example.com/x |',
  ].join('\n');
  const out = convert(md, 'doc/robot/10-flat.md', collect(root), root);
  rmSync(root, { recursive: true });
  assert.equal(out, [
    '---', 'title: "題 x"', '---',
    '[章](../) [次](./#a) [表](https://github.com/asari300/20261119_PhysLearn/blob/main/cad/dimensions.csv) [道具](../../breadboard/)',
    '![図](../textbook/fig/a.png) まだ `[コード](README.md)`',
    '```', '[ブロック](README.md)', '```',
    '| a | [開く](https://example.com/x) |',
  ].join('\n'));
});

test('check-links は base 付きで切れを見つける', () => {
  const dist = tree({
    'index.html': '<a href="/b/a/#x">ok</a> <a href="a/">ok</a> <a href="/a/">base なし</a> <a href="a/#y">id なし</a>',
    'a/index.html': '<h2 id="x"></h2><a href="../">ok</a><a href="../z/">無い</a><a href="https://example.com/">外</a>',
  });
  const { bad } = check(dist, '/b');
  rmSync(dist, { recursive: true });
  assert.deepEqual(bad.sort(), ['a/index.html: ../z/', 'index.html: /a/', 'index.html: a/#y']);
});
