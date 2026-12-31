# 検索の評価の要求仕様

## 目的

グラフを使う検索が、使わない検索より役に立つかを、誰でも同じ手順でやり直せる形で観測する。結果を見てから条件を変えて、良く見せることを防ぐ。

## 要求

### 比べ方

- **R-1** 同じデータ、同じ encoder、同じ問いで、通常のハイブリッド検索とグラフを使う検索を比べ、結果を機械で読める形で出す。
- **R-2** 評価の問いは 12 件以上とし、直接の問い、関係をたどる問い、外れの問いに分ける。
- **R-3** 関係をたどる問いは、スコアだけでなく、決めておいた経路と照らす。
- **R-4** 成功の記録の前と後で、エッジの重みと全部の問いの順位を比べ、対象の外への影響を示す。
- **R-5** データの選び方、問い、許す順位、判定の規則は、結果を見る前に固定し、見た後で変えない。変える必要が出たら、前の条件と結果を残し、別の版にして理由を書く。

### データの取り方

- **R-6** github-rag-mcp の D1 の `search_docs` を正本として、リポジトリ、種類、種類ごとの件数、決まった順から、小さな固定データをいつも同じ形で作れる。
- **R-7** 取得した行を NTL のノードとエッジに変換する。片方の端が無いエッジは、ノードを作り足さずに除き、除いた理由ごとの件数を残す。
- **R-8** D1 からの取得は、読むだけの一つの問い合わせに限り、書き込みが無かったことを毎回確かめる。
- **R-9** データとは別に、取得の記録（schema の指紋、範囲、取得した時刻、その時に残っていた既知の欠け、伏せた件数）を残し、取り直しの前後を比べられる。既知の欠けが無ければ空の配列にする。
- **R-10** 評価用には、指定した Wiki のページだけから、全体が一つにつながったデータを作れる。

### 手元での確認

- **R-11** CLI の `demo` は、取り込み、検索、成功の記録、もう一度の検索を一回で見せる。`eval` は、小さな見本のデータで二つの検索を比べる。`benchmark` は、固定した実データでの比較、経路、成功の記録の影響、仮説の判定を出す。

## 適用範囲

- `eval` と `benchmark` は仕組みを確かめる物で、一般のデータでの検索の質は示さない。観測した値と限界は[実コーパスの benchmark](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/real-corpus-benchmark.md) にある。
- D1 は、欠けや切り詰めのある検索用の写しである。履歴の正本は GitHub とする。取得の手順と変換の細目は [D1 corpus fixture](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/records/d1-corpus-fixture.md) が定める。
- CI は、固定した結果を作り直して一致することを見る。検索の質の数値は合否に使わない。
- 研究用だった評価の手順と道具は #309 で削除した。[対応表](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/README.md#要件番号との対応)の欠番がそれに当たる。

## 合格条件

- **R-1** 問いごとの順位、順位の差、良くなった・同じ・悪くなったの件数と、全体と種類ごとの MRR と Hit@3 を JSON で出す。
- **R-2** 問いは、問いの文、期待するノード、許す順位、GitHub の URL を持つ。12 件に満たない、三つの種類がそろわない、ID が重なる、項目が欠ける評価データは拒否する。
- **R-3** 関係をたどる問いは、1 段か 2 段の経路を、両端とエッジの種類で持つ。
- **R-4** 強めるはずのエッジの外で変わった重みと、対象でない問いで変わった順位を、別々の一覧で出す。
- **R-6** 同じ中身の D1 と同じ引数なら、固定データはバイト単位で同じになる。取得した時刻は取得の記録にだけ書く。
- **R-7** 除いた件数は「片方の端が無い」「両方の端が無い」に分ける。
- **R-8** `SELECT` か `WITH` で始まる一つの文だけを受け付ける。`rows_written=0`、`changes=0`、`changed_db=false` のどれかが崩れたら、出力しない。
- **R-9** 比較は、取り直しの前後の件数、commit の数、最新の時刻の差を出す。
- **R-10** つながっていなければ、出力の前に失敗する。指定したページが見つからないときも失敗する。

## 確認方法

- **R-1〜R-5** [`RealCorpusBenchmarkContractTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_real_corpus_benchmark.py)。Python 3.11 の全テストに加え、3.12 と 3.14 でも同じ結果になることを [`ci.yml`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/.github/workflows/ci.yml) で見る。
- **R-6** の、もう一度取得して同じになることの自動テストは無い。D1 への接続と認証が要り、今回も取り直していない。
- **R-7〜R-9** [`ReadOnlyGuardTest`・`FixtureTransformTest`・`RealCorpusFixtureTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_d1_fixture.py)。固定した実データでの取り込み、検索、時刻の metadata、活性、強化も `RealCorpusFixtureTest` で見る。
- **R-10** [`RealCorpusBenchmarkContractTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_real_corpus_benchmark.py) の `test_fixture_is_canonical_connected_and_matches_gold_nodes`。
- **R-11** [`VerticalSliceTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_cli_and_eval.py)。CLI の三つのコマンドは、まっさらな環境に入れた wheel でも [`RuntimeWheelTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_runtime_wheel.py) が動かす。CI は、入れた直後の環境で全テストと `eval` を実行する。手元での選び方は[テスト選択の要件と実行方法](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/guides/test-suites.md)にある。

## 実現

- [benchmark](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/benchmark.py)、[eval](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/evaluation.py)、[CLI と demo](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/cli.py)
- [固定データの読み込み](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library/d1_fixture.py)
- [D1 からの取得](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tools/acquire_d1_fixture.py)、[取得の記録の比較](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tools/compare_d1_provenance.py)
