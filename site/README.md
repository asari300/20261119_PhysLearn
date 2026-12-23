# 学習サイト (Astro + Starlight + Nord)

原本は `doc/` の Markdown。ここには文章を置かない（トップページの [index.md](index.md) だけは例外で、入口のリンクだけを書く）。

## 起動とビルド

Node.js 22.23.4 以上が要る。コマンドは `site/` で打つ。

```bash
npm ci                 # 依存を入れる
npm run dev            # 開発サーバー (http://localhost:4321/)
npm run build          # dist/ を作る
npm run check:links    # dist/ の内部リンクと #見出し の切れを調べる
npm run preview        # dist/ を配信して見る
npm test               # 写しと検査のスクリプトの試験
```

- `doc/` を直したら `npm run sync` を打つ。開発サーバーは写した先だけを見ている（`dev` と `build` は最初に 1 回写す）。
- 開発サーバーは `public/` の下の `index.html` をフォルダの URL で開けない。`/breadboard/index.html` と `/slides/index.html` を使う（`build` した物では `/breadboard/` で開ける）。
- 検索は `build` した物でだけ働く（`preview` で確かめる）。
- 公開先のパスは環境変数 `SITE_BASE` で変える。GitHub Pages なら `SITE_BASE=/20261119_PhysLearn/ npm run build` と `SITE_BASE=/20261119_PhysLearn/ npm run check:links`。限定公開の手順は [doc/site-publish.md](../doc/site-publish.md)（Cloudflare。設定は [wrangler.jsonc](wrangler.jsonc)）。

## 仕組み

[scripts/sync-docs.mjs](scripts/sync-docs.mjs) が次の物を `src/content/docs/` に写す。写した先は Git に入れず、毎回作り直す。

- `doc/textbook/`（基礎編）と `doc/robot/`（発展編）の Markdown と画像。章を足すと、ファイル名の順でサイドバーに載る。`README.md` はその編の最初のページになる。
- 手引き 6 本（`shopping-list`、`setup`、`bringup`、`troubleshooting`、`cad-mcp`、`protocol`）。増やすときはスクリプトの `GUIDES` と `astro.config.mjs` の名前の並びに足す。
- 設計書のスライドの HTML（`/slides/`）。

写すときに、先頭の `# 見出し` を title にし、相対リンクをサイト内の URL に直す。サイトに載せないファイルへのリンクは GitHub の URL にする。行き先がまだ無いリンクは文字だけにして、件数と一覧を出す。表の中の生の URL は「開く」というリンクにする。

ブレッドボードの道具は `public/breadboard/index.html` で、サイトでは `/breadboard/` で開く。

章を足したら `npm run build && npm run check:links` で確かめる。サイト側の書き換えは要らない。

## 版

- `starlight-theme-nord` 0.1.4 の `peerDependencies` は `@astrojs/starlight >=0.38`。
- `@astrojs/starlight` 0.43.4 の `peerDependencies` は `astro ^7.2.10`。
- この組み合わせは合っていて、古い版に固定する必要は無かった（2026-12-23 に `npm view` で確認、出典 https://www.npmjs.com/package/starlight-theme-nord と https://www.npmjs.com/package/@astrojs/starlight ）。版は `package-lock.json` で固定する。
- テーマの作者は 0.38.2 と Astro 6.1.2 で開発している。0.43 で表示を確かめたのはこのリポジトリでの確認だけ。
- 2026-12-23 の `npm audit` は、Astro が中で使う `css-what` と `domutils` に 8 件（高 2、中 6）を出し、直せる版は無いと言う。このサイトはビルドのときに自分たちの文書を読むだけで、静的なファイルを配る。
