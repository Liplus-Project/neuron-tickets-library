# Windows 版の導入・更新・削除

## 選ぶ版と導入

v0.3.3 は共通ホーム対応の配布候補。通常は `NTL-<version>-windows-x64-cpu-setup.exe` を選ぶ。
NVIDIA GPU、対応 driver、固定モデルを配置して CUDA 検索を使う場合は CUDA 版を選ぶ。
通常検索と共有 MCP は CPU 版で動く。モデル weight はどちらにも含まれない。

EXE と同名の `.sha256` を取得し、PowerShell の `Get-FileHash <EXE> -Algorithm SHA256` で比較する。
EXE は未署名。SHA-256 は配布元の身元を証明しない。インストールに管理者権限、Python、checkout、
Visual C++ Redistributable の別途導入は不要。同梱の x64 VC runtime 4 DLL を使う。

セットアップでは NTL と Microsoft Visual C++ runtime の条項を確認して進める。
無人導入は `/ACCEPTVCRUNTIME=yes` で同意を明示する。無い場合は何も変えずに止まり、`/SUPPRESSMSGBOXES` が無ければ理由を表示する。既定の導入先は
`%LOCALAPPDATA%\Programs\Neuron Tickets Library`。ライセンスは **Licenses and notices** または
`licenses/README.txt` にあり、`licenses/manifest.json` に文書・DLL の SHA-256 と出自を記録する。
Windows PowerShell 5.1 と WMI を初回共有本体・トレイ起動に使う。
ログイン時自動起動や Windows Service 登録は追加しない。

## 共通 MCP 登録

登録は日本語の **MCP の登録** 画面で行う。開く入口は二つ。

- セットアップの完了画面で登録画面を開く項目を選ぶ。
- NTL のトレイアイコンのメニューから **MCP の登録...** を選ぶ。席を足したときや Codex を入れ直したときは、ここからやり直す。

スタートメニューには登録用の項目を置かない（v0.5.0 の **Configure MCP clients** はセットアップが消す）。
画面では登録する AI を選び、**登録** を押す。結果は登録できたもの・できなかったものと理由を一つの画面で示す。

- Codex: ユーザーの Codex `config.toml`。同じローカル Codex ホストの CLI と Codex / ChatGPT Desktop が共有する。
- Claude Code（このユーザーの全プロジェクト）: ホームの `.claude.json` の user scope。
- Claude Desktop: 通常版と Store 版の実在設定。見つかった設定すべてに登録する。
- Claude Code（プロジェクトごと）: 選んだフォルダの `.mcp.json`。

各登録には導入 EXE と `--shared` だけを書く。Codex は token 等を `env_vars` の変数名で透過指定し、
値を TOML へ保存しない。Codex CLI や Claude CLI は使わず、設定ファイルを直接書く。
他サーバーと他の設定はそのまま残し、既存の `ntl-shared` と旧名 `ngr-shared` は置き換える。
変更前の設定ファイルは `%USERPROFILE%\.ntl\backups\clients` に退避する。
自動で書き換えられない形（Codex の `[mcp_servers]` 内のインライン定義など）は書かずに理由を示す。
project 登録は `${NTL_MCP_EXE} --shared` を使う。共有する `.mcp.json` を使うマシンには NTL とそのマシンの `NTL_MCP_EXE` が必要。

AI やスクリプトからはコマンドで登録する。確認の質問は出さない。

```powershell
NTL.exe --configure-clients --codex --claude-project D:\path\to\project
NTL.exe --configure-clients --status
```

`--codex`、`--claude-user`、`--claude-desktop`、`--claude-project <DIR>`（複数可）を組み合わせる。
一つでも失敗すると終了コード 1 を返し、失敗したものと理由を標準エラーに出す。引数なしで実行すると登録画面を開く。

Claude Desktop 通常版は公式の `%APPDATA%\Claude\claude_desktop_config.json`。
Store 版は `%LOCALAPPDATA%\Packages\Claude_*\LocalCache\Roaming\Claude` の実在ファイルを探す。
パッケージ ID は固定しない。設定と再起動条件は [MCP 公式ガイド](https://modelcontextprotocol.io/docs/develop/connect-local-servers)、
user scope は [Claude Code 公式仕様](https://code.claude.com/docs/en/mcp#user-scope)、
同じ Codex ホストの共有は [OpenAI 公式仕様](https://learn.chatgpt.com/docs/extend/mcp) に基づく。
クラウドの ChatGPT チャットは今回のローカル登録対象に含まれない。

初回登録は `~/.ntl/config.json` を `{}` で非上書き作成する。
未設定なら DB は `~/.ntl/db/knowledge.db`、port は 8765、CUDA は無効。
CUDA を有効にする例は次のとおり。CUDA を使わない場合は CUDA 項目を省く。

```json
{
  "port": 8765,
  "cuda_cache": "cache/shortlist.db",
  "cuda_e5_snapshot": "D:/models/e5",
  "cuda_v2_m3_snapshot": "D:/models/v2-m3",
  "cuda_device": 0
}
```

JSON の相対 path は `.ntl` 基準。DB、port、CUDA は CLI > `NTL_DATABASE` / `NTL_PORT` /
`NTL_CUDA_*` > JSON > 既定値。起動・停止・トレイ再開が同じ resolver を使う。
中央設定を変更する前に全クライアントとトレイを終了する。
固定モデルの配置は [CUDA ガイド](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/guides/cuda-shortlist-retrieval.md) に従う。モデルはインストーラー更新対象に含まれない。

秘密 token はユーザー環境変数 `NTL_MCP_HTTP_BEARER_TOKEN` にだけ生成・保持する。
設定時に Explorer へ環境変更を通知する。既に起動している全クライアントと起動元の端末を終了し、
スタートメニューから開き直す。環境通知が失敗した場合はサインアウト後に開き直す。
token は JSON、起動引数、診断ログに保存しない。

## Neuron Graph RAG（v0.4.x 以前）からの更新

v0.5.0 で名前が Neuron Graph RAG（NGR）から Neuron Tickets Library（NTL）に変わった。
同じ AppId のため、セットアップは旧版を上書きで更新し、アプリ一覧の項目は一つのまま残る。

1. 全 MCP クライアントを終了し、旧トレイの **Exit** で本体とトレイを終了する。
2. NTL のセットアップを実行する。導入先は `%LOCALAPPDATA%\Programs\Neuron Tickets Library` になり、
   旧導入先 `%LOCALAPPDATA%\Programs\Neuron Graph RAG`（`NGR.exe`）とその Start メニュー項目は削除される。
   旧 `NGR.exe` が動いていればセットアップが終了を求める。
3. 完了画面の登録画面を開く項目を選んだまま終え、開いた画面で登録する。旧 `ngr-shared` の登録は旧 `NGR.exe` を指して
   いるため、`ntl-shared` へ登録し直す。登録処理は旧登録をバックアップしてから置き換える。
   後からでもトレイの **MCP の登録...** で同じことができる。
4. クライアントを開き直す。最初の共有 MCP 起動で `~/.ngr` が `~/.ntl` へ移る。旧 NGR が動いていれば
   移さずに停止を求めるので、終了してから開き直す。`NTL.exe --migrate-home --confirm-stopped` でも移せる。

token は `NTL_MCP_HTTP_BEARER_TOKEN` を使う。未設定なら登録処理が旧 `NGR_MCP_HTTP_BEARER_TOKEN` の値を引き継ぐ。
旧 `NGR_MCP_EXE` が残っていれば新しい `NTL.exe` を指すように更新するため、旧 `${NGR_MCP_EXE}` の
project 登録もそのまま起動できる。移行期間中、NTL は `NTL_*` が無いときに旧 `NGR_*` も読む。

## v0.2.1 以前からの移行

旧 DB は `~/.ngrdb/knowledge.db`。未移行の旧 DB がある状態では、新しい空 DB を作る既定起動を拒否する。
運用先は移行後の `.ntl/db`。残る `.ngrdb` は復旧用旧データであり、新版はそこへ接続しない。
旧版の EXE を再起動しない。

1. 全 MCP クライアントを終了し、旧トレイの **Exit** で本体とトレイを終了する。
2. v0.3.0 以降のセットアップでプログラムを更新する。DB をインストーラーで移動しない。
3. 新 EXE を `NTL.exe --migrate-home --confirm-stopped` で実行する。
4. 整合性確認済み `.ntl/db/knowledge.db` と `.ntl/backups/legacy-knowledge.db`、完了記録を確認する。
5. トレイの **MCP の登録...** で既存入口を退避して共通登録へ切り替え、クライアントを開き直す。

稼働中 NTL、SQLite writer、既存移行先、破損、移行中の再起動は拒否する。
コピーや設定保存が失敗した場合は旧 DB とコピーを保持し、`home-migration.pending` で新規起動を止める。
原因を解消して同じコマンドを再実行する。`home-migration.json` が再開位置を持つ。
移行先や退避を手で編集した場合は上書きせず停止するため、全ファイルを保持して内容を確認する。
移行成功後の DB 編集は通常利用として許可する。
`--database`、`NTL_DATABASE`、JSON `database` の利用者管理 DB は自動移行しない。
その DB は `python tools/migrate_database.py --source <旧DB> --destination <新DB> --backup <退避>`
で別途退避・確認し、中央 JSON の `database` に選択した絶対 path を設定する。

## 運用・更新・削除

各 stdio proxy は `127.0.0.1` の一つの本体と DB を使う。
**Stop and release GPU** で停止、**Resume** で同じ設定を再開、**Exit** で終了して次回接続の自動起動へ戻す。
管理ログ、paused、lock、トレイ marker、更新設定・取得物は `.ntl` 内。
中央ファイルなしの旧明示 DB 登録では、旧監視入口に対応する一時的な `.ngrdb` marker hard-link を作り、トレイ終了時に消す。

更新の size / SHA-256 検証付き取得は [更新ガイド](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/guides/windows-verified-updates.md) を参照する。
導入先の初期値は今 NTL が入っている場所になるので、そのまま進めて同じ導入先へ更新する。AI クライアントが動いたままでも、セットアップが共有 NTL の接続とトレイを終了してから入れ替える。
終了する接続の件数はインストール前の確認画面に出る。更新が終わったら、Claude Code / Codex などの AI クライアントを再起動する。
DB、token、cache、モデルを削除しない。
更新時はプログラム領域 `_internal` 直下の `neuron_tickets_library-*.dist-info` だけを除去し、新しい配布 metadata を配置する。他の Python 配布物、ユーザーの `.ntl`、DB、モデル、token、native MCP 設定は削除対象に含めない。旧 metadata を手動で退避する必要はない。
更新後は `NTL.exe --version` と導入先の `package-manifest.json` の `version` が一致することを確認する。取得物を自動実行しない。

削除は全クライアントとトレイ終了後、Windows の **インストールされているアプリ** から実行する。
`.ntl`、復旧用 `.ngrdb`、明示 DB、モデル、token / `NTL_MCP_EXE` 環境変数、native MCP 登録は残る。
不要な登録とデータはバックアップを確認して利用者が個別に削除する。

## NTL アイコン

通知領域と配布版 `NTL.exe` は青紫のネットワーク画像を表示する。ソースや wheel の更新だけでは実行中のコントローラーやインストール済み EXE の表示は変わらない。配布版ではアイコンを含む新しいインストーラーを導入し、次のコントローラー起動から反映する。
