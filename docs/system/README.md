# 仕様・設計

[文書索引](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/README.md)

機能ごとの要求は[要求仕様](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/README.md)にある。

## サービスと配布

- [共有ローカル MCP サービス](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/shared-local-mcp.md)
- [共通ホーム](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/shared-home.md) — データの場所、設定、旧ホームからの移行
- [通常 wheel の配布境界](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/runtime-wheel.md)
- [Windows インストーラーの配布契約](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/windows-package.md)
- [Windows 配布版の検証付き更新](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/windows-verified-updates.md) — 更新候補と検証済み取得

## 検索

- [任意の多言語意味検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/semantic-retrieval.md)
- [任意の CPU shortlist 検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/cpu-shortlist-retrieval.md)
- [任意の CUDA shortlist 検索](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/cuda-shortlist-retrieval.md)
- [Production exclusion intent](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/production-exclusion-intent.md) — 除外条件

## MCP とフィードバック

- [Optional MCP Feedback Interface](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/optional-mcp-interface.md) — MCP の tool の契約
- [MCP Feedback Stabilization Settings](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/mcp-feedback-stabilization-settings.md)
- [Evidence-gated local feedback reinforcement](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/evidence-gated-local-feedback-reinforcement.md)
- [Confirmed-outcome feedback reinforcement](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/confirmed-outcome-feedback-reinforcement.md)
- [Outcome-driven feedback deactivation](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/outcome-driven-feedback-deactivation.md)
- [Sibling relation feedback normalization](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/sibling-relation-feedback-normalization.md)

## 判断の記録

- [Canonical SQLite judgment graph](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/canonical-sqlite-judgment-graph.md)
- [Decision Wiki 差分取り込み](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/decision-wiki-incremental-import.md) — 既存 store への差分取り込み

## 設計案

- [新アーキテクチャ案](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/proposal.md)
- [共有ローカル MCP 先行構成](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/ntl-architecture.html)
