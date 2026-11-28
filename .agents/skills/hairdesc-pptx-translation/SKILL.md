---
name: hairdesc-pptx-translation
description: HAIRDESCのPowerPoint教材を原本の構造と書式を保って英訳・改訂するとき、または完成版の表示と出版情報を検証するときに使用する。
---

# HAIRDESC教材のPowerPoint英訳

依頼に含まれる教材・ページ・作業段階を最初に記録する。主担当だけがPPTXを編集する。日本語版が正本。教材別・版別に独立したローカル作業領域 `<原文stem>_work/<run>/` を用意する。原本のSHA-256を記録してローカルに複製し、以後はコピーを使う。PPTX、PDF、PNG、メトリクス、監査記録はSSHFS、ネットワーク共有、クラウド同期フォルダの外に置く。

**納品の合否は、Microsoft PowerPointで「印刷に最適」を明示して書き出した配布用PDFそのもので判定する。** 原文・英訳・枠線版は同じ端末、OS、PowerPointビルド、同じフォント環境で直列に描画する。日本語版・英語版の各納品PDFについて、原文から引き継いだ英字を含む表示文字の実書体と、全ページの文字欠け・重なりを[納品用PDFの検査手順](references/edition-publication.md#納品用pdfの検査)で確認する。LibreOfficeをレンダリング・PDF生成・合否判定に使用しない。Computer UseでPowerPointやターミナルを操作しない。PDFからの画像化にはPopplerを使用できる。

## 使い始める

呼び出し例：`$hairdesc-pptx-translation 指定した教材・ページの棚卸しだけを行ってください`。翻訳依頼の場合は原本・ページ範囲・原文保持の例外を明示する。範囲を示す引数は `all` または1始まりのカンマ区切り。プロジェクトのパイロット候補は **HAIRDESC_AMD_GPU_Library_F_20261027.pptx のp.3、5、11、12**（表、模式図、コードと矢印、性能図）。パイロットの英訳には別途その指示が必要。教材名・選択ページはレンダラーに組み込まない。

以下のコマンドはリポジトリ直下から実行する。`QA_PYTHON` は lxml、pypdf、pdfplumber、pypdfium2、Pillow を利用できる同じPython 3.10以降の実行ファイル。検査専用資料の生成には python-pptx 同梱の空のOfficeテンプレートと日本語フォントを使う。実教材は専用エディタで部分更新する。既存環境を優先し、必要なら作業領域内の独立環境を明示的に用意する。Skillはパッケージを自動導入しない。

```sh
s=.agents/skills/hairdesc-pptx-translation
c="$s/scripts/common"
sel=3,5,11,12
: "${QA_WORK:?新しいローカル領域}" "${QA_PYTHON:?Pythonの絶対パス}" "${JAPANESE_PPTX:?正本の絶対パス}"
mkdir -m 700 "$QA_WORK" && mkdir "$QA_WORK/ja" "$QA_WORK/en" "$QA_WORK/boxed"
cp -n "$JAPANESE_PPTX" "$QA_WORK/ja/render_check.pptx"
jp="$QA_WORK/ja/render_check.pptx"
en="$QA_WORK/en/render_check.pptx"
"$QA_PYTHON" -B "$c/pptx_audit.py" inventory --source "$jp" --slides "$sel" --out "$QA_WORK/inventory"
```

既存の作業領域・完成版に上書きしない。上の `mkdir` が失敗したら停止する。`inventory.json` はスライド順、非表示、Notes Slide、シェイプ・グループ・表、Chart/SmartArt、画像、代替テキスト、埋め込み、アニメーション、部品ハッシュと参照元を示す。`allowlist.json` は原本ハッシュ、対象、部品、名前空間付きXPath・元値を束縛する。`manifest.json` は主担当が記入する翻訳マニフェスト。3ファイルとも検査記録として保持する。

## 版を改訂・公開するとき

[シリーズ教材の改訂と納品](references/edition-publication.md) に、正式な日英シリーズ名、翻訳注記、表紙のコード案内・URL・QR、改訂日の付け方、最終PDFの照合手順をまとめる。日本語版を先に確定し、新規英訳はその版を使う。完成済み英語版を改訂するときは、その英語版を起点に公開表示だけを差分更新する。

表紙やフッターを追加する工程と、本文・通常コメント・発表者ノートを英訳する工程に、それぞれの差分検査を適用する。依頼で全編の翻訳と体裁調整が承認されている場合は、代表ページで方法を検証して全編へ進む。元の配置、文字サイズ、強調、矢印、表、コード枠を全ページで保つ。訳文が収まらない箇所は意味を保つ言い換えを先に試し、必要な局所調整を記録して同じPowerPointで確かめる。

## 何を訳すか

- 意味、トーン、文字の強調、色、階層を引き継ぐ。本文、表の項目、図中ラベル、表示フッター、アクセシビリティ用の説明、発表者ノート本文を確認する。用語集の「次世代HPC・AI研究開発支援センター」は **Advanced HPC-AI Research and Development Support Center (HAIRDESC)**。性能の表示用語は **library / end-to-end** とし、コード中の識別子を保持する。
- マニフェストの各範囲には元ページ、部品、シェイプID、グループ・セル、段落、XPath、原文、書式、保護トークンが入る。対応する `target`、変更する書式 `format_changes` と理由を記入する。数値と単位、URL、API・関数、ファイル名・版、コマンド・引数、コードを維持する。必要な専門語は `extra_protected` に追加する。リンク先と、リンク付きの表示文は別に扱う。混在書式・リンク・フィールドをまたいで文字列を結合して書き直さない。
- 全Notes Slideの全テキスト保持シェイプを調べる。訳すのはbodyプレースホルダーの本文だけ。日付・番号等の自動フィールド、ノートのヘッダー・フッター、画像を維持する。本文外にユーザー本文や分類できない表示物があれば停止する。ノート部品のあるページ、非空の本文を持つページ、各本文の段落数（空段落を含む）を前後で照合する。ノートのないページに追加しない。
- **画像は描画で確認する。** 日本語検出とOCRは補助。PNG/JPEG/EMF/WMF/SVGの形式だけで編集可能とは判定しない。ロゴは日本語を含んでも保持する。既に英語の図、保護ロゴ、非表示の継承プレースホルダー等の判断は部品・位置・証拠を `visual_reviews` に記入する。原図の使用、ネイティブ図形での再作成、元画像を保持したラベル置換を検討する際は [編集不能図の規則](references/non-editable-figures.md) を読む。共有画像・共有データ等を変える必要があればその箇所を保留し、別の方法について所有者と合意してから扱う。判読できないラベル・接続先を推測しない。
- 日本語の意図的な本文保持には、翻訳マニフェストとは別に所有者承認済みのJSONを用意する。内容は `source_sha256`、`slides`、`approved`（厳密な範囲ID→理由）。`keep_reason` と同じ理由を記録し、編集・監査の両コマンドに `--exceptions <file>` を渡す。マニフェストの自己申告だけでは本文保持を認めない。

### 所有者が位置と訳文を指定した完全一致置換

指定訳が通常の保護トークン検査に抵触する場合や、等幅のコメント・説明ラベルを訳す場合は、編集manifestとは別に、承認済みの位置と訳文を記録する。編集とcompareの両方に同じ `--exact-approvals <承認JSON> --manuscript <和英対応JSON>` を渡す。編集manifestの `exact_approvals_sha256` は承認JSONの実バイトのSHA-256。承認JSONには `version: 1`、原本の `source_sha256`、対象の `slides`、和英対応JSONの `manuscript_sha256`、`approved_exact_replacements` の配列を置く。

各置換は棚卸し済みの1テキストランに限定する。`slide, part, kind, shape_id, paragraph, paragraph_index, run_index, xpath, range_id` は原本から取得する。段落・ラン番号は各親の中での1始まり、XPathは名前空間付き完全一致。さらに `source_text, target_text, unit, source_role, format_policy, reason` を指定する。和英対応表の各単位には `unit, page, kind, part, shape, paragraph, range_ids, source, translation` を記録する。手動改行・フィールドで区切った元の文字列とラン列から、候補の連結文字列が承認した訳文に一致することを検査する。同じ文が複数箇所にあれば出現ごとに登録する。ワイルドカード、正規表現、範囲を一意に解決できない承認は受け付けない。

`standard_translation` は比例書体の本文・注釈用。`preserve_monospace` はコードコメント、説明ラベル、注釈用で、書式変更は言語属性だけに限定する。コード本体、コマンド、API、識別子、数値・単位、文字列リテラルを保持する。コメントではコメント外のバイトと区切り記号も照合する。承認対象外には従来の検査を適用し、compareには照合した位置・原文・訳文・保護情報を残す。既存ランと既承認の訳文が両立しないときは、競合する実文字列を示し、該当箇所の新たな承認を得てから進める。

Fortran自由形式の通常コメントには `source_role: fortran_comment` と `format_policy: preserve_monospace` を指定し、日本語を含む各ランの位置・原文・訳文を個別に登録する。C/C++コメントは従来どおり `code_comment` を使う。PowerPointのランをコード行ごにつなぎ、文字列の外にある最初の `!` から行末までを判定する。単一・二重引用符の内側の `!`、二重化した引用符、継続した文字列を保護する。コード本体、インデント、`!` の前後の空白、継続記号 `&` は保持する。行頭の `!$acc`、`!$omp`、`!$ompx`、`!$cuf`、その他の `!$` 行、固定形式の `c$acc`・`*$omp` 等の指示行は行全体を保護する。例えば `! FFT` と `長` が別ランなら、後者だけを ` length` にする。登録位置の一致に加え、同じコード行の未登録ランが元のままであることを編集と比較の両方で検査する。

**本文・オプション説明・書式のみの変更**では、和英対応表の単位に `role` と `protected_spans` を明記し、変更する各ランを同じ単位の `approved_exact_replacements` に個別登録する。位置は段落のランを表示順につないだ原文と訳文で数え、手動改行をまたがない。オフセットは0始まりのUnicodeコードポイント。各保護範囲は `{"source_start":0,"target_start":0,"text":"-acc"}` のように記録し、文字列と元のランの対応を保つ。保護範囲がない場合は空配列を指定する。

- `prose`（通常本文）。`「…」` などの一対を英語の `"..."` に変える場合は、和英対応表の `prose_quotes` に `source_start, source_end, target_start, target_end` を登録する。両側の約物を含み、終了位置は範囲外。例えば `「Introduction」` → `"Introduction"` は日英ともに `[0,14)`。両端が別ランならそれぞれを `source_role: prose` で承認する。既存のコード文字列、引用されたパス、オプション値は保持する。`code`・`command` と指定した単位は全体を保護する。コードコメントの翻訳には上記の専用roleを使う。
- `option_description`（オプションの説明）。先頭のオプションを値まで含めて保護範囲に登録し、各変更ランの `source_role` も `option_description` とする。`-gpu=cc90：説明` の場合は `-gpu=cc90` 全体を固定し、直後の区切りを `: `、続く説明を英語にする。コマンド行や別の値への変更には使用しない。
- `format_only`。表示用の英字・数字・ASCII約物の綴りを保持して書体を統一する場合、`source_role` と `format_policy` の両方を `format_only`、`source_text` と `target_text` を同じ値にする。承認ランの `expected_before` に変更対象の元属性、`target_format` に編集manifestの `format_changes` と同じ属性を指定する。例えば `{"latin":"BIZ UDPGothic","lang":"en-US"}` → `{"latin":"Segoe UI","lang":"en-US"}`。元の `latin` はOOXMLの有効なLatin書体、`lang` はランの明示値（属性なしは `null`）。PDFの代替フォントは別に記録する。Latin書体・言語の片方だけも指定できる。本文の翻訳と混在する単位は `role: prose`、全テキストを保持する単位は `role: format_only` とする。コード、東アジア書体、サイズ、色、強調、図形位置は保つ。

原文のASCII引用符についても、明示した一対が日本語の説明文中にあると確認できる場合に限り、その内容を訳せる。単独のASCII文字列やコード・パスの引用と区別できない箇所は保護する。書式のみの変更ではランの文字列全体が自動的に保護され、`protected_spans` に指定した技術要素の書式も保持する。

同じオプション説明の中では、区切りと説明訳を `option_description`、文字列を維持する表示ランの書体・言語を `format_only` として、元の部品・完全XPath・range IDごとに登録する。両方を未変更の正本に対して検査してから一緒に適用する。通常の英文中の数字・ASCII約物だけのランや、表・本文に表示する製品名も位置を限定して書体を指定できる。表はセルを含むXPathで特定する。コード、指示行、シェルコマンドの継続行、数式、固定フィールドと文字列リテラルの書式を保つ。

## 書式と部分編集

本文中のAPI名など、綴りを保護したまま表示書体だけを統一する場合は、元の文脈を確認し、該当する完全一致ランIDを和英対応表の `display_font_ranges` に指定する。コード中の使用、オプション、パス、文字列リテラルはこの指定の対象外。

実描画で必要になった文字サイズは、書体だけの承認とは別に `layout_sizes` にランID、元サイズ `before`、整数ptの `after`、`reason` を登録する。説明枠の幅・位置は従来の `adjustments` で `purpose: text_layout` を明示する。枠内の折返し・余白は `frame_layout` に部品、shape ID、元の `a:bodyPr` の完全XPath、属性名、元値・新値、理由を登録する。余白の単位はEMU。コード枠やコマンド枠は元位置に保つ。

英文プロポーショナル書体は **Segoe UI**。本文は原文の適合サイズを尊重し、原則12 pt以上の整数。フッターは例外。コード等の等幅書体とサイズを保つ。原文に明示値がなければ、段落・プレースホルダー・マスター・テーマの継承と自動調整を確認し、未確定の描画値を推測で埋めない。

訳文を原文サイズで描画する。干渉する枠の幅、改行、行間、配置の順に検討し、原文で一行ならできる限り一行を維持する。`wrap`・マージン・自動調整を考慮し、自動縮小枠は寸法を保つ。それでも必要なときだけ該当範囲を縮小する。全体を一括縮小しない。サイズの原文指定値・描画値、変更値、理由、元サイズでの描画結果をページ・シェイプ・段落別に残す。幅等を後から変更したら元サイズに戻して再描画し、不要になった縮小を取り消す。

**余白と対応関係は翻訳対象の全ページで確認する。** 日英のPowerPoint製PDFを並べ、文字の長さや改行が変わった箇所では、枠や中心座標だけでなく、実際に見える文字の端と対応する番号・矢印・図形・吹き出しとの間隔を比較する。原文ではひとまとまりに読めた要素が離れて見える、または別の要素に対応するように見える場合は、はみ出しがなくても修正対象とする。

対応関係が明確なら、追加指示を待たず主担当が関係する要素だけを局所調整し、再描画してまとまり・対応先・干渉の有無を確認する。まずラベル側の調整を検討し、原文の矢印の始終点、形状、向き、線種、色、接続先、重なり順を保つ。原文で意図された余白は保持し、空きが増えたことだけを理由に動かさない。対応先を特定できない箇所は、位置と判断できない理由を報告して保留する。

`format_changes` の例は `{"latin":"Segoe UI","lang":"en-US","size_pt":16}`。不要なキーを入れない。局所配置変更は既存の `adjustments` に棚卸し済みgeometry ID、`before`（元XMLの文字列）、`after`（整数EMU）、`reason` を記す。`reason` には対応する要素、移動方向・量（ptまたはmm）、余白を調整する理由を残す。ページ・図形IDは個別記録に用い、特定ページや固定距離を一般の合否条件にしない。許可リストの範囲外の変更は行わず、その制約を報告する。

```sh
a="$QA_WORK/inventory/allowlist.json"
m="$QA_WORK/inventory/manifest.json"
"$QA_PYTHON" -B "$c/apply_translation.py" --source "$jp" --output "$en" --slides "$sel" --allowlist "$a" --manifest "$m"
"$QA_PYTHON" -B "$c/pptx_audit.py" compare --source "$jp" --english "$en" --slides "$sel" --allowlist "$a" --manifest "$m" --dotnet "$DOTNET_BIN" --validator "$VALIDATOR_DLL" --out "$QA_WORK/comparison.json"
"$QA_PYTHON" -B "$c/boxed_copy.py" --source "$en" --output "$QA_WORK/boxed/render_check.pptx" --slides "$sel"
```

エディタは入力から許可リストを再計算し、許可された対象だけを適用する。監査側は対象外部品の展開後バイト列を照合し、対象XMLでは承認した値を元に戻して残りを独立に比較する。マスター、レイアウト、テーマ、画像、埋め込み、relationship、アニメーション、対象外のノート・ページを保護する。未知の構造・共有データ・許可外差分・参照切れを成功扱いにしない。原本と候補に同じ公式 OpenXmlValidator（Microsoft365プロファイル、全エラー）を実行し、種類・ID・部品・位置・発生数を含む差集合の新規0件を要求する。既存エラーは原本の記録に残す。

## PowerPointでの確認

Macでは所有者が指定した `~/Documents/HAIRDESC-PPTX-Work/` 配下のローカルコピーを使う。SSHFS、`/private/tmp`、PowerPointのアプリコンテナを作業領域にしない。入口は `scripts/macos/render.py`。排他ロック下で固定入力 `~/Documents/HAIRDESC-PPTX-Work/exchange/render-input.pptx` へ複製し、`/usr/bin/open` を1回だけ送り、コンパイル済みAppleScriptで名前とfull nameを照合する。照会はAppleEvent 3秒、Shell側最大5秒、全体120秒。openを再送しない。既存のPowerPointに資料があれば停止し、正常時もPowerPoint全体は終了しない。異常時はopen要求・対象同定・PDF書出し開始の状態と所有PIDを保存し、不明な資料やロックを自動整理しない。

固定入力を上書きする前に、PowerPointに資料が開いていないことを照会する。入力元のコピー前後と固定入力のSHA-256を照合する。固定一時PDFは同じexchangeの `render-output.pending.pdf`。前回の未完了状態・既存pending PDF・所有不明の入力があれば停止し、削除して再開しない。PDFの存在・非空・可読性・全ページ数を検査してから最終PDFへ確定し、同定した資料だけを閉じる。固定入力は保持し、実行ID別のログ・入力/PDFハッシュを別に残す。watcherと直接実行を同時に使わない。

アクセス許可の操作は所有者が行う。修復ダイアログでは停止し、修復後の資料を原本の正常描画として採用しない。表示時とPDF出力時の許可を別々に記録し、表示できただけで無人実行可能と判定しない。初回検証は `--observation <JSON>` を指定し、`owner_confirmed: true`、`repair: false` と許可の観察を記録してからPDFへ進む。

次のコマンドは作業中の日英比較・枠線確認用である。`pdf_audit.py` は翻訳マニフェストの範囲を検証する。完成版の引渡しには、配布用PDFの全表示範囲を別途照合する。
```sh
exchange="$HOME/Documents/HAIRDESC-PPTX-Work/exchange"
mkdir -p "$exchange"
for part in ja en boxed; do
  "$QA_PYTHON" -B "$s/scripts/macos/render.py" \
    "$QA_WORK/$part/render_check.pptx" "$QA_WORK/$part/render_check.pdf" \
    --exchange "$exchange" --report "$QA_WORK/$part/render-report.json" || exit 1
done
"$QA_PYTHON" -B "$c/pdf_audit.py" --pptx "$en" --pdf "$QA_WORK/en/render_check.pdf" \
  --original-pdf "$QA_WORK/ja/render_check.pdf" --manifest "$m" --comparison "$QA_WORK/comparison.json" --out "$QA_WORK/pdf-audit.json"
```

非表示の元ページ番号を記録する。現行Mac入口は入力の書体・表示設定を変更しない。非表示ページの包含と特殊fixtureの実機検証は保留し、必要時はPowerPoint自身で作成・保存した既知正常な検査資料で確認する。最終PDFと同じファイルシステムの一時PDFを検査し、正常な場合だけ出力を確定する。ロックは別プロジェクトとも共通。競合、権限・ファイルアクセスダイアログ、PowerPoint未導入、人的編集中、所有不明、ページ欠落・破損で停止。所有不明時は一時ファイル・ロックを残し、利用者の資料・PowerPointを閉じない。中断ロックの整理は所有者が資料の状態とロック記録を確認してから行う。

独立の検査資料で、PowerPoint内でSegoe UIを指定したRegular/Boldの英文がPDFでどの埋め込みフォントを使ったか調べる。Shellのフォント一覧にないことだけでは停止しない。実英訳でも各翻訳範囲を英訳PDFのページ・文字・位置に照合し、元指定・継承、実フォント、PDF上のサイズと未確認を区別する。ノートはOOXML書式検査、代替テキストは非表示。macOSの収まり判定は**PowerPoint製PDFと枠線付き版の目視**であり、PowerPointのテキスト枠実測メトリクスではない。置換、アウトライン化、重複文字列などで対応を特定できない場合は保留する。

原文・英訳・枠線版を同じ解像度でページ順に比較する。標準は **300 dpi**（例 `pdftoppm -f 5 -l 5 -r 300 -png "$QA_WORK/en/render_check.pdf" "$QA_WORK/en/p5"`）。細線・矢じり・文字の衝突を判別しにくければ、同じ箇所だけ600 dpiで確認する。英訳による文字形状の差があるので、単純な画素一致率を合否基準にしない。

WindowsはWindows PowerShellからの直接実行が標準。作業先・入力はローカルディスクに置く。

```powershell
$s = Join-Path $PWD '.agents\skills\hairdesc-pptx-translation\scripts\windows'
& "$s\render.ps1" -Source "$env:QA_WORK\en\render_check.pptx" -Output "$env:QA_WORK\en\render_check.pdf" -Python $env:QA_PYTHON
# 監視を選ぶ場合だけ別の実行で起動する。直接実行とは排他。
& "$s\render_watch.ps1" -Root $env:QA_WORK -Python $env:QA_PYTHON
```

Windows版のメトリクスには表セル・入れ子グループの文字領域を含める。refitは明示的な `-Refit` と別の `.refit.pdf` 出力を指定した診断用コピーだけ。本番の確認は通常版で行う。Windows COMが実機未試験の段階ではその旨を明記する。

## 再現試験と引渡し

公式.NET 10 SDKはローカルの `DOTNET_BIN` を使用する。検証器のソースをローカル作業先へ複製し、同梱の `packages.lock.json` を使う。初回の承認済み取得に限り次のrestoreを行い、SDKの版・配布元のSHA-512とNuGetのcontentHashを記録する。

```sh
export DOTNET_CLI_HOME="$QA_WORK/dotnet-home" DOTNET_CLI_TELEMETRY_OPTOUT=1
export NUGET_PACKAGES="$QA_WORK/packages"
cp -R "$c/openxml-validator" "$QA_WORK/validator"
"$DOTNET_BIN" restore "$QA_WORK/validator/Validator.csproj" --locked-mode --configfile "$QA_WORK/validator/NuGet.Config" -p:NuGetAudit=false
"$DOTNET_BIN" build "$QA_WORK/validator/Validator.csproj" -c Release --no-restore
VALIDATOR_DLL="$QA_WORK/validator/bin/Release/net10.0/Validator.dll"
DOTNET_BIN="$DOTNET_BIN" VALIDATOR_DLL="$VALIDATOR_DLL" "$QA_PYTHON" -B "$c/test_fortran_comments.py"
DOTNET_BIN="$DOTNET_BIN" VALIDATOR_DLL="$VALIDATOR_DLL" "$QA_PYTHON" -B "$c/test_approval_context.py"
"$QA_PYTHON" -B "$c/verify_fixture.py" --platform static --dotnet "$DOTNET_BIN" --work "$QA_WORK/static"
# 合成fixtureのmacOS描画は停止中。既知正常な資料には上のrender.pyを使用する。
```

静的監査用fixtureは原本とは独立した2枚（うち1枚非表示）。PowerPoint互換性は未確認であり、実描画検証の入力としては使用しない。画像内日本語、接続済みコネクタ、自動縮小枠、箇条書き、混在書式、ハイパーリンク、ノート本文・番号を含む。自動検査結果と人による視覚判定を分けて記録する。

レビュー担当はすべて読み取り専用。使えない場合は主担当が次の5工程を独立に順番に行う。対象ハッシュ、ページ・シェイプID、指摘、証拠、判定、担当方式を作業記録に残す。

1. **翻訳内容確認** — 意味、トーン、用語、数値、コード、表・画像内・代替テキスト・ノートの訳抜けと不必要な追記。
2. **ページレイアウト確認** — 日英のPDFを並べ、強調、色、行間、表、余白と要素のまとまりを確認する。納品時は印刷用PDFの全ページで、文字の端・最終行がページ端、図、ロゴ、フッターに隠れていないかを見る。
3. **矢印・接続確認** — 始終点の相手、形状・向き・線種を確認し、番号・ラベルの見える文字端と対応先との間隔を日英で比較する。納品PDFで引出線の途中と矢じりもたどり、別の行やコードの文字を横切っていないか、局所調整後も元の対応関係を読めるかを確認する。
4. **テキストボックス確認** — 枠線版で折り返し・余白・セル境界を調べ、印刷用PDFで末尾の約物、識別子のアンダースコア、指示行の先頭まで読めることを確かめる。
5. **最終チェックリスト確認** — 原本ハッシュ、対象部品・ページとノート数、保護トークン、新規SDKエラー0に加え、印刷設定の記録、全表示文字の書体照合、全ページの表示判定が納品するPPTX・PDFのSHA-256に対応することを確認する。

指摘は主担当が修正し、影響する監査とレビューを新しいハッシュでやり直す。作業中の部分確認には確定済みPDF・画像・監査結果を再利用できる。納品時は配布候補の全ページを検査し、照合できたPPTXと印刷用PDFを一組で引き渡して読み戻しのハッシュを確認する。新規の英訳PPTXは正本の隣へ `<原文stem>_EN.pptx` として排他的に配置する。パイロット、検査用の枠線版・refit版、未検証の部分訳はローカル作業領域に保持する。
