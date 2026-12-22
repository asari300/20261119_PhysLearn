// dist/ の内部リンク (href / src) とページ内の行き先 (#id) が切れていないことを確かめる。
// SITE_BASE はビルドと同じ値を渡す。外部の URL は見ない。
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HOST = 'http://site.invalid';

export function check(dist, base = '/') {
  base = `/${base}/`.replace(/\/{2,}/g, '/');
  const htmls = readdirSync(dist, { recursive: true }).map((f) => f.replaceAll('\\', '/')).filter((f) => f.endsWith('.html'));
  const ids = new Map();
  // <script> <style> の中の文字列と、コメントはリンクとして数えない。
  const read = (file) => readFileSync(join(dist, file), 'utf8').replace(/<!--[\s\S]*?-->|(<(script|style)\b[^>]*>)[\s\S]*?<\/\2>/g, '$1');
  const attrs = (html, name) =>
    [...html.matchAll(new RegExp(`<[a-zA-Z][^<>]*?\\s${name}="([^"]*)"`, 'g'))].map((m) => m[1].replaceAll('&#38;', '&').replaceAll('&amp;', '&'));
  const idsOf = (file) => {
    if (!ids.has(file)) ids.set(file, new Set(attrs(read(file), 'id')));
    return ids.get(file);
  };
  const bad = [];
  let count = 0;
  for (const page of htmls) {
    const html = read(page);
    const from = new URL(base + page.replace(/(^|\/)index\.html$/, '$1'), HOST);
    for (const link of [...attrs(html, 'href'), ...attrs(html, 'src')]) {
      const url = new URL(link, from);
      if (url.origin !== HOST) continue;
      count++;
      let path = decodeURIComponent(url.pathname);
      const fail = () => bad.push(`${page}: ${link}`);
      if (!path.startsWith(base)) { fail(); continue; }
      path = path.slice(base.length);
      if (path === '' || path.endsWith('/')) path += 'index.html';
      else if (existsSync(join(dist, path)) && statSync(join(dist, path)).isDirectory()) path += '/index.html';
      if (!existsSync(join(dist, path))) { fail(); continue; }
      const id = decodeURIComponent(url.hash.slice(1));
      if (id && id !== '_top' && path.endsWith('.html') && !idsOf(path).has(id)) fail();
    }
  }
  return { pages: htmls.length, count, bad };
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const dist = fileURLToPath(new URL('../dist/', import.meta.url));
  const { pages, count, bad } = check(dist, process.env.SITE_BASE);
  console.log(`check-links: HTML ${pages} 枚、内部リンク ${count} 件、切れ ${bad.length} 件`);
  for (const b of bad) console.log(`  ${b}`);
  if (bad.length || !pages) process.exit(1);
}
