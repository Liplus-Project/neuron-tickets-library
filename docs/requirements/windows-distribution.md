# Windows 版の配布と登録の要求仕様

## 目的

Python を用意しない Windows の利用者が、NTL を入れ、AI に登録し、AI を動かしたまま更新できるようにする。配る物は、実機で確かめた物そのものにする。

## 要求

### 登録

- **R-1** MCP への登録は NTL の一部とし、設定だけの別アプリやスタートメニューの項目を置かない。
- **R-2** 人が登録するときは、トレイの「MCP の登録...」かインストールの完了画面から、同じ日本語の画面を開く。登録する AI（Codex、Claude Code のユーザー全体、Claude Desktop、Claude Code のプロジェクトとそのフォルダ）を一つの画面で選び、結果と、失敗したときの理由を見られる。
- **R-3** 結果のダイアログは、直前までほかの窓を操作していても前面に出す。
- **R-4** AI やスクリプトは、`NTL.exe --configure-clients` の引数で、質問されずに同じ登録ができる。失敗は終了コードで分かる。
- **R-5** 登録するときは、ほかの MCP サーバーと設定を残し、今ある `ntl-shared` と旧 `ngr-shared` を控えに取ってから置き換える。

### 導入と更新

- **R-6** 更新するときは、AI が共有 NTL につながったままでも、止まらずに終える。入れ替える場所から動いている NTL は、セットアップ自身が終了する。
- **R-7** 終了する接続があることをインストールの前に、AI の再起動が要ることを完了したときに示す。セットアップの画面は日本語にする。
- **R-8** 更新で利用者のデータを変えない。
- **R-9** NTL が既定と違う場所に入っているときは、その場所を導入先の初期値にする。旧名の導入先は引き継がない。
- **R-10** 質問なしのセットアップが、ランタイムの条項への同意（`/ACCEPTVCRUNTIME=yes`）が無くて止まるときは、何も変えずに理由を示す。

### 公開

- **R-11** 公開するときは、実機の受入確認で確かめたインストーラーそのものを配り、作り直さない。公開は手で始める一本の workflow で行い、入力は受入の合格コメントだけとする。
- **R-12** 合格コメントのコミットと SHA-256 を、そのコミットの成果物と照らす。合わない、見つからない、期限が切れているなら、何も公開しない。
- **R-13** 候補を決めた後は、`.github/workflows/` の変更を公開まで待つ。変更をマージしたときは、既定ブランチの新しいコミットを候補に取り直し、実機の確認をやり直す。

## 適用範囲

- 対象は Windows x64 のインストーラー（CPU 版と CUDA 版）。通常の wheel は[通常 wheel の配布境界](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/runtime-wheel.md)が定める。
- 配布物、置き換える範囲、終了のさせ方、ライセンス、公開の照合の細目は [Windows インストーラーの配布契約](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/windows-package.md)、登録する先と書き方は[共通ホーム仕様](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/shared-home.md)、新しい版の案内と取得は [Windows 配布版の検証付き更新](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/system/windows-verified-updates.md)が正本。操作は[導入・更新・削除の手引き](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/guides/windows-installation.md)にある。
- 旧 NGR からのデータの移行は[共通ホームと旧名からの移行](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/docs/requirements/shared-home.md)が定める。旧 NGR のプロセスが残っていて止まるときに、どのプロセスかを示すのもそちら（R-5）。
- インストーラーにはコード署名が無い。SHA-256 は中身の一致を示すだけで、発行元の証明ではない。

## 合格条件

- **R-2** 画面の文字は日本語。失敗の理由の見出しは日本語だが、理由の本文には英語の文がそのまま出る。
- **R-4** 一つでも失敗すれば終了コード 1、登録する AI を一つも指定しなければ 2。一つの失敗で、ほかの AI の登録を止めない。
- **R-5** Codex でも Claude でも、旧 `ngr-shared` は消える。安全に書き換えられない形の設定は、書かずに理由を示す。
- **R-6・R-8** `--shared` の子プロセスを動かしたまま質問なしで更新しても成功し、子プロセスと共有サービスが終わり、データベース、設定、モデル、ほかの AI の設定がバイト単位で変わらない。
- **R-9** 導入先を指定しない更新が、既定と違う今の場所を更新する。旧名の場所が登録情報に残っていても、既定の場所に入る。
- **R-13** 公開の workflow は、下書きを作る直前に、候補の `.github/workflows/` の全ファイルを既定ブランチと照らす。候補にしかない物、中身が違う物があれば、パスと取り直し方を示して止まる。既定ブランチにだけある物は通す。

## 確認方法

- **R-1〜R-5** [`NativeRegistrationTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_native_registration.py)。登録画面の PowerShell の構文もここで見る。旧名の置き換えは [`LegacyRegistrationTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_rename_transition.py)。
- **R-6・R-8・R-9・R-10** [Windows 版の smoke test](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/windows_package_smoke.py) を、PR ごとに CPU 版と CUDA 版で動かす。R-10 の理由の表示は見ていない。
- **R-11・R-12・R-13** [`ReleaseVerifiedTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_release_verified.py) と [`WindowsPackageArtifactTest`](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/tests/test_windows_package_artifacts.py)。R-13 の「待つ」「確認をやり直す」は人と AI の手順で、workflow が止めるのは食い違いがあるときだけ。
- 実機で見た物（v0.5.3 の候補、[#405](https://github.com/Liplus-Project/neuron-tickets-library/issues/405)、2026-12-28）：
  - **R-2・R-3** CPU 版で、全画面のブラウザを開いたまま、完了画面とトレイの両方から登録し、結果が前面に出た。CUDA 版の画面では試していない。
  - **R-6・R-7** CPU 版は 3 席、CUDA 版は代わりの接続 3 本がつながったまま更新でき、終了の予告と再起動の案内が日本語で出た。
- **R-9** の導入先の選択画面に出る初期値は、実機でまだ見ていない（[#408](https://github.com/Liplus-Project/neuron-tickets-library/issues/408)）。

## 実現

- [登録の画面と引数](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library_mcp/native_registration.py)、[トレイ](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/src/neuron_tickets_library_mcp/tray_controller.py)
- [インストーラー](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/packaging/windows/installer.iss)
- [公開の照合](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/packaging/windows/release_verified.py)と[公開の workflow](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/.github/workflows/release.yml)
- [ビルドの workflow](https://github.com/Liplus-Project/neuron-tickets-library/blob/main/.github/workflows/windows-package.yml)
