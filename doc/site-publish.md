# 学習サイトを Cloudflare で限定公開する手順

学習サイト（[site/](../site/README.md)）を、許可したメールアドレスの人だけが読める形で公開する。上から順にたどる。

- 2026-12-23 の Cloudflare の公式文書を読んで書いた。**画面は見ていない。アカウントの作成もデプロイもしていない。** 画面の項目名は公式文書の表記のまま英語で書いた。違っていたら、止まって出典を開く。
- `<...>` は自分の値に置き換える。メールアドレス、アカウント ID、トークンの実物を、このリポジトリに書かない。
- アップロードしてから鍵を掛けると、掛けるまでの間は誰でも読める。**先に鍵を掛け、仮のページで確かめてから、本物を載せる。**

## 決めたこと

- **Cloudflare Workers の static assets を使う。** 公式は、新しい静的サイトに Pages ではなく Workers を勧めている（[Pages の説明](https://developers.cloudflare.com/pages/)）。Workers は本番の `*.workers.dev`、プレビュー、独自ドメインをまとめて Access で守れて、独自ドメインは要らない（[Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/)）。
- **最初は手元でビルドして wrangler で載せる。** いつ何が公開されるかを自分で決められる。GitHub の権限も要らない。自動化は 9 段目で足す。

<details><summary>▶ 深掘り: Pages を使わない理由</summary>

- Pages の **Settings** > **General** > **Enable access policy** が守るのは、プレビューの URL だけ。本番の `<project>.pages.dev` は公開のまま残る（[Preview deployments](https://developers.cloudflare.com/pages/configuration/preview-deployments/)）。
- 本番の URL も守るには、できた Access のアプリケーションからワイルドカード `*` を消し、もう一度プレビュー用を作り直す（[Known issues の "Enable Access on your *.pages.dev domain"](https://developers.cloudflare.com/pages/platform/known-issues/#enable-access-on-your-pagesdev-domain)）。手数が多く、順番を間違えると公開の時間ができる。

</details>

## 使う値

| 項目 | 値 |
| --- | --- |
| Worker の名前 | `physlearn` |
| 設定ファイル | [site/wrangler.jsonc](../site/wrangler.jsonc)（`preview_urls` は `false`） |
| コマンドを打つ場所 | `site/`。ビルドは `../doc/` を読むので、リポジトリ全体の checkout が要る |
| ビルド | `npm run build`（出力先は `site/dist/`） |
| Node.js | 24（22.23.4 以上） |
| `SITE_BASE` | 設定しない（`/` のまま）。`/20261119_PhysLearn/` は GitHub Pages 用 |
| `ASTRO_TELEMETRY_DISABLED` | `1` |
| wrangler | 4.177.0（`npx` で版を指定する。`package.json` には足さない） |

## 1. アカウントと 2 要素認証

1. [Sign up](https://dash.cloudflare.com/sign-up) で **Email** と **Password** を入れ、**Create Account** を押す。届いたメールでアドレスを確認する（[Create account](https://developers.cloudflare.com/fundamentals/account/create-account/)）。
2. **My Profile** > **Authentication** で、**Mobile App Authentication** の **Add** などから 2 要素認証を有効にする。backup codes を保存する（[Two-factor authentication](https://developers.cloudflare.com/fundamentals/user-profiles/2fa/)）。

## 2. Zero Trust（Access の置き場）を作る

1. ダッシュボードで **Zero Trust** を開き、team name を決める。ログイン画面の住所が `<team-name>.cloudflareaccess.com` になる。本名を入れないほうがよい。
2. プランは **Zero Trust Free plan** を選ぶ。**無料でも支払い方法の登録が要る。** 請求はされない（[Get started](https://developers.cloudflare.com/cloudflare-one/setup/)）。
3. 無料の上限は 50 人（[料金表](https://www.cloudflare.com/plans/zero-trust-services/)）。

## 3. ログインの方法と、許可する人を決める

新しい Zero Trust の既定のログインは「Cloudflare のアカウント」で、自分のアカウントのメンバーに限られる（[Cloudflare as identity provider](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/cloudflare/)）。ほかの人を招くために、One-time PIN（メールに届く使い捨ての番号）を足す。

1. **Zero Trust** > **Integrations** > **Identity providers** で、**Add new identity provider** > **One-time PIN** を選ぶ（[One-time PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)）。
2. **Zero Trust** > **Access controls** > **Policies** で **Add a policy** を選ぶ（[Manage Access policies](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/policy-management/)）。
   - **Policy name**: `physlearn-readers`
   - **Action**: `Allow`
   - **Session duration**: `24 hours`（ログインし直すまでの長さ。既定も 24 時間。最長は 1 か月）
   - ルール: **Include** の **Emails** に、`<自分のメールアドレス>` と `<招く人のメールアドレス>` を 1 つずつ入れる。**Emails ending in** や **Everyone** は使わない。
3. **Save** を押す。

<details><summary>▶ 深掘り: One-time PIN と Google ログインの違い</summary>

- One-time PIN は設定が 1 回の操作で済み、相手はメールを受け取れればよい。番号は 10 分で切れる。
- Google ログインは、Google Cloud で OAuth client を作り、client ID と secret を Cloudflare に登録する必要がある（[Google](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/google/)）。相手は番号を打たずに済む。secret はリポジトリに入れない。
- 最初は One-time PIN でよい。

</details>

## 4. 先に鍵を掛ける（Worker を作る前）

1. **Workers & Pages** の一覧の画面で、**Protect all Workers** のカードを探す。
2. **Enable Access** を押し、**All traffic** を選ぶ。**Previews only にしない。** 本番の `*.workers.dev` が公開のまま残る。
3. **Authentication policy** で、3 段目の `physlearn-readers` を選ぶ。
4. **Apply Access** を押す。

これで、このアカウントの Worker は、これから作る物も含めてログインが要る（[Protect all Workers](https://developers.cloudflare.com/workers/configuration/cloudflare-access/#protect-all-workers)）。

- このアカウントに公開したままにしたい別の Worker があるときは、この段を飛ばす。5 段目で仮のページを載せた直後に、**Workers & Pages** > `physlearn` > **Access** > **Protect this Worker behind Access** > **All traffic** を掛ける。この場合、掛けるまでの間に見えるのは仮のページだけ。
- カードが見つからないときも同じにする（Worker が 1 つも無いときにカードが出るかは【未確認】）。

## 5. 仮のページを載せる

リポジトリの `site/` で打つ。

```bash
cd site
export WRANGLER_SEND_METRICS=false
npx wrangler@4.177.0 login --device      # 表示された URL を開き、番号を確かめて許可する【未実行】
mkdir -p /tmp/physlearn-placeholder
echo '<!doctype html><meta charset="utf-8"><title>準備中</title><p>準備中</p>' > /tmp/physlearn-placeholder/index.html
npx wrangler@4.177.0 deploy --assets /tmp/physlearn-placeholder   # 【未実行】--dry-run を付けた形だけ確かめた
```

- `--device` は、WSL などで `localhost` に戻れないときにも使える（[wrangler login](https://developers.cloudflare.com/workers/wrangler/commands/general/#login)）。
- 初めてのときは、`workers.dev` のサブドメインを決めるように聞かれることがある。サブドメインは URL に出るので、本名を入れないほうがよい（後から **Workers & Pages** > **Your subdomain** > **Change** で変えられる。[workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/)）。
- 表示された `https://physlearn.<subdomain>.workers.dev` を控える。
- wrangler はログインの情報を手元の設定ファイルに平文で置く（`--use-keyring` で OS の鍵束に置ける）。使い終わったら `npx wrangler@4.177.0 logout`。API トークンを使う場合も、リポジトリや `wrangler.jsonc` に書かない。

## 6. 守られたことを確かめる

**ここを通るまで、本物を載せない。**

1. シークレットウィンドウで URL を開く。「準備中」ではなく、Cloudflare Access のログイン画面が出る。
2. 端末で打つ。

   ```bash
   curl -sI https://physlearn.<subdomain>.workers.dev/      # 【未実行】
   ```

   期待する応答は `302` で、`location:` が `<team-name>.cloudflareaccess.com` を指す（ブラウザーでない相手には既定で 302 が返る。[Managed OAuth](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/managed-oauth/) の冒頭）。**`200` が返ったら失敗。**
3. **Zero Trust** > **Access controls** > **Applications** で、できたアプリケーションを開く。ログイン方法（identity providers）に **One-time PIN** が入っていることを確かめる。
4. 許可したアドレスでログインし、「準備中」が見える。

失敗したときは、4 段目の設定を見直す。直るまで次に進まない。

## 7. 本物を載せる

公開したい内容の `main` で打つ。

```bash
cd site
export ASTRO_TELEMETRY_DISABLED=1 WRANGLER_SEND_METRICS=false
unset SITE_BASE
npm ci
npm test
npm run build
npm run check:links
npx wrangler@4.177.0 deploy --dry-run    # 載せるファイルの数を見るだけ
npx wrangler@4.177.0 deploy              # 【未実行】
```

手元で確かめたのは、`SITE_BASE` なしのビルド、リンク検査（切れ 0 件）、`deploy --dry-run` まで。

直したときも、この段を繰り返す。

## 8. 確認

| 確かめること | やり方 | 期待 |
| --- | --- | --- |
| 鍵が掛かっている | シークレットウィンドウで開く | ログイン画面 |
| ファイルの直接の URL も守られる | 下のコマンド | 全部 `302`。`200` が 1 つも無い |
| 許可していないアドレスは入れない | ログイン画面に別のアドレスを入れる | 画面は「A code has been emailed to you」と出るが、メールは届かない（仕様。[OTP](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)） |
| 許可した人は読める | 招いた人に開いてもらう | 本文、画像、検索が使える |
| 古い版の URL が無い | **Workers & Pages** > `physlearn` > **Settings** > **Domains & Routes** の **Version URLs** | Disabled |

```bash
BASE=https://physlearn.<subdomain>.workers.dev      # 【未実行】
for p in / /textbook/04-sim/ /robot/ /pagefind/pagefind.js /breadboard/ /slides/ /favicon.svg; do
  printf '%s ' "$p"; curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' "$BASE$p"
done
```

- 古い版ごとの URL（Version URL）は `preview_urls: false` で作られない（[Version URLs](https://developers.cloudflare.com/workers/versions-and-deployments/version-urls/)）。Enabled だったら Disable を押す。**All traffic** の Access はこの URL も守る。
- ログアウトは `https://physlearn.<subdomain>.workers.dev/cdn-cgi/access/logout`。

## 9. （任意）main への push で自動で載せる

7 段目が済み、`site/wrangler.jsonc` が GitHub の `main` に入っていることが前提。

1. **Workers & Pages** > `physlearn` > **Settings** > **Builds** > **Connect**。
2. GitHub で Cloudflare Workers & Pages の App を入れるときは、**Only select repositories** でこのリポジトリだけを選ぶ（[GitHub integration](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/github-integration/)）。
3. 次のように入れる（[Configuration](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)）。

   | 項目 | 値 |
   | --- | --- |
   | **Git branch** | `main` |
   | **Root directory** | `site` |
   | **Build command** | `npm run build && npm run check:links` |
   | **Deploy command** | `npx wrangler@4.177.0 deploy` |
   | **Build variables and secrets** | `NODE_VERSION` = `24`、`ASTRO_TELEMETRY_DISABLED` = `1`（`SITE_BASE` は足さない） |

4. **Settings** > **Build** > **Branch control** で、**Enable Preview Builds** のチェックを外す。付いていると、`main` 以外のブランチへの push でもプレビューの URL ができる（[Build branches](https://developers.cloudflare.com/workers/ci-cd/builds/build-branches/)）。4 段目の **All traffic** の Access はプレビューも守るが、要らない物は作らない。
5. 小さい変更を push する。ビルドのログに `sync-docs:` の行が出て、8 段目がもう一度通ることを確かめる。

知っておくこと。

- `main` への push は、確認なしで公開される。GitHub Actions の CI が落ちても、Cloudflare のビルドは別に動く。
- `site/` の外の `doc/` をビルドから読める（リポジトリ全体が取得される）ことは、公式文書に明記を見つけていない【未確認】。5 の手順で確かめる。
- ビルドは無料で月 3,000 分まで（[Limits & pricing](https://developers.cloudflare.com/workers/ci-cd/builds/limits-and-pricing/)）。

## 人を足す・外す

- **足す**: **Zero Trust** > **Access controls** > **Policies** > `physlearn-readers` の **Edit** で、**Emails** に足して **Save**。
- **外す**: 次の 3 つを順にする（[Seat management](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/seat-management/)）。
  1. ポリシーの **Emails** から消す。
  2. **Zero Trust** > **Team & Resources** > **Users** でその人を選び、**Action** > **Revoke**（ログイン中の状態を切る）。
  3. 同じ画面で **Action** > **Remove users**（人数の枠を空ける）。

## 止める・消す

- **いったん止める**: **Workers & Pages** > `physlearn` > **Settings** > **Domains & Routes** の `workers.dev` で **Disable**。`site/wrangler.jsonc` の `workers_dev` も `false` にする。しないと次のデプロイで戻る（[Disabling workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/#disabling-workersdev)）。
- **消す**: 9 段目をしていたら、先に **Settings** > **Builds** で接続を外す。それから `site/` で `npx wrangler@4.177.0 delete`【未実行】。
- **Protect all Workers は、Worker を消した後に外す。** 先に外すと公開される。

## 費用が掛かる条件

2026-12-23 の時点で、この使い方は 0 円の範囲。

| 物 | 無料の範囲 | 超えると |
| --- | --- | --- |
| 静的ファイルの配信 | 回数の制限なし、無料（[Billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)） | この構成は Worker のコードを持たないので、掛からない |
| ファイル | 20,000 個、1 個 25 MiB まで（[Limits](https://developers.cloudflare.com/workers/platform/limits/#static-assets)）。今は 200 個未満 | 有料プランが要る |
| Access の人数 | 50 人まで。一度ログインした人は、外すまで 1 人と数える | Pay-as-you-go は 1 人あたり月 7 ドル（[料金表](https://www.cloudflare.com/plans/zero-trust-services/)） |
| 自動ビルド | 月 3,000 分 | 有料プランは月 6,000 分、超えた分は 1 分 0.005 ドル |
| 独自ドメイン | 使わなければ 0 円 | ドメインの登録料が掛かる |

## 限界

- **GitHub のリポジトリは公開のまま。** サイトの原文（`doc/`）は、GitHub で誰でも読める。この手順が制限するのは、Cloudflare 上のサイトだけ。
- **リポジトリを非公開にすると、変わることがある。**
  - GitHub Actions は公開リポジトリでは無料。非公開では、GitHub Free の枠（月 12 ドル分の計算。標準の Linux なら 1 分 0.006 ドルなので約 2,000 分）から引かれる。支払い方法が無ければ、使い切ると止まる（[GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)、2026-12-23 確認。約 2,000 分は割り算した値）。
  - サイトからコード（`src/`、`cad/` など）へのリンクは GitHub を指す。権限の無い読者には開けなくなる。
  - すでに取得された写しや fork は消せない。
- **ライセンス。** `doc/` の文章と図は CC BY 4.0（[LICENSE.md](../LICENSE.md)）。サイトを限定公開にしても、読んだ人は出典を示せば再配布できる。一度出した利用の許可は取り消せない（[CC BY 4.0 の 2 条 (a)(1)](https://creativecommons.org/licenses/by/4.0/legalcode) の "irrevocable"）。

## 困ったとき

| 症状 | 原因と対処 |
| --- | --- |
| ログインなしで本番の URL が開く | Access が **Previews only** になっている。**All traffic** に変える。直るまで `workers.dev` を **Disable** する |
| 番号のメールが届かない | ポリシーの **Emails** の打ち間違い、または迷惑メールの仕分け。差出人は `noreply@notify.cloudflare.com` |
| ログイン方法に番号の欄が無い | アプリケーションのログイン方法に **One-time PIN** が入っていない（6 段目の 3） |
| 招いた人が Cloudflare のアカウントを求められる | 同上 |
| 自動ビルドが名前の不一致で失敗する | ダッシュボードの Worker の名前と、`wrangler.jsonc` の `name` を同じにする |

## 確かめていないこと

- 画面の項目名と並び。実際の画面は見ていない。
- ログイン、デプロイ、Access の設定、`curl` の応答。どれも実行していない。
- Worker が無いアカウントで **Protect all Workers** のカードが出るか。
- 自動ビルドが `site/` の外の `doc/` を読めるか。fork からの pull request でプレビューができるか。
- wrangler には新しい CLI `cf` を勧める表示が出る。この手順は wrangler のままで書いた。`cf` は試していない。
