<img width="627" height="512" alt="Neuron Tickets Library" src="docs/assets/ntl-readme.png" />

# Neuron Tickets Library（NTL）

NTL は、同じ PC で動く複数の AI セッションが知識を持ち寄って使う、ローカルの図書館です。一件に一つの話題を書いた「チケット」を番号（`NTL-<n>`）で貸し借りし、検索で探し、実際に役立った道筋ほど次から見つけやすくします。

中身は二つの仕組みを合わせたものです。

- **ナレッジチケット**: 番号付きで版の履歴を持つ知識カード。目録で一覧し、番号で開き、条件付きで更新します。
- **検索システム**: キーワード（BM25）と埋め込み（dense）の検索を入口に、種類付きのつながり（グラフ）へ活性を伝えて順位を決めます。どの結果が実際に使われて成功したかを記録し、その結果へ至った経路だけを強めます。

データはすべて一つの SQLite ファイル（既定は `~/.ntl/db/knowledge.db`）に入り、AI からは MCP で使います。

## 図書館としての見方

| 図書館 | NTL |
| --- | --- |
| 書庫 | 共有データベース（`~/.ntl/db/knowledge.db`）。同じユーザーの AI セッションが同じ一つを使う |
| 本 | チケット `NTL-<n>`。一件一話題で、本文はその時点の結論。番号は振り直さず、再利用もしない |
| 目録 | `list_tickets`。本文を含まない一覧を20件ずつ返す。期限・担当・リポジトリで絞り込める |
| 閲覧 | `get_ticket`。一件を本文つきで開く。`NTL-42@3` のように過去の版も読める |
| 書き込み | `write_ticket`。読んだ版番号を条件にした更新 |
| 貸出・返却 | `write_ticket` で担当を取る（claim）のが貸出、担当を外す（release）のが返却 |
| 掲示板に貼る | `write_ticket` で運用ルールの印（`operating_rule: true`）を付ける。印の付いたチケットの番号と題は、MCP に接続するたびに説明文へ載る |
| 掲示板からはがす | 印を外す。説明文からは消えるが、書庫に残り番号で引ける |
| 除籍 | `archived` にしたチケットを削除する。番号には削除済みの印だけが残る |
| 書架のつながり | チケット同士の種類付きリンク（`depends_on`、`supersedes` など5種）。`traverse_tickets` でたどる |
| 司書の検索 | `search`。使われた結果を `record_source_use` / `record_outcome` で知らせると、その道筋が強まる |

見直し日（`review_by`）は蔵書の点検日のようなものですが、日付が来ても自動では何も変えません。`list_tickets` の「期限が来たもの」で拾って見直します。

チケットの要求と合格条件は [共有チケット型ナレッジベースの要求仕様](docs/requirements/shared-ticket-knowledge-base.md) にあります。

## インストール

Python 3.11 以上で動きます。コアは Python 標準ライブラリだけで動き、MCP を使うときだけ `mcp` パッケージ（extra `[mcp]`）が要ります。

### Windows

[Releases](https://github.com/Liplus-Project/neuron-tickets-library/releases) から `NTL-<version>-windows-x64-cpu-setup.exe` を入れます。Python や管理者権限は要りません。NVIDIA GPU で CUDA 検索を使う場合だけ `cuda` 版を選びます。

インストール後、セットアップの完了画面かトレイの「MCP の登録...」で開く画面から、Codex・Claude Code・Claude Desktop に `ntl-shared` を登録します。AI やスクリプトからは引数で登録できます。

```powershell
NTL.exe --configure-clients --codex --claude-project D:\path\to\project
NTL.exe --configure-clients --status
```

更新・削除と登録先の詳細は [Windows 版の導入・更新・削除](docs/guides/windows-installation.md) を参照してください。

インストーラーを使わず、Python でチケットだけを軽く使うなら、次の venv の手順が Windows でも動きます。

### Linux / macOS（venv）: チケットだけの軽い入れ方

検索用のモデルも torch も入りません。venv 全体で 60〜80 MB ほどです。システムの Python は PEP 668 によって直接の `pip install` を拒むことがあるので、venv に入れます。

```bash
git clone https://github.com/Liplus-Project/neuron-tickets-library.git
cd neuron-tickets-library
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[mcp]'
```

コマンドは venv の中の `ntlib` / `ntlib-mcp` です。MCP client に登録するときは `.venv/bin/ntlib-mcp` の絶対パスを書くと、venv を有効にしなくても起動できます。トレイと登録画面は Windows 版だけの機能です。

Windows（PowerShell）では、clone したフォルダで次を実行します。コマンドは `.venv\Scripts\ntlib-mcp.exe` です。

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e '.[mcp]'
```

この入れ方でも、下の表の MCP tool はすべて動きます。チケットを言葉で探すときは `list_tickets` の `query` を使います。`search` はチケットを対象にせず、文書も判断記録もないデータベースでは `empty_corpus` を返します。

モデルを使う検索（[多言語の意味検索](docs/guides/semantic-retrieval.md)、[CPU](docs/guides/cpu-shortlist-retrieval.md) / [CUDA](docs/guides/cuda-shortlist-retrieval.md) の shortlist 検索）は、足りないパッケージの名前を出して止まります。使うときは各ガイドの手順で足します。

### 開発用

```bash
python -m pip install -e '.[mcp]'
python -m unittest discover -s tests -v
```

CI はこの全件実行と `python -m neuron_tickets_library eval` を回します。変更に応じてテストを選ぶ方法は [テスト選択の要件と実行方法](docs/guides/test-suites.md) にあります。`uv` なら `uv run --python 3.11 --with-editable . python -m unittest discover -s tests -v` でも実行できます。

## AI から使う（MCP）

```bash
ntlib-mcp --database /absolute/path/to/knowledge.db
```

起動のしかたは三つあります。

- 直接 stdio: 上の例。client ごとにプロセスが一つ立ちます。
- 共有 HTTP（`--http`）: `http://127.0.0.1:8765/mcp/` で待ち受けます。32 文字以上の非公開 base64url token を環境変数 `NTL_MCP_HTTP_BEARER_TOKEN` に置き、client は `Authorization: Bearer <token>` を送ります。
- `--shared`: stdio を共有 HTTP サービスへ中継し、なければ起動します。複数の AI セッションが一つの本体と一つのデータベースを使います。Windows 版の登録はこの形です。

詳しくは [共有ローカル MCP の接続時起動と停止](docs/guides/shared-local-mcp.md) と [共有ローカル MCP 仕様](docs/system/shared-local-mcp.md) を参照してください。端末の外への公開や remote 配置は扱いません。

一般的な MCP client への登録例です。

```json
{
  "mcpServers": {
    "ntl-shared": {
      "command": "ntlib-mcp",
      "args": ["--database", "/absolute/path/to/knowledge.db"]
    }
  }
}
```

### 公開する tool

| 種類 | tool | 用途 |
| --- | --- | --- |
| チケット | `write_ticket` | 作成、条件付き更新、担当の取得・解放、運用ルールの印、`archived` の削除。成功時に似たチケットがあれば番号を添える |
| | `list_tickets` / `get_ticket` / `traverse_tickets` | 目録、一件の閲覧と版の履歴、つながりの探索（読み取りのみ） |
| 検索 | `search` | ハイブリッド検索とグラフ活性。結果と `trace_id` を返す |
| | `record_source_use` | 候補を `selected` → `validated` → `used` の順に記録する |
| | `record_outcome` | 使った結果の後日の評価（`confirmed` / `corrected` / `rolled_back` / `superseded`） |
| 判断記録 | `write_judgment` | 判断を記録する |
| | `search_judgments` / `get_judgment` / `traverse_judgments` | 判断を読む。検索の trace や feedback を保存しない |
| | `read_relation_type_registry` / `write_relation_type_registry` | 判断どうしの関係の種類の登録簿 |

CUDA 検索を有効にした場合は `search_cuda_shortlist` と `update_cuda_shortlist_cache` も加わります。各 tool の schema と説明の正本は [docs/system/optional-mcp-interface.md](docs/system/optional-mcp-interface.md) です。

運用ルールの印を付けたチケットは、接続先のデータベースから番号の昇順で最大10件が説明文に載ります。上限は `~/.ntl/config.json` の `operating_rule_limit` で変えられ、`0` で載せません。

### データベースの場所

MCP と CLI は次の順でデータベースを決めます。

1. `--database <path>`
2. 環境変数 `NTL_DATABASE`
3. `~/.ntl/config.json` の `database`（相対パスは `~/.ntl` 基準）
4. `~/.ntl/db/knowledge.db`

file-backed のデータベースは WAL と 5 秒の busy timeout を使い、同じ PC のプロセス間の読み書きを SQLite のトランザクションで直列化します。ネットワークドライブやクラウド同期フォルダは対象外です。詳細は [共通ホーム仕様](docs/system/shared-home.md) を参照してください。

別の場所にある既存のデータベースは自動では動かしません。上書きせずに一回だけコピーするには次を使います。source の整合性を確かめ、SQLite の backup API で backup と destination を作り、両方を再検証します。既存の destination か backup があれば何も書かずに止まります。

```bash
python tools/migrate_database.py \
  --source /path/to/existing/knowledge.db \
  --destination ~/.ntl/db/knowledge.db \
  --backup /path/to/backups/knowledge.before-shared-home.db
```

## コマンドライン（`ntlib`）

| コマンド | 内容 |
| --- | --- |
| `ntlib list-tickets [--due] [--state ...] [--owner ...]` | 目録を JSON で出す（読み取りのみ。MCP の `list_tickets` と同じ絞り込み） |
| `ntlib expire-nodes --older-than-days 90 [--dry-run]` | 一定日数使われていない検索ノードを、明示したときだけ消す |
| `ntlib demo [--db demo.db]` | 検索 → 成功の記録 → 経路の強化 → 再検索を一回の実行で見せる |
| `ntlib eval` | 5 文書・3 query の小さな corpus で、グラフなしの検索とグラフつき検索の順位を比べる |
| `ntlib benchmark --fixture ... --gold ...` | 固定した実 corpus の benchmark を回す |

`expire-nodes` の期限は最後に成功して使われた時刻（未使用なら取り込んだ時刻）から数え、検索に当たっただけでは延びません。チケットと判断記録は対象外です。詳しい条件は [知識の保存と期限切れの要求仕様](docs/requirements/knowledge-store.md) の R-5〜R-7 にあります。`eval` と `benchmark` は機構の確認用で、一般的な検索品質を示すものではありません（[観測記録](docs/records/real-corpus-benchmark.md)）。

## Python から使う

```python
from neuron_tickets_library import NeuronTicketsLibrary

with NeuronTicketsLibrary("knowledge.db") as rag:
    rag.add_document(
        "decision-17",
        "Decision D17 accepted five retry attempts.",
        metadata={"kind": "decision"},
        confidence=0.95,
    )
    rag.add_document(
        "pr-42",
        "Pull request 42 implemented D17.",
        metadata={"kind": "pull_request"},
    )
    rag.add_edge(
        "decision-17",
        "pr-42",
        "implemented_by",
        weight=0.7,
        factuality=1.0,
    )

    trace = rag.search("How was D17 implemented?", limit=5)
    for hit in trace.hits:
        print(hit.explain())

    rag.record_success(trace.trace_id, ["pr-42"])
```

`NeuronTicketsLibrary()` の既定は `:memory:` です。既定の dense encoder は依存なしで再現できる feature hashing で、意味の近さは測りません。実運用では `NeuronTicketsLibrary("knowledge.db", dense_encoder=my_encoder)` で差し替えます（同じ encoder は常に同じ次元数を返す必要があります）。多言語の意味検索、CPU / CUDA の shortlist 検索は [利用・運用](docs/guides/README.md) の各ガイドを参照してください。

## 検索のしくみ

```text
documents
   |
   +--> BM25 -------------------+
   |                            |
   +--> dense encoder + cosine -+--> entry score --> seed nodes
                                                    |
typed edges + factuality + weight ------------------+
                                                    |
                                           activation propagation
                                                    |
entry score + graph activation --> ranked results + path explanation
                                                    |
                                      explicit success feedback
                                                    |
                                reinforce successful path edges only
```

- 入口スコア（BM25 と dense を正規化して合わせたもの）の上位から、種類付きの有向 edge をたどって活性を伝えます。edge の結合の強さ（`weight`）と事実性（`factuality`）は別の値で、hop ごとに減衰します。
- 各結果は、各スコアと、どの seed からどの edge を通って届いたかの説明を持ちます。
- 検索しただけでは何も強まりません。呼び出し側が「この結果を使って成功した」と明示したときだけ、その結果へ最も寄与した経路の `weight` を上げます。ノードの内容への確信度（`confidence`）と `factuality` は変えません。

`search_channels()` は、BM25 だけの順位と関係（グラフ）だけの順位を別々の列で返します。feedback を安定させる opt-in の設定（evidence quorum、sibling normalization、confirmed-outcome reinforcement など）は既定では無効です。それぞれの仕組みと評価は次の文書にあります。

- [MCP feedback 安定化設定](docs/system/mcp-feedback-stabilization-settings.md)
- [Evidence-gated local feedback reinforcement](docs/system/evidence-gated-local-feedback-reinforcement.md)
- [Confirmed-outcome feedback reinforcement](docs/system/confirmed-outcome-feedback-reinforcement.md)
- [Outcome-driven feedback deactivation](docs/system/outcome-driven-feedback-deactivation.md)
- [Sibling relation feedback normalization](docs/system/sibling-relation-feedback-normalization.md)

## 旧名 Neuron Graph RAG（NGR）からの移行

v0.5.0 で名前を NGR から NTL に変えました。コマンドは `ntlib` / `ntlib-mcp`（正式名 `neuron-tickets-library` / `neuron-tickets-library-mcp`）、Python package は `neuron_tickets_library` / `neuron_tickets_library_mcp` です。

- データの場所 `~/.ngr` は `~/.ntl` へ一度だけ移ります。共有 MCP（`--shared`）などの起動時に、旧 NGR の client とトレイが止まっていれば自動で移り、動いていれば停止を求めて止まります。`python -m neuron_tickets_library_mcp --migrate-home --confirm-stopped` でも移せます。それより古い `~/.ngrdb` も同じコマンドで移します。
- 環境変数は `NTL_*` です。`NTL_*` がないときは旧 `NGR_*` も読みます。
- MCP サーバー名は `ntl-shared` です。Windows の登録画面は、旧 `ngr-shared` の登録をバックアップしてから置き換えます。
- チケット ID は `NTL-<n>` です。既存のデータベースにある `NGR-<n>` の参照は最初に開いたときに一度だけ書き換わり、`NGR-<n>` でも引けます。
- 契約文字列は `ntl.` / `ntl-` で始まります。旧 `ngr.mcp.feedback/v1` と `ngr-judgment-graph/v1`・`/v2` も受け付けます。

## 限界

- 同じ PC・同じ OS ユーザーで使う前提です。チケットの書き手や担当の名前は自己申告で、認証された身元ではありません。HTTP は token を知るプロセスなら誰でも書き込めます。
- 分散した取り込みや高い並行書き込みは扱いません。
- 既定の dense encoder は学習済みの意味埋め込みではありません。
- edge は有向です。逆向きにたどるなら逆向きの edge を登録します。
- 成功の判定は自動化しません。呼び出し側が使ったノードを明示します。
- グラフの伝播は決定論的な重み付き探索で、GNN の学習ではありません。

## 文書

- [文書索引](docs/README.md)（要求仕様・仕様と設計・利用と運用・記録）
- [要求仕様](docs/requirements/README.md)
- [セキュリティ](SECURITY.md)

## License

本プロジェクトは [Apache License 2.0](LICENSE) の下で提供されます。帰属情報は [NOTICE](NOTICE) を参照してください。
