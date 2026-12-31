# NTL 共通ホーム仕様

NTL のユーザー設定の正本は `~/.ntl/config.json`。新しい既定 DB は
`~/.ntl/db/knowledge.db`、共有本体・トレイの lock、paused、marker、ログ、
更新設定・取得物、登録前の退避は `~/.ntl` に置く。
旧版 v0.2.1 の `.ngrdb` と凍結済み実験仕様は旧版の記録として維持する。

CLI > 環境変数 > 中央 JSON > 既定値の順で DB、port、CUDA を解決する。
JSON の相対 path は `.ntl` 基準。CUDA は三つの path が揃ったときだけ有効。
不正 JSON、不明な項目、型・範囲の誤りは起動を拒否する。
token はユーザー環境変数のみから読む。JSON、起動引数、ログへ保存しない。

共有 HTTP サービスの feedback policy は中央 JSON だけから読み、CLI と環境変数では上書きしない。
`soft_start_feedback_reinforcement`（boolean）、`soft_start_feedback_ratio`、`confirmation_decay_ratio`
（有限の `0 < value < 1`）、`outcome_driven_feedback_deactivation`（boolean）、
`sibling_feedback_normalization`（有限の `0.0 <= value <= 1.0`）を受け付ける。
soft-start は二つの ratio を必須とし、ratio と deactivation は soft-start なしでは拒否する。
sibling normalization は soft-start と独立に指定できる。
単体 stdio CLI と同じ規則であり、confirmed-only と evidence quorum は JSON 項目に含めない。
項目なし、`false`、sibling normalization `0` は default-off。
有効値は共有サービスの `EngineConfig` と identity の `config.feedback` に入り、
MCP `search` の effective-config provenance に現れる。設定を変えたら共有サービスを停止してから再接続する。

MCP 説明文の運用ルール表示件数は `operating_rule_limit` で指定する。既定は10件で、0で表示を無効にできる。単体 stdio と共有 HTTP サービスは起動時に中央 JSON から値を読み、共有サービスの identity は既定値と異なる場合に `config.operating_rule_limit` を返す。上限を変更したときは共有サービスを停止してから再接続する。チケット側の印や題の変更はサービスの再起動なしで次の接続に反映される。

旧 `.ngrdb/knowledge.db` が存在する未移行環境では既定起動を拒否する。
`--migrate-home --confirm-stopped` は利用者が全クライアントと旧トレイを終了した後に
実行する。実行中の NTL 本体・トレイ・プロキシおよび SQLite 書込みロックを検出した場合は拒否する。
SQLite backup API で整合性確認済みの退避と新 DB を非上書きで作成し、
再開用記録を保存してから設定を切り替える。旧 DB は復旧用に保持する。
成功記録により旧 DB と運用 DB を区別し、旧 DB は以後の運用に使わない。
設定保存失敗は旧 DB、退避、新 DB と再開記録を保持し、同じコマンドで再試行する。
未記録の移行先競合やコピー後の DB 変更は拒否する。明示 DB は自動移行しない。

Windows の MCP 登録（#373）は NTL に統合し、別アプリを置かない。
人向けの入口は日本語の登録画面で、トレイの「MCP の登録...」とインストーラーの完了画面が同じ画面
（`NTL.exe --configure-clients` を引数なしで起動）を開く。スタートメニューの登録項目は置かず、v0.5.0 の項目はセットアップが消す。
画面は Codex 共通、Claude Code user scope、Claude Desktop、Claude Code project scope（フォルダ選択）を
一つの画面で選んで確定し、各 AI の登録結果（成功、失敗と理由）を示す。黒いコンソールの y/N の質問は使わない。
AI とスクリプト向けの入口は同じコマンドの引数（`--codex`、`--claude-user`、`--claude-desktop`、
`--claude-project <DIR>`、`--status`）で、確認の質問を出さず、失敗があれば終了コード 1 を返す。
各 native 登録には実行ファイルと `--shared` の入口だけを置き、設定ファイルを直接書く（Codex CLI・Claude CLI に依存しない）。
他サーバーと他の設定を保持し、既存の `ntl-shared` と旧名 `ngr-shared` は `.ntl/backups/clients` に退避してから置き換える。
Codex では旧 `ngr-shared` のテーブル（下位テーブルを含む）も消す。書き換え後の内容を検証し、
他サーバー・他設定が変わる場合や自動で書き換えられない形の場合は書かずに理由を示す。
登録済み引数と秘密値は表示しない。
Claude Desktop は公式の `%APPDATA%/Claude` と実在する Store パッケージの
`LocalCache/Roaming/Claude` を調べ、見つかった設定すべてに登録する。

## 旧名 NGR からの移行（#361）

旧名 Neuron Graph RAG のホーム `~/.ngr` は `~/.ntl` へ一度だけ移す。
共有 MCP（`--shared` / `--http` / `--stop`）と stdio server は、既定 DB を使う起動のときに最初に移す。
明示 DB（`--database`、`NTL_DATABASE`、旧 `NGR_DATABASE`）の起動は移さない。
`--configure-clients` は設定を書く前に移す。`--migrate-home --confirm-stopped` も同じ移動を行う。
旧 NGR の本体・トレイ・プロキシ（`NGR.exe`、`neuron_graph_rag_mcp`）が動いている間は移さず、停止を求めて起動を止める。
止めるときは、残っているプロセスを実行ファイル名と PID で示す（コマンドラインは秘密値を含みうるので示さない）。`--migrate-home` の失敗も理由を表示する。
NTL のプロセスは `~/.ngr` を開かないので、移動を止めない。
移動は `~/.ngr` の各項目を `~/.ntl` へ名前の変更で移すだけで、削除もコピーもしない。
途中で止まっても次の起動で残りを移す。記録は `~/.ntl/legacy-home-migration.json`。
同じ名前が両側にある場合は両方を残して止める。ただし停止済みの旧ランタイムの lock とログ
（`shared-local-mcp-*`、`*.lock`）は `~/.ntl/legacy-runtime/` へ退ける。
`config.json` の path のうち `~/.ngr` 以下を指す絶対 path は `~/.ntl` 以下へ書き換え、元の内容を
`backups/config.before-legacy-home-migration.json` に残す。
`.ngrdb` 移行の完了記録が旧ホームを移行先として記録していても、移動後は完了として扱う。
未移動の `~/.ngr` がある間、既定 DB と中央 JSON の DB への解決は拒否する。
`.ngrdb` 移行（`--migrate-home`）のプロセス検出は NGR と NTL の両方の名前を対象にする。

環境変数は `NTL_DATABASE`、`NTL_PORT`、`NTL_CUDA_*`、`NTL_MCP_HTTP_BEARER_TOKEN`、`NTL_MCP_EXE` を読む。
新しい名前が無いときは旧 `NGR_*` を読む。

インストーラーはユーザー DB と native MCP 設定を自動で切り替えない。
利用者は検証済みの配布物を導入し、停止・退避・明示移行・登録の順で切り替える。
