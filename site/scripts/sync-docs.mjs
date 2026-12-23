// doc/ の Markdown を Starlight の置き場 (src/content/docs/) に写す。原本は doc/。写した先は毎回作り直す。
// 写すときに、先頭の `# 見出し` を title にし、相対リンクをサイト内の相対 URL か GitHub の URL に直す。
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, posix } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const REPO = 'https://github.com/asari300/20261119_PhysLearn';
const OUT = 'site/src/content/docs';
const SECTIONS = { textbook: 'doc/textbook', robot: 'doc/robot' }; // 中のファイルは全部載る
const GUIDES = ['shopping-list', 'setup', 'bringup', 'troubleshooting', 'cad-mcp', 'protocol'];
const SLIDES = 'doc/physical_ai_isaacsim_poc_slides_ja.html';
const IMAGE = /\.(png|jpe?g|gif|svg|webp)$/i;

/** 原本のパス → { route: サイトの URL (先頭と末尾の / なし), out: 写し先 } */
export function collect(root = ROOT) {
  const pages = new Map();
  const images = new Map();
  pages.set('site/index.md', { route: '', out: 'index.md' });
  for (const [section, dir] of Object.entries(SECTIONS)) {
    if (!existsSync(join(root, dir))) continue;
    for (const file of readdirSync(join(root, dir), { recursive: true }).map((f) => f.replaceAll('\\', '/'))) {
      const src = `${dir}/${file}`;
      if (IMAGE.test(file)) images.set(src, `${section}/${file}`);
      // 画像の置き場の README はページにしない。
      else if (file.endsWith('.md') && !/(^|\/)fig\//.test(file)) {
        const index = posix.basename(file) === 'README.md';
        const name = index ? posix.join(section, posix.dirname(file)) : posix.join(section, file.slice(0, -3));
        const route = name.toLowerCase();
        pages.set(src, { route, out: index ? `${route}/index.md` : `${route}.md` });
      }
    }
  }
  for (const g of GUIDES) pages.set(`doc/${g}.md`, { route: `guide/${g}`, out: `guide/${g}.md` });
  return { pages, images };
}

/** リンク先 target を、src のページから見た URL に直す。行き先がまだ無ければ null。 */
export function rewrite(target, src, { pages, images }, root = ROOT) {
  if (/^([a-z][a-z0-9+.-]*:|#)/i.test(target)) return target;
  const hash = target.includes('#') ? target.slice(target.indexOf('#')) : '';
  const path = decodeURIComponent(target.split('#')[0]);
  const repo = (path.startsWith('/') ? path.slice(1) : posix.join(posix.dirname(src), path)).replace(/\/$/, '');
  const from = pages.get(src);
  const url = (to) => (posix.relative(`/${from.route}`, `/${to}`) || '.');

  const page = pages.get(repo) ?? pages.get(`${repo}/README.md`);
  if (page) return `${url(page.route)}/${hash}`;
  if (images.has(repo)) return posix.relative(posix.dirname(from.out), images.get(repo));
  const inPublic = repo === SLIDES ? 'slides/index.html' : repo.startsWith('site/public/') ? repo.slice(12) : null;
  if (!existsSync(join(root, repo))) return null;
  if (inPublic !== null) {
    const dir = inPublic.replace(/(^|\/)index\.html$/, '$1');
    return url(dir.replace(/\/$/, '')) + (dir !== inPublic ? '/' : '') + hash;
  }
  const kind = statSync(join(root, repo)).isDirectory() ? 'tree' : 'blob';
  return `${REPO}/${kind}/main/${repo}${IMAGE.test(repo) ? '?raw=true' : hash}`;
}

const LINK = /(!?)\[((?:[^[\]]|\[[^\]]*\])*)\]\(\s*<?([^)\s>]+)>?(\s+["'][^)]*)?\)/g;

/** 本文のリンクを直す。コードブロックと `コード` の中は触らない。 */
export function convert(text, src, maps, root = ROOT, missing = []) {
  let fence = null;
  let title = null;
  const body = [];
  for (let line of text.split(/\r?\n/)) {
    const mark = line.match(/^\s*(`{3,}|~{3,})/)?.[1];
    if (mark) {
      if (!fence) fence = mark;
      else if (mark[0] === fence[0] && mark.length >= fence.length) fence = null;
    } else if (!fence) {
      if (title === null && line.startsWith('# ')) {
        title = line.slice(2).replace(LINK, '$2').replaceAll('`', '').trim();
        continue;
      }
      const spans = [];
      line = line
        .replace(/(`+)(?:(?!\1).)+\1/g, (s) => `\0${spans.push(s) - 1}\0`)
        .replace(LINK, (all, bang, label, target, rest = '') => {
          const to = rewrite(target, src, maps, root);
          if (to !== null) return `${bang}[${label}](${to}${rest})`;
          missing.push(`${src}: ${target}`);
          return label; // まだ無い行き先はリンクにしない (test_links.py が原本の切れを見る)
        })
        .replace(/\0(\d+)\0/g, (_, i) => spans[i]);
    }
    // サイトは <details> に自分の矢印を出すので、GitHub 向けの ▶ は外す (開いても向きが変わらないため)。
    // 表の生の URL は折り返せず、その列だけで画面が埋まるので、短い文字のリンクにする。
    body.push(fence ? line : line.replace('<summary>▶ ', '<summary>').replace(/(?<=\|) *(https?:\/\/[^\s|]+) *(?=\|)/g, ' [開く]($1) '));
  }
  const front = [`title: ${JSON.stringify(title ?? posix.basename(src, '.md'))}`];
  if (posix.basename(src) === 'README.md') front.push('sidebar:', '  order: -1');
  return `---\n${front.join('\n')}\n---\n${body.join('\n')}`;
}

function main() {
  const maps = collect();
  const missing = [];
  const write = (out, data) => {
    mkdirSync(dirname(join(ROOT, OUT, out)), { recursive: true });
    writeFileSync(join(ROOT, OUT, out), data);
  };
  rmSync(join(ROOT, OUT), { recursive: true, force: true });
  for (const [src, { out }] of maps.pages) {
    write(out, convert(readFileSync(join(ROOT, src), 'utf8'), src, maps, ROOT, missing));
  }
  for (const [src, out] of maps.images) {
    mkdirSync(dirname(join(ROOT, OUT, out)), { recursive: true });
    copyFileSync(join(ROOT, src), join(ROOT, OUT, out));
  }
  mkdirSync(join(ROOT, 'site/public/slides'), { recursive: true });
  copyFileSync(join(ROOT, SLIDES), join(ROOT, 'site/public/slides', 'index.html'));
  console.log(`sync-docs: ${maps.pages.size} ページ、画像 ${maps.images.size} 枚、行き先の無いリンク ${missing.length} 件`);
  for (const m of missing) console.log(`  未作成: ${m}`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) main();
