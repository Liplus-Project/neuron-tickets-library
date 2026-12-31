# 共通ホームと旧名からの移行の要求仕様

## 目的

同じ PC の同じユーザーで動く AI が、クライアントの種類によらず同じデータベースを使えるようにする。旧名 Neuron Graph RAG（NGR）で動いていた環境が、手作業なしで Neuron Tickets Library（NTL）へ移れるようにする。

## 要求

### データの場所

- **R-1** MCP サーバーと、データベースを使う CLI は、データベースの場所を「引数、環境変数、`~/.ntl/config.json`、既定の `~/.ntl/db/knowledge.db`」の順で決める。
- **R-2** ファイルのデータベースは、同じ PC の複数のプロセスから安全に読み書きできる設定で開く。
- **R-3** 既にあるデータベースを、自動で統合したり、別の場所のデータで上書きしたりしない。別の場所の物は、元、移す先、控えを全部明示した一回の操作でだけ写せる。
- **R-4** 移していない古いデータがあるときは、新しい空のデータベースを黙って作らず、移行を求めて止まる。

### 旧名からの移行

- **R-5** 製品名は Neuron Tickets Library（NTL）とする。旧名の環境のデータの場所 `~/.ngr` は、一度だけ `~/.ntl` へ移す。
- **R-6** 移すときは、削除もコピーもせず、名前だけを変える。両側に同じ名前の物があれば、両方を残して止まる。
- **R-7** 環境変数、MCP のサーバー名、チケットの番号、契約文字列は新しい名前にし、旧名の物も受け付ける。
- **R-8** コマンドは `neuron-tickets-library` と `neuron-tickets-library-mcp`、短い別名は `ntlib` と `ntlib-mcp` とする。単独の `ntl` と `ngr` は置かない。
- **R-9** 記録した実測の証拠と、データの中のキーは、旧名のまま書き換えない。

## 適用範囲

- 共有できるのは、同じ PC、同じ OS ユーザーの、手元のファイルだけ。ネットワークドライブ、クラウド同期のフォルダ、離れた場所への配置は保証しない。
- 解決の順、移行の手順、止まり方、控えの場所の正本は[共通ホーム仕様](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/shared-home.md)。操作は [Windows 版の導入・更新・削除](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/guides/windows-installation.md)にある。
- コアのライブラリの既定は `:memory:` のままにする。R-2 の設定はファイルのデータベースだけに掛ける。
- R-3 の「自動で動かさない」には、R-5 の `~/.ngr` の移動を含めない。`~/.ngr` は、既定の場所を使う起動のときに、データベースごと移る。
- `config.json` で選ぶ強化の設定と接続は[共有ローカル MCP](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-local-mcp.md)、登録とインストーラーは [Windows 版の配布と登録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md)、チケットの番号は[共有チケット型ナレッジベース](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md) R-1 が定める。

## 合格条件

- **R-1** `config.json` の相対パスは `~/.ntl` から数える。作業フォルダによらない。
- **R-2** WAL と 5 秒の待ち時間を使う。二つの書き手は順番に書ける。
- **R-3** 元の整合性を確かめてから、SQLite の backup API で控えと移す先を作り、それぞれを検査する。控えか移す先が既にあれば、何も書かない。元は変えない。
- **R-4** 旧 `~/.ngrdb/knowledge.db` が残っている間は、既定の場所での起動を拒否し、`--migrate-home --confirm-stopped` を求める。
- **R-5** 旧 NGR のクライアントかトレイが動いている間は移さず、どのプロセスかを示して停止を求める。移した後の起動では何もしない。
- **R-6** 例外は、止まった旧版の lock とログだけで、同じ名前があれば脇のフォルダへよける。`config.json` の中の `~/.ngr` を指す絶対パスは書き換え、元の内容を控えに残す。
- **R-7** 環境変数は `NTL_*` を読み、無ければ `NGR_*` を読む。MCP のサーバー名は `ntl-shared`。契約文字列は次のとおりで、旧い側を受け取っても新しい側で返す。

  | 用途 | 今 | 受け付ける旧名 |
  | --- | --- | --- |
  | MCP の tool | `ntl.mcp.feedback/v1` | `ngr.mcp.feedback/v1` |
  | 判断のグラフの書き出し | `ntl-judgment-graph/v2`（読み込みは `/v1` も） | `ngr-judgment-graph/v1`・`/v2` |
  | Windows 版の manifest | `ntl.windows-package/v1` | `ngr.windows-package/v1` |

- **R-9** 対象は `docs/records/` の実験・観測の記録、`tests/evidence/`、`tests/fixtures/` と、判断の ID の `neuron-graph-rag:`。

## 確認方法

- **R-1〜R-3** [`DatabaseHomeTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_database_home.py) と、[`SharedHomeTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_shared_home.py) の `test_precedence_relative_json_and_working_directory`。
- **R-4** [`SharedHomeTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_shared_home.py) の `test_legacy_default_refuses_shadow_database_and_explicit_database_is_preserved` と、同じクラスの移行のテスト。
- **R-5・R-6** [`LegacyHomeMigrationTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_rename_transition.py)。
- **R-7** [`LegacyEnvironmentTest`・`TicketPrefixTest`・`LegacyContractTest`・`LegacyRegistrationTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_rename_transition.py)。
- **R-8** [`RuntimeWheelTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_runtime_wheel.py)。
- インストールした `NTL.exe` での二つの移行は、[Windows 版の smoke test](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/windows_package_smoke.py) で見る。

## 実現

- [データベースの場所と写す操作](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/database_home.py)、[その道具](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tools/migrate_database.py)
- [中央設定と環境変数](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/user_config.py)
- [ホームの移行](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/home_migration.py)
- [コマンドの名前](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/pyproject.toml)
