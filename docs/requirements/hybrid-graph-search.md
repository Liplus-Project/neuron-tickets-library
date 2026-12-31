# ハイブリッド検索とグラフ活性の要求仕様

## 目的

言葉の一致と近さで入口を見つけ、文書どうしの関係をたどって順位を決める。どうしてその順位になったかを、利用者が後から確かめられるようにする。検索、知識グラフ、活性の伝播、[成功の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md)を、一つの観測できる流れにする。

## 要求

### 順位の決め方

- **R-1** 検索するときは、BM25 と dense の近さをそれぞれ正規化し、一つの入口スコアにまとめる。
- **R-2** 入口の上位から、エッジの重み、事実性、hop ごとの減衰を使って活性を伝える。同じデータと同じ問いなら、同じ結果になる。
- **R-3** 入口スコアとグラフの活性をまとめて順位を付ける。まとめ方と、グラフの値の正規化は、設定で選べる。
- **R-4** dense とグラフは、別々に切れる。切った側の計算はしない。

### 活性の伝え方

- **R-5** 伝え方は共通の入口の下で選べ、既定は単純な加算（`current_positive_additive`）とする。
- **R-6** 競合させる伝え方では、全体での抑制のほかに、同じノードから出る隣どうしだけの競合を選べる。問いとの関連と、たどってきた経路の区別は、別々に有効にできる。
- **R-7** 入口の値を競合の外に残し、グラフの値を「1 本以上のエッジを通った分」だけにする伝え方を選べる。
- **R-8** 活性は、検索した時刻に付いた動く値として保存し、半減期で減らす。減っても、ノードの確信度とエッジの事実性は変えない。

### 結果の説明と記録

- **R-9** 結果ごとに、sparse、dense、入口、グラフ、最終の各スコアと、どの入口からどのエッジを通ったかを説明できる。
- **R-10** 検索のたびに、問いと結果を trace として保存する。成功の記録とは別に持つ。
- **R-11** 検索の結果に、伝播の診断（伝え方、段数、展開数、活性の合計、収束したか、止まった理由）と、順位を計算し直せる値を添える。

### 二つの列での検索

- **R-12** `search_channels` は、同じ問いから、言葉だけの列（lexical）と関係だけの列（relation）を、別々の trace として返す。二つを混ぜたスコア、通しの順位、一つの勝者は作らない。
- **R-13** lexical は BM25 だけで並べ、グラフの経路を持たない。relation は BM25 と dense を入口選びだけに使い、エッジを通って届いたノードだけを並べる。
- **R-14** 同じノードが両方の列に出るときは、それぞれの順位と説明を残す。

## 適用範囲

- コアは Python の標準ライブラリだけで動く。
- 既定の dense は、決定論的な feature hashing である。意味を学んだ埋め込みではない。`dense_encoder` で差し替えられる。モデルを使う検索は[多言語意味検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/semantic-retrieval.md)、[CPU shortlist](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/cpu-shortlist-retrieval.md)、[CUDA shortlist](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/cuda-shortlist-retrieval.md)が定める。
- GNN の学習、答えの正誤の自動判定、分散実行、GitHub 専用の画面は対象外。
- 問いの中の除外条件は[除外条件の仕様](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/production-exclusion-intent.md)が定める。`search_channels` には効かない。
- R-4 の切り替えは `search` だけのもの。`search_channels` は、設定によらず dense とグラフを使う。
- 保存した活性（R-8）は、次の検索の順位には使わない。`activation()` で読むための値である。
- 既定でない伝え方や正規化が、どのデータでも良くなるとは主張しない。観測は[実コーパスの benchmark](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/real-corpus-benchmark.md)にある。

## 合格条件

- **R-1** 各スコアは最大値で割って 0 から 1 にする。全部 0 なら 0 のまま。入口スコアは二つの加重平均で、既定の重みは BM25 が 0.55、dense が 0.45。
- **R-2** 入口は、入口スコアが正のノードの上位 `seed_count` 件（既定 3）。伝わる量は「元の活性 × 重み × 事実性 × `hop_decay`（既定 0.70）」。同点はノード ID の順で決める。
- **R-2** 一つの経路は同じノードを 2 度通らない。段数は、反復しない伝え方では `max_hops`（既定 2）、反復する伝え方では `recurrent_steps`（既定 3）で止まる。`search_channels` の relation は後者で、`max_hops` は効かない。どの伝え方も、展開の総数は `max_propagation_expansions`（既定 10,000）で止まる。
- **R-3** 混ぜ方は `linear`（既定、加重平均）と `rrf`。`rrf` は、入口の順位と、活性が正のノードだけのグラフ順位を使い、グラフの分は「正のノード数 + 1」の順位の値を引いて、下端を 0 にそろえる。正規化は `max`（既定）、`none`、`l1_mass`（合計で割る）。合計が 0 なら全部 0 にする。
- **R-4** 両方を切ると BM25 だけの順位になり、dense encoder もエッジの読み出しも呼ばない。切った側の重みが 0 でない設定は拒否する。
- **R-5** `activation_strategy` で選べる物は次のとおり。知らない名前は拒否する。

  | 名前 | 伝え方 |
  | --- | --- |
  | `current_positive_additive` | 届いた活性をそのまま足す（既定） |
  | `finite_activation_budget` | hop ごとに伝える合計を `activation_budget` までに縮める |
  | `lateral_inhibition` | 伝え終えた後に、最大値の一定割合を全体から引く |
  | `query_conditioned_transmission` | 行き先の本文とエッジの種類が問いと重なる度合いで、伝わる量を変える |
  | `recurrent_competition` | 上の合計の制限、抑制、問いとの重なりを、反復しながら全体に掛ける |
  | `local_neighbor_competition` | 同じノードから出る隣どうしだけで競わせながら反復する |
  | `local_neighbor_query_competition` | 上に、問いとの重なりを足す |
  | `local_neighbor_path_competition` | 上に、経路の区別を足す（問いとの重なりは無し） |
  | `local_neighbor_query_path_competition` | 問いとの重なりと経路の区別の両方を足す |
  | `anchored_local_competition` | `local_neighbor_competition` のグラフの値から、入口に残った分を除く |
  | `anchored_local_query_competition` | 上に、問いとの重なりを足す |

- **R-6** 隣どうしの競合では、競合の組ごとに、元のノード、経路、隣の数、問いとの関連の平均、分ける前と後の量を診断の `competition_sets` に残す。
- **R-7** `anchored_` の伝え方のグラフの値と経路には、エッジを通っていない物が無い。入口スコアは競合の前後で同じ値を診断から読める。
- **R-8** 保存する値は、減衰した前の値に今回の活性を足した物で、上限は `maximum_activation`（既定 10.0）。半減期は `activation_half_life_seconds`（既定 3,600 秒）。
- **R-9** `explain()` は、BM25 と dense の正規化の前と後、競合の前と後の入口、グラフの正規化の前と後、最終スコア、入口とグラフそれぞれの順位、混ぜ方の内訳を返す。経路は、エッジを通った物（`graph`）と、入口そのもの（`entry_zero_hop`）を分ける。経路の説明はノードごとに `max_paths_per_node`（既定 4）件まで。
- **R-10** trace は、返したノードだけの順位、スコア、経路を持つ。自動では消えない。
- **R-11** 診断には、正規化、混ぜ方、RRF の k、活性が正のノード数も入る。最終スコアは、入口の分とグラフの分の和と一致する。
- **R-12** 返り値は、二つの trace と、両方に出たノードの ID の一覧だけを持つ。trace の列の名前（`lexical` / `relation`）は、保存した trace の側に残し、呼び出し側の申告に頼らない。
- **R-13** lexical は BM25 の値の降順、relation は `anchored_local_competition` の活性の降順。どちらも同点はノード ID の昇順。relation には、活性が正で、1 本以上のエッジの経路を持つノードだけが入る。

## 確認方法

- **R-2・R-9** [`EngineTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_search_explains_entry_and_graph_path`。
- **R-3・R-5** 既定の混ぜ方と伝え方での順位は、固定した結果と照らす [`RealCorpusBenchmarkContractTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_real_corpus_benchmark.py) の `test_checked_result_matches_frozen_inputs`。
- **R-8** [`EngineTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_activation_decays_without_changing_knowledge_axes`。
- **R-10** [`PersistenceTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_nodes_edges_and_history_survive_reopen`。
- **R-12・R-13** 列ごとの feedback の分離は [`SiblingRelationFeedbackTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_sibling_relation_feedback.py) と [`EvidenceQuorumFeedbackTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_evidence_quorum_feedback.py) の `test_lexical_zero_hop_and_uncredited_edges_add_no_evidence`。
- 次の物を直接確かめる自動テストは無い：`rrf`、`none` と `l1_mass`、既定以外の伝え方、診断の中身、`search_channels` の並び順。R-4 のグラフの切り替えは、[除外条件のテスト](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_exclusion_intent.py)が設定として使うだけである。2026-12-30 に `main`（`241c95c`）のコードをメモリ上のデータベースで動かし、全部の伝え方と混ぜ方が動くこと、R-4・R-7・R-11・R-12 と、relation の段数が `max_hops` で止まらないことを確かめた。

## 実現

- [検索と順位](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/engine.py)
- [活性の伝播](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/dynamics.py)
- [BM25 と dense](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/retrieval.py)
- [結果と説明の形](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/models.py)
