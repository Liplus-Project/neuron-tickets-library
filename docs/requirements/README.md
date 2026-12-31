# 要求仕様

[文書索引](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/README.md)

NTL が何を満たすかを、機能ごとに定める。どのページも、目的、要求、適用範囲、合格条件、確認方法、実現の順に並ぶ。部品の約束や計算の細目は、各ページから正本へリンクする。

| ページ | 定めること |
| --- | --- |
| [知識の保存と期限切れ](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/knowledge-store.md) | ノードとエッジ、出典、使われない知識の片付け |
| [ハイブリッド検索とグラフ活性](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) | 順位の決め方、活性の伝え方、説明、二つの列での検索 |
| [成功の記録による強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) | 使って成功した道筋だけを強める規則と、明示して選ぶ強化 |
| [MCP の tool](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/mcp-tools.md) | AI への案内と説明、入力の確かめ方、trace の期限 |
| [共有チケット型ナレッジベース](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md) | チケットの番号、版、一覧、つながり、削除、CLI の目録 |
| [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) | 判断の正本、操作、読み取り、関係の種類、Wiki の取り込み |
| [検索の評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) | 二つの検索の比べ方、固定データの取り方、手元での確認 |
| [共有ローカル MCP サービス](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-local-mcp.md) | 一つの本体とデータベースの共有、認証、停止、強化の設定 |
| [共通ホームと旧名からの移行](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-home.md) | データの場所、古いデータの移行、新旧の名前 |
| [Windows 版の配布と登録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md) | 登録の画面と引数、更新、公開 |

## 「要件番号」との対応

過去の issue / PR は、一枚だった頃の Requirements の番号を「要件 N」の形で参照している。番号は詰めず、別の意味に付け替えない。今の要求は次のページで読む。番号を付けていた頃の全文は[移す前の版](https://github.com/Liplus-Project/neuron-tickets-library/blob/bf83dc9e0f45784f88ac66be5194ad31804e62a3/docs/requirements.md)にある。

| 要件 | 今の要求 |
| --- | --- |
| 1 | [知識の保存](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/knowledge-store.md) R-1〜R-3 |
| 2 | [知識の保存](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/knowledge-store.md) R-4 |
| 3 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-1 |
| 4 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-2 |
| 5 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-3 |
| 6 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-9 |
| 7 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-10 |
| 8 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-2 |
| 9 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-1 |
| 10・11 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-8 |
| 12 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-1 |
| 13 | [MCP の tool](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/mcp-tools.md) R-1 |
| 14 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-3 |
| 15 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-4 |
| 16 | [MCP の tool](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/mcp-tools.md) R-4、[強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-3・R-6 |
| 17 | [MCP の tool](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/mcp-tools.md) R-2・R-3 |
| 18 | [MCP の tool](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/mcp-tools.md) R-5 |
| 19 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-6 |
| 20 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-7 |
| 21 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-8 |
| 22 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-9 |
| 23 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-5・R-10 |
| 24 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-2・R-3 |
| 25 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-1 |
| 26 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-3 |
| 27 | [評価](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/retrieval-evaluation.md) R-4 |
| 28 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-5 |
| 29 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-11 |
| 30〜33 | 欠番 |
| 34・35 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-6 |
| 36〜40 | 欠番 |
| 41 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-5 |
| 42・43 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-7 |
| 44 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-4 |
| 45 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-9 |
| 46〜49 | 欠番 |
| 50・51 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-3 |
| 52 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-9・R-11 |
| 53〜55 | 欠番 |
| 56 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-12 |
| 57・58 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-13 |
| 59 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-12、[強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-7 |
| 60 | [検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/hybrid-graph-search.md) R-14、[強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-7 |
| 61〜79 | 欠番 |
| 80 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-8（sibling） |
| 81・82 | 欠番 |
| 83 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-8（soft-start） |
| 84・85 | 欠番 |
| 86 | [強化](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/success-feedback.md) R-8（deactivation） |
| 87 | 欠番 |
| 88 | [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) R-1〜R-4 |
| 89 | [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) R-8 |
| 90 | [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) R-5 |
| 91 | [共通ホーム](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-home.md) R-1〜R-4 |
| 92 | [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) R-7 |
| 93 | 欠番 |
| 94 | [知識の保存](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/knowledge-store.md) R-5〜R-7 |
| 95 | [共有ローカル MCP](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-local-mcp.md) R-4 |
| 96 | [判断の記録](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/judgment-graph.md) R-6 |
| 97 | [共有チケット](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md) |
| 98 | [共有チケット](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md) R-14 |
| 99 | [共通ホーム](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-home.md) R-5〜R-9、[共有チケット](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-ticket-knowledge-base.md) R-1 |
| 100 | [Windows 版](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md) R-1〜R-5・R-10、[共通ホーム](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-home.md) R-5 |
| 101 | [Windows 版](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md) R-6〜R-8 |
| 102 | [Windows 版](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md) R-11〜R-13 |
| 103 | [Windows 版](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/windows-distribution.md) R-9 |

欠番は、研究用だった評価の手順、凍結した証拠、関門の要件で、対象の実験を [#313](https://github.com/Liplus-Project/neuron-tickets-library/pull/313) で削除した。本文は git の履歴で読める。
