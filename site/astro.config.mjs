import starlight from '@astrojs/starlight';
import { defineConfig } from 'astro/config';
import starlightThemeNord from 'starlight-theme-nord';

export default defineConfig({
  // 公開先のパス。GitHub Pages なら SITE_BASE=/20261119_PhysLearn/
  base: process.env.SITE_BASE || '/',
  // 教材の引用符や -- を別の文字に置き換えない。
  // shortcut: 非推奨の書き方。Astro の次の大きな版で消えたら markdown.processor に移す (依存が 1 つ増える)。
  markdown: { smartypants: false },
  integrations: [
    starlight({
      title: 'PhysLearn',
      locales: { root: { label: '日本語', lang: 'ja' } },
      plugins: [starlightThemeNord()],
      customCss: ['./src/custom.css'],
      sidebar: [
        { label: '基礎編', items: [{ autogenerate: { directory: 'textbook' } }] },
        { label: '発展編', items: [{ autogenerate: { directory: 'robot' } }] },
        { label: '手引き', items: ['shopping-list', 'setup', 'bringup', 'troubleshooting', 'cad-mcp', 'protocol'].map((n) => `guide/${n}`) },
        {
          label: '道具・資料',
          items: [
            { label: 'ブレッドボードの道具', link: '/breadboard/' },
            { label: '設計書のスライド', link: '/slides/' },
          ],
        },
      ],
    }),
  ],
});
