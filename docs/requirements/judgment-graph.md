# 判断の記録の要求仕様

## 目的

AI のセッションが下した判断を、理由、出典、ほかの判断との関係と一緒に残し、別のセッションが今も有効な判断だけを引けるようにする。

## 要求

- **R-1** 判断の記録庫では、判断ごとに変わらない ID、版、有効かどうか、出典、種類の付いた関係を SQLite に持ち、これを機械が読む正本とする。
- **R-2** 追加、更新、置き換え、しまう、戻す、完全な削除は、専用の操作を通す。古い版を前提にした変更、無い相手への関係、途中までの更新、同じ判断の二重の置き換えは、全体を失敗させる。
- **R-3** しまう（archive）ことと完全な削除を分ける。しまった判断は普段の検索から外れるだけで、記録は残る。完全に削除できるのは、しまってあり、ほかから参照されていない判断だけとする。
- **R-4** 今の判断のグラフを、同じ中身なら同じ出力になる形で書き出し、まとめて読み込める。データベースの控えを作り、壊れていないことを確かめて戻せる。
- **R-5** 判断だけを探す、一件を開く、関係をたどる操作を用意する。どれも、成功しても失敗しても保存した物を変えない。
- **R-6** MCP の `search_judgments` と `traverse_judgments` は、同じ本文を二重に返さない。本文を省いた応答も選べるが、既定にはしない。`get_judgment` は保存した出典をそのまま返す。
- **R-7** 関係の種類の意味を、版と出典を持つ登録簿で共有する。知らない種類や、使わなくなった種類は注意を返すだけで、書き込みは拒否しない。
- **R-8** Li+ と NTL の Decision Structure の Wiki から、索引に載った判断だけを、新しい専用のデータベースへ取り込める。曖昧な所や足りない物があれば、何も残さずに失敗する。

## 適用範囲

- NTL 自身の Decision Structure の正本は GitHub Wiki である。記録庫へ取り込んだ NTL 自身の判断は写しとして扱い、取り込みで正本を切り替えない。境目は [Decision Structure](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/Decision-Structure.md#source-of-truth-boundary) が定める。
- 細目の正本は、保存・操作・読み取り・登録簿が [Canonical SQLite judgment graph](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/canonical-sqlite-judgment-graph.md)、tool の応答が [Optional MCP Feedback Interface](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/optional-mcp-interface.md)、最初の取り込みが [Decision Wiki pilot migration](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/decision-wiki-pilot-migration.md)、後からの差分の取り込みが[差分取り込みの仕様](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/decision-wiki-incremental-import.md)。
- 判断の読み取りを足しても、既存の `search`、強化、`write_judgment`、ライブラリの既定は変えない。
- 自動の推論、推論した関係の保存、分類体系、OWL / RDF / JSON-LD、問いの言い換えは含めない。関係の種類の意味を、検索のスコア、強化、活性につなげない。

## 合格条件

- **R-2** 更新、置き換え、しまう、戻す、完全な削除は、読んだ版の番号を条件にする。一つの後継は、複数の有効な判断を一度に置き換えられる。一つの判断を置き換えた後継は一つだけになる。置き換えられた判断は戻せない。
- **R-5** 検索は有効な判断だけを返し、しまった物は明示したときだけ含める。リポジトリで絞れる。関係をたどる操作は、種類、向き（出る / 入る / 両方）、1 から 32 の hop 数を受け、輪になっていても止まり、いつも同じ順で返す。一件を開く操作は、しまった判断も返す。
- **R-6** 省くのは、出典の `page_body` が `rationale` と同じときの `page_body` だけ。`include_body=false` は、ID、要約、有効かどうか、関係だけを返す（検索ではスコアと説明も残す）。tool の説明は、「ずれなし」「該当なし」と結論する前と判定する前に、`get_judgment` で本文を読むよう求める。コアのライブラリの戻り値は変えない。
- **R-7** 最初から登録してある種類は `depends_on`、`refines`、`supersedes`、`conflicts_with`、`informs` の五つで、意味は [Decision Structure](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/Decision-Structure.md#edge-vocabulary) と同じ。新しい関係には、書いた時点の意味の版を結び付ける。知らない種類は版なしで保存し、後で登録しても、さかのぼって結び付けない。登録と改訂は、読んだ版の番号を条件にする。書き出し、控え、検査は、登録簿の版と結び付きも扱う。
- **R-8** 既にある出力は上書きしない。Wiki、今の検索用データベースは読むだけにする。取り込んだ判断は、リポジトリの名前を付けた ID、ページの本文、URL、リポジトリ、取得した commit、索引の状態、関係を持つ。NTL の判断の ID は、改名の前の `neuron-graph-rag:` を使い続ける。索引のリンクが新旧どちらのリポジトリ名でも同じ判断として読み、改名の前に取り込んだ記録庫へ取り込み直しても判断を二重にしない。

## 確認方法

- **R-1〜R-4** [`JudgmentGraphTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_judgments.py)。後から取り込んだ判断の置き換えは [`StoredSuccessorTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_late_supersession.py)。
- **R-5** [`JudgmentGraphTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_judgments.py) の `test_read_api_search_get_filters_and_never_mutates` と `test_read_api_traversal_is_filtered_cycle_safe_and_deterministic`。MCP では [`MCPAdapterTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_mcp_adapter.py) の `test_judgment_read_tools_are_filtered_exact_and_persist_nothing`。
- **R-6** [`MCPAdapterTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_mcp_adapter.py) の `test_judgment_reads_drop_duplicate_body_and_offer_body_free_view`。
- **R-7** [`JudgmentGraphTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_judgments.py) の `test_seeded_relation_types_and_advisory_unknown_and_deprecated_warnings`、`test_relation_type_revision_check_and_validation_are_atomic_and_read_only`、`test_existing_schema_migration_preserves_and_binds_relations`。MCP では `test_relation_type_registry_tools_warn_and_enforce_revision_checks`。
- **R-8** [`DecisionWikiImportTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_decision_wiki_import.py)。リポジトリの改名は同じファイルの [`RenamedRepositoryTests`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_decision_wiki_import.py)。使うのは試験用の小さな Wiki で、今の Wiki と索引を使った取り込みは確かめていない。

## 実現

- [判断の操作と読み取り](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/judgments.py)
- [関係の種類の登録簿](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/ontology.py)
- [書き出し・読み込み・控え・検査の道具](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tools/judgment_graph.py)
- [Wiki の取り込み](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/decision_wiki_import.py)と[その道具](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tools/import_decision_wikis.py)
- [MCP の応答](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library_mcp/server.py)
