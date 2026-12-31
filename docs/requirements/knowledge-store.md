# 知識の保存と期限切れの要求仕様

## 目的

検索の対象になる文書と、文書どうしの関係を、確からしさや出典と一緒に手元の SQLite に残す。長く使われない文書は、利用者が選んだ時だけ片付けられるようにする。

## 要求

- **R-1** 利用者が文書を取り込むときは、本文、metadata、知識の確信度を持つノードとして保存する。
- **R-2** 取り込むときに出典（`metadata.node_provenance`）を付けられる。形が違う出典は、何も保存せずに拒否する。
- **R-3** 同じノードを取り込み直すときに出典を省けば、今ある出典を残す。出典を書けば、全体を置き換える。
- **R-4** 文書どうしの関係は、種類の付いた有向エッジとして保存し、結合の重みと事実性を別々の値で持つ。
- **R-5** ノードごとに、最初に取り込んだ時刻と、最後に成功して使われた時刻を持つ。検索に当たっただけでは、使われた時刻を進めない。
- **R-6** 利用者が日数を指定して明示的に実行したときだけ、その日数より長く使われていないノードを削除する。自動では削除しない。途中で失敗したら全体を元に戻す。
- **R-7** 期限切れの操作は、削除せずに対象だけを見ることができる。

## 適用範囲

- 対象は検索用のノードとエッジ。チケットは[共有チケット型ナレッジベース](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md)、判断は[判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md)が定める。判断のノードは期限切れの対象にしない。
- 公開 API は特定のデータ源に依存しない。本文と metadata の中身は、呼び出し側が決める。
- 出典の `writer` は自己申告で、認証済みの身元ではない。URL の先があるかどうかは確かめない。
- 出典について、古いノードへの推測での補完、判断の `metadata.provenance` の変更、時刻の更新、schema の移行は行わない。
- 出典を付けて取り込めるのは Python API だけ。MCP には取り込みの tool が無い。MCP の返し方は [Optional MCP Feedback Interface](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/optional-mcp-interface.md#ノードの出典metadata) に書いてある。
- 確信度と事実性は「正しさ」の側、重みは「使われ方」の側の値で、混ぜない。確信度は保存して結果に添えるだけで、順位には使わない。

## 合格条件

- **R-1** ファイルのデータベースを開き直しても、ノード、エッジ、検索と成功の記録が残っている。確信度は 0 から 1 で、ID か本文が空なら拒否する。metadata は、出典を除いて取り込み直した内容で置き換わる。
- **R-2** 出典は、空でない文字列 `writer` と、1 件以上の URL の配列 `source_refs` の二つだけを持つ object とする。URL は `https://github.com/{owner}/{repo}/issues/{正の整数}` か `/pull/{正の整数}` で、末尾の `/` はあってもよく、query と fragment は不可。`null`、空の object、余分なキーも拒否する。
- **R-3** API が返すノードは、その書き込みで保存した内容と一致する。同時に別の書き手が出典を書いていても、省略した側は書き込みの順番を待ち、その時点の出典を残す。
- **R-4** 重みは 0 以上、事実性は 0 から 1。両端のノードが無いエッジ、種類が空のエッジは拒否する。
- **R-5** `created_at` は取り込み直しても変わらない。`last_used_at` は成功の記録と、source-use の `used` でだけ進み、`selected` と `validated` では進まない。古い時刻の記録が後から届いても戻らない。列の無い古いデータベースは、開いたときに列を足し、`created_at` をその時の時刻で埋める。
- **R-6** `last_used_at`（使われたことが無ければ `created_at`）が指定の日数より古いノードを、一つの `BEGIN IMMEDIATE` トランザクションで消す。そのノードのエッジ、活性、検索結果、source-use、成功と結果の記録、エッジに付いた feedback の記録も一緒に消える。検索の入口は検索のたびにノードから計算するので、消したノードは次の検索に出ない。取り付け済みの shortlist cache からは、確定した後に同じノードを除く。同期していない cache は古い物として検索を失敗させる。
- **R-6** CLI は `expire-nodes --older-than-days <日数>`。日数は正の有限の数だけを受け付ける。存在しないデータベースは作らずに、使い方のエラーで終わる。
- **R-7** `--dry-run`（API では `dry_run=True`）は対象の一覧だけを返し、ノードを消さない。

## 確認方法

- **R-1・R-4** [`PersistenceTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_nodes_edges_and_history_survive_reopen`。値の範囲の拒否を直接確かめるテストは無い。
- **R-2・R-3** [`NodeProvenanceTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_node_provenance.py)。同時の書き込みは `test_omitted_key_waits_for_concurrent_writer`。
- **R-5** [`NodeUsageClockTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_node_expiry.py) と `LegacyDatabaseMigrationTest`。
- **R-6・R-7** [`NodeExpiryTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_node_expiry.py) と `ExpireNodesCliTest`。

## 実現

- [保存と schema](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/storage.py)
- [取り込みと期限切れの API](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/engine.py)
- [CLI](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/cli.py)
