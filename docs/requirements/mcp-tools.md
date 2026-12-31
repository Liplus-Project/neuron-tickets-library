# MCP の tool の要求仕様

## 目的

MCP に対応した AI が、説明を別に読まなくても、NTL を検索し、使った結果を正しく返せるようにする。

## 要求

- **R-1** 検索、利用の記録、結果の記録、判断の読み書きの tool の約束を、実装と通信の方式から独立して定める。
- **R-2** 接続を始めるときに、同じ PC の AI セッションどうしで情報を共有できること、別のセッションの判断や引き継ぎの前提は読み取り専用の `search_judgments` で確かめられること、検索の `trace_id` で利用を報告することを伝える。
- **R-3** 各 tool の説明そのものが、いつどれを呼ぶかと、何をすると強化されるかを、使う側の AI に伝える。
- **R-4** 入力は tool の入口で確かめる。trace、ノード、列挙値、段階の順序、送り直しのどれが合わなくても、記録と重みを変えずに拒否する。
- **R-5** 標準の配置では、検索の trace は期限で消えない。期限を設ける配置では、期限を `search` の説明と返り値に書き、過ぎた後の報告は `unknown_trace` にする。

## 適用範囲

- MCP はコアの任意の追加で、必須の依存にしない。MCP の SDK、通信の方式、認証、離れた場所への配置は、コアの要件に含めない。
- tool の名前、入出力、エラー、annotation、説明の原文、コアとの対応、別のリポジトリへ分ける条件の正本は [Optional MCP Feedback Interface](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/optional-mcp-interface.md)。
- 判断の tool の動きは[判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md)、チケットの tool は[共有チケット型ナレッジベース](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md)、強化の動きは[成功の記録による強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md)が定める。
- 期限を設ける機能は、今の adapter には無い。`trace_expires_at` はいつも `null` で、説明にも期限が無いと書いてある。R-5 の後半は、期限を設ける配置を作るときの条件である。

## 合格条件

- **R-1** コアだけを入れた環境に MCP の依存が入らない。
- **R-2** 直接の stdio と、`--shared` の中継の、どちらの初期化でも同じ案内が届く。
- **R-3** `tools/list` の説明だけから、段階の順序、強化の条件、結果の報告が重みを変えるかどうかを判断できる。強化の設定を変えた process では、説明もその動きに合わせて変わる。
- **R-4** 失敗は `code`、`message`、`retryable` を持つ形で返し、問いの本文、保存した本文、内部の情報を含めない。知らない項目は拒否する。
- **R-5** `search` の説明に「自動では期限切れにならない」とあり、`trace_expires_at` が `null` である。

## 確認方法

- **R-1** [`RuntimeWheelTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_runtime_wheel.py) と、MCP を入れずに全テストと `eval` を回す CI の job（[`ci.yml`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/.github/workflows/ci.yml) の `core`）。
- **R-2** [`MCPAdapterTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_mcp_adapter.py) の `test_stdio_protocol_smoke` と、`MCPSharedProxyTest` の `test_proxy_stdio_server_carries_remote_instructions`。Codex と Claude Code の実機に届くことは、v0.5.3 の[実機確認](https://github.com/Liplus-Project/neuron-tickets-library/issues/405)（2026-12-28）で見た。
- **R-3・R-5** [`MCPAdapterTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_mcp_adapter.py) の `test_tools_list_contract_and_structured_search_result`。設定ごとの説明は `test_confirmed_candidate_moves_reinforcement_to_outcome_with_receipt_parity`、`test_soft_start_candidate_receipt_parity_and_provenance`、`test_deactivation_candidate_receipt_description_and_provenance`。
- **R-4** [`MCPAdapterTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_mcp_adapter.py) の `test_feedback_loop_and_safe_tool_errors` と、[`FeedbackLedgerTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_feedback_ledger.py) の `test_invalid_batch_rolls_back_all_stage_changes`、`test_idempotency_conflict_does_not_change_ledger`。

## 実現

- [tool の定義と処理](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library_mcp/server.py)
- [コア側の利用と結果の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/feedback.py)
- [有効な設定の返し方](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/config_provenance.py)
