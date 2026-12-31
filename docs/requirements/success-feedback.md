# 成功の記録による強化の要求仕様

## 目的

検索で見つけた物が実際に役に立ったとき、そこへ至った道筋だけを次から見つけやすくする。見つかっただけの物や、役に立ったか分からない物では、何も強めない。

## 要求

- **R-1** 検索しただけでは、エッジの重みを変えない。強化は、呼び出し側が「使って成功した」と申告したときだけ行う。
- **R-2** 成功を申告されたときは、使ったノードへ至った経路のエッジだけを強める。使っていない経路は変えない。
- **R-3** 利用の段階を `retrieved`、`selected`、`validated`、`used` に分け、新しく `used` になったときだけ強化につなぐ。
- **R-4** 後から分かった結果（`confirmed`、`corrected`、`rolled_back`、`superseded`）は、利用の記録とは別に残す。既定では重みを変えない。
- **R-5** 強化には上限を置く。ただし、もともと上限を超えている重みは下げない。
- **R-6** 記録と重みの変更は、全部できるか、何も変わらないかのどちらかにする。同じ申告の送り直しで二重に強めない。
- **R-7** [二つの列での検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md#二つの列での検索)では、どちらの列かを保存した trace から読む。lexical の成功ではエッジを変えず、relation の成功では、保存した経路だけを強める。その trace に無いノードへの申告は拒否する。
- **R-8** 強化のしかたは、次の設定を明示したときだけ変わる。どれも既定では無効で、仕組みのテストに通っただけでは、既定にも、動いている共有サービスの設定にもしない。
  - 同じノードから出る、使われなかったエッジを弱める（sibling normalization）。
  - 初回の利用で一部だけ強め、後の `confirmed` で残りを足す（soft-start）。
  - 後から誤りと分かった分を取り消し、置き換えられた経路を休ませる（outcome-driven deactivation）。

## 適用範囲

- 成功したかどうかの判定は自動化しない。使ったノードは、呼び出し側が明示する。
- 送り直しの見分け（R-6）は、利用と結果の記録（`FeedbackLedger` と MCP の tool）が行う。コアの既定の `NeuronTicketsLibrary.record_success` を直接 2 回呼べば、2 回の申告として扱う。
- 強まるのは結合の重みだけ。ノードの確信度とエッジの事実性は変えない。
- 段階の意味、入出力、エラーは [Optional MCP Feedback Interface](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/optional-mcp-interface.md) が定める。
- R-8 の設定ごとの計算、保存、取り消しの細目は次が定める。
  - [Sibling relation feedback normalization](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/sibling-relation-feedback-normalization.md)
  - [Confirmed-outcome feedback reinforcement](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/confirmed-outcome-feedback-reinforcement.md)（confirmed-only と [soft-start](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/confirmed-outcome-feedback-reinforcement.md#soft-start-successor-candidate)）
  - [Outcome-driven feedback deactivation](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/outcome-driven-feedback-deactivation.md)
  - [Evidence-gated local feedback reinforcement](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/evidence-gated-local-feedback-reinforcement.md)（独立した証拠の数がそろうまで待つ設定）
- 共有サービスでの有効化は[共有ローカル MCP](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-local-mcp.md) R-4 が定める。

## 合格条件

- **R-2** 使ったノードごとに、保存した経路から寄与が最大の一つを選ぶ（同点は入口の ID で決める）。増やす量は「`feedback_learning_rate`（既定 0.20）× 寄与」で、寄与は 0.1 から 1.0 に収める。同じエッジを複数の経路が通るときは、大きい方の寄与で 1 回だけ増やす。入口そのものが使われたときは、記録だけ残してエッジを変えない。
- **R-3** 段階を飛ばす、戻す、検索結果に無いノードを書く申告は拒否する。一件でも不正なら、同じ申告の全部を無かったことにする。
- **R-4** 結果を付けられるのは `used` になったノードだけ。
- **R-5** 上限は `maximum_edge_weight`（既定 2.0）。
- **R-6** 同じ `idempotency_key` と同じ中身なら、最初の受領をそのまま返す。中身が違えば拒否する。
- **R-7** 既定の設定で、lexical の trace の成功は記録だけになり、relation の trace の成功は保存した経路のエッジを強める。trace に無いノードを一つでも含む申告は、成功の件数も重みも変えない。
- **R-8（sibling）** `search_channels` の relation の trace でだけ効く。強めたエッジと同じノードから出る、使われなかったエッジだけが弱まる。lexical、入口そのもの、別のノードから出るエッジ、同時に使われたエッジは変わらない。既定にする前に、関係を引く問い、直接の問い、言葉だけの問い、外れの問いの関門を、結果を見る前に固定した評価で通す。
- **R-8（soft-start）** 初回の `used` と最初の `confirmed` を足しても、通常の強化 1 回分を超えない。二回目からの `confirmed` は一定の比で小さくなる。`used` の時点では、隣のエッジを弱めない。重複、lexical、入口そのもの、別のノードから出るエッジ、否定の結果では変わらない。
- **R-8（deactivation）** soft-start と一緒でなければ有効にできない。`corrected` と `rolled_back` は、その trace と経路に結び付く分だけを、隣を弱めた分と一緒に取り消し、元の重みより下げない。`superseded` は何も削除せずに経路を休ませ、後の `confirmed` で戻す。結び付けられない結果では何も変えない。

## 確認方法

- **R-1・R-2・R-5** [`EngineTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_retrieval_does_not_change_edge_weight`、`test_success_reinforces_only_the_used_path`、`test_successful_seed_does_not_reinforce_an_uncredited_edge`、`test_reinforcement_never_reduces_weight_above_ceiling`。
- **R-3・R-4・R-6** [`FeedbackLedgerTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_feedback_ledger.py) と、[`EngineTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_feedback_and_reinforcement_roll_back_together`。
- **R-7** [`SiblingRelationFeedbackTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_sibling_relation_feedback.py) の `test_lexical_and_zero_hop_feedback_do_not_normalize_siblings` と、[`EngineTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_engine.py) の `test_success_must_reference_a_retrieved_node`。relation の trace で、あるノードと無いノードを混ぜた申告の拒否は、自動テストが無い。2026-12-30 に `main`（`241c95c`）のコードをメモリ上のデータベースで動かして確かめた。
- **R-8** [`SiblingRelationFeedbackTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_sibling_relation_feedback.py)、[`SoftStartFeedbackTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_soft_start_feedback.py)、[`OutcomeFeedbackDeactivationTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_outcome_feedback_deactivation.py)、[`OutcomeFeedbackDeactivationInterleavingTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_outcome_feedback_deactivation_interleaving.py)。

## 実現

- [既定の強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/engine.py)
- [明示して選ぶ強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/evidence_feedback.py)
- [利用と結果の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/feedback.py)
- [保存とトランザクション](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/storage.py)
