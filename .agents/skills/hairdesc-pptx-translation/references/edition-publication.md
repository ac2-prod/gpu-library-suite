# HAIRDESC教材の版を改訂・公開する

## 表紙と版の日付

| 表示 | 日本語版 | English edition |
|---|---|---|
| シリーズ名 | HAIRDESC GPUプログラミング教材 | HAIRDESC GPU Programming Material |
| コード案内 | サンプルコードは以下のURLから入手できます． | Sample code is available at the following URL. |
| 翻訳注記 | 英語版にのみ掲載 | These slides were translated into English by Codex from the Japanese original. |

シリーズ名と個別教材の題名・対象区分を別々に表示する。表紙には、コード案内に続けて <https://hairdesc.jp/gpumaterial/gpumaterial-code/> を可読文字で表示し、同じURLをクリック先およびQRコードの内容にする。QRの周囲に4モジュール以上の余白を設ける。登録・ログインの案内はリポジトリのREADMEに置く。

入力ファイル名の日付は版の識別子として引き継ぐ。各版の改訂日は完成日の日本時間で決める。新規英訳は翻訳・体裁調整の完了日、既存英訳の改訂はその改訂日を使う。スライド、マスター、レイアウトの表示フッター、日付、クレジットの版表示を確認する。測定日、引用文献、ソフトウェアの版、コード中の数値は原本を維持する。

## 入力を選ぶ

1. 原本のファイル名、SHA-256、スライド順、ノート、メディアを棚卸しし、ローカルの新しい作業領域に元版を保全する。日本語版の共通表示を更新して日付とハッシュを記録する。
2. **完成済み英語版の改訂**では、その英語版の複製から共通表示を更新する。表紙の変更対象を列挙し、日本語版更新と関係のない本文、ノート、図・書式の一致を調べる。
3. **新規英訳**では、確定した日本語版を起点にする。英語の表紙等の出版表示を適用した作業版を本文翻訳の基準にし、本文・表・通常コメント・ノートを翻訳する。原本に由来する技術説明と図の食い違いを見つけた場合は、双方の記載とページを記録し、技術内容の変更はその編集範囲で個別に判断する。

## 出版表示を適用・検査する

付属のエディタは、HAIRDESCライブラリ編の16:9表紙に対応する。中央タイトルと所属のプレースホルダー、対象区分を入力から照合する。既存の題名・所属・ロゴ・本文の座標と文字サイズを維持し、空いている場所にシリーズ名、日付、案内、リンク、QR、英語版の注記を配置する。他の表紙では原本の配置を確認し、使用可能な範囲に合わせて位置を決める。

- 作業コピーと出力はMacまたはWindowsのローカルディスクに置く。QR生成にはReportLabとPillowを使用する。以下の例では入力系統を表す「AMD」「Fortran」「ja」を該当版に合わせて指定する。入力・出力・記録は別々のファイル名にする。
- 出版表示の差分は、登録された表紙シェイプ・URL関係・QR画像、既存フッターと版の日付の範囲で比較する。公開表示が確定した後の本文翻訳には通常の部品・XPath監査、コード検査、公式Open XML検証を適用する。表や本文の製品名・数字・約物は、元文字列と対象属性を固定する既存の `format_only` 指定で書体を整える。コード、引用リテラル、数式、コマンド、Fortran指示行はそれぞれの保護規則で検査する。

~~~sh
s=.agents/skills/hairdesc-pptx-translation
c="$s/scripts/common"
edition_day=$(TZ=Asia/Tokyo date +%F)
"$QA_PYTHON" -B "$c/edition_cover.py" "$source_copy" "$published_copy" \
  --language ja --vendor AMD --code Fortran --date "$edition_day" --report "$QA_WORK/edition.json"
"$QA_PYTHON" -B "$c/edition_audit.py" "$source_copy" "$published_copy" \
  --language ja --date "$edition_day" --report "$QA_WORK/edition-compare.json"
"$QA_PYTHON" -B "$c/test_edition_publication.py"
~~~

## 表示確認と引渡し

- 原本と完成版を同じPowerPoint・フォント環境で直列に描画する。翻訳・体裁調整を一つの工程とし、新規英訳は全ページ、差分改訂は変更表示と継承範囲を確認する。実際の文字端と図・番号・矢印との間隔を見て、表紙だけでなく本文、表、コード枠、注釈の元の書式も保つ。文字の長さが変わった箇所は発表者が読み上げたときの意味にも照らして調整する。
- **最終PDFの表紙**で、案内・可読URL・版の日付、英語版の翻訳注記を確認する。PDFのリンク注釈を読み、文字列とQRのリンクが正しい場所にあることを照合する。表紙PDFを画像に描画してQRデコーダーで実際に復号し、結果と可読URLを照合する。埋め込んだPNGの復号だけでPDF確認済みとはしない。公開先が認証を要求する場合でも、教材のURL・リンク・復号結果は検証できる。
- 最終PPTXとPowerPoint製PDFのスライド数・ページ数・ハッシュを記録する。日本語版と対応する `_EN` 版を指定先へ配置し、既存版更新時は旧版を保全する。最後に納品先から読み戻し、検証済みのハッシュと照合する。


macOSでは、最終PDFから表紙を画像化して次のように検証できる。PopplerのPDF情報にはテキストとQRのリンク先が現れ、Apple Visionは画像のQRを復号する。Windowsでは同じ表紙画像をQRデコーダーで読み、表示したURLと照合する。

~~~sh
pdftoppm -f 1 -l 1 -singlefile -r 144 -png "$final_pdf" "$QA_WORK/cover"
pdfinfo -f 1 -l 1 -url "$final_pdf"
xcrun swift "$s/scripts/macos/check_cover_qr.swift" "$QA_WORK/cover.png"
~~~
