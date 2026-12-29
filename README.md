# pochitron2

3Dプリンター Positron をベースにした小型のペンプロッタです。
カードサイズのテーブルを CoreXY で前後左右に動かして描画します。ボディは 130mm 角の八角形で、ペンは定位置に固定し、ソレノイドで上げ下げします。

<p align="center">
  <img src="penplotter/img/manual/cover_assembly_clear.png" alt="pochitron2 の完成図" width="360">
</p>

## 仕様

- **ベース**：130mm 角の八角形。BASE_BOTTOM / BASE_BODY / BASE_TOP の3層構造
- **XY機構**：Y軸は MGN12（100mm）、X軸は MGN9（120mm）。1本のベルトを2個のモーターで駆動
- **ペンヘッド**：リニアガイド LWL7B とソレノイドでペンを上下
- **制御**：AtomS3R ＋ BTT SKR Pico。ファームウェアは [ESP32Klipper](https://github.com/pokibon3/ESP32Klipper)（Klipper のホスト部分を ESP32 に移植したもの）
- **電源**：USB PD（デコイ基板で給電）。オプションの**バッテリーボトム**でモバイルバッテリーを底面に内蔵

## オプション：バッテリーボトム（電池で動かす）

<p align="center">
  <img src="penplotter/img/9_Pochitron_Btm.jpeg" alt="電池を取り付けた pochitron2 の底面" width="280">
  <img src="penplotter/img/10_Pochitron2_Btm2.jpeg" alt="L 型コネクタの USB-C ケーブルを電池に挿した状態" width="280">
</p>

**バッテリーボトム**（BODY_BTM5_BATT）は、モバイルバッテリーを本体の下に収める底板です。標準の底板（BODY_BTM5）と付け替えます。

- **電池**：HIDISC HDDA-MBPD20W05TABK（5000mAh、PD20W、購入先：ダイソー（DAISO））専用。工具なしで着脱
- **ケーブル**：両端 Type-C、PD 対応。電池側が L 型コネクタで太さ 5mm までなら、内部に通せる
- **ねじ**：標準の M3x12 のうち 1 本を M3x16 に替える
- **高さ**：本体が標準より 8mm 高くなる

取り付け方は[組立マニュアル](penplotter/manual/pochitron2_assembly_manual.pdf)の「オプション：バッテリーボトム」、使い方は[取扱説明書](penplotter/manual/pochitron2_user_manual.pdf)にあります。印刷用データは [BODY_BTM5_BATT.stl](penplotter/stl/BODY_BTM5_BATT.stl)、CAD データは [BODY_BTM5_BATT.sc](penplotter/parts_sc/BODY_BTM5_BATT.sc)、部品表は [pochitron2_bom.xlsx](penplotter/manual/pochitron2_bom.xlsx) の「オプション（電池）」シートです。

## オプション：pochitrack（履帯の走行機構）

<p align="center">
  <img src="penplotter/img/12_PochiTrack_Side.jpeg" alt="pochitrack に載せた pochitron2" width="280">
  <img src="penplotter/img/11_PochiTrack_Front.jpeg" alt="pochitrack に載せた pochitron2 の前面" width="280">
</p>

**pochitrack** は、pochitron2 を載せて走る履帯（クローラー）の台車です。130mm 角の八角形の台に本体を置くだけで載り、スマートフォンのアプリ「UGOKU Pad」から BLE で操縦します。

- **駆動**：TT モーター 2 個で左右の履帯を別々に駆動。車体・車輪・履帯は3Dプリント
- **制御**：AtomS3 Lite または AtomS3R ＋ M5Stack Atomic Motion Base（本体とは別。電源も独立）
- **条件**：本体の底板はバッテリーボトム（BODY_BTM5_BATT）専用

本体と pochitrack を合わせた全体の組立図は [pochitron2_pochitrack.sc](pochitron2_pochitrack.sc)（SolidCraft）です。作り方は[組立マニュアル](penplotter/manual/pochitron2_assembly_manual.pdf)の「オプション：pochitrack」、設計データと印刷設定は [pochitrack/](pochitrack/)、部品表は [track_bom.xlsx](pochitrack/track_bom.xlsx)、ファームウェアは [firmware/track_test/](pochitrack/firmware/track_test/) にあります。

## 関連リポジトリ

| リポジトリ | 内容 |
| --- | --- |
| [ESP32Klipper](https://github.com/pokibon3/ESP32Klipper) | 本体のファームウェア。Klipper のホスト部分を ESP32 に移植したもので、Moonraker / Mainsail に対応 |
| [ESP32KlipperRemocon](https://github.com/pokibon3/ESP32KlipperRemocon) | ESP32Klipper 用のリモコン。WiFi で本体に接続し、CYD などのタッチパネル付きボードや M5StickS3 から操作できる。CYD 用ケースの設計データも収録 |
| [PenPlotterApp](https://github.com/pokibon3/PenPlotterApp) | ペンプロッタ Fraxinus0pen 用のソフトウェア（iPad 用描画アプリ `penplot.html`、Klipper の設定、reTerminal のサービス）。pochitron2 用の描画アプリも `web/pochitron2/` に収録（使い方は[「pochitron2 版」](https://github.com/pokibon3/PenPlotterApp#pochitron2-版)を参照） |

## 組立マニュアル

[penplotter/manual/pochitron2_assembly_manual.pdf](penplotter/manual/pochitron2_assembly_manual.pdf)

部品リスト（印刷部品・購入品・ねじ類）、全11工程の組立手順、配線、ファームウェアの書き込み方法を掲載しています。原稿は [pochitron2_assembly_manual.md](penplotter/manual/pochitron2_assembly_manual.md) で、`build_manual.py` で PDF に変換します。

### 部品表（BOM）

[penplotter/manual/pochitron2_bom.xlsx](penplotter/manual/pochitron2_bom.xlsx)

マニュアルの部品リストをもとにした Excel ファイルです。印刷部品・購入品・ねじ／ナット／ワッシャの数量と、各ねじの使用箇所をまとめています。購入先などを手入力しているので、`build_bom.py` は既存のファイルを上書きしません（`--force` で作り直すと手入力は消えます）。

## 取扱説明書

[penplotter/manual/pochitron2_user_manual.pdf](penplotter/manual/pochitron2_user_manual.pdf)

電源の入れ方、WiFi の設定、カードの入れ方、キー・Mainsail・iPad からの描き方、G-code の作り方、困ったときの対処を掲載しています。原稿は [pochitron2_user_manual.md](penplotter/manual/pochitron2_user_manual.md) で、`build_manual.py user` で PDF に変換します。

## フォルダ構成

| フォルダ | 内容 |
| --- | --- |
| [penplotter/](penplotter/) | 現行版（ペンプロッタ専用）。組立図 `pochitron2_v7.sc`、部品データ `parts_sc/`、印刷用データ `stl/`、図 `img/`、マニュアル `manual/`、要求仕様 `REQUIREMENTS.md` |
| [3dp/](3dp/) | 3Dプリンター版（Z軸付き、v6）。**開発中** |
| [pochitrack/](pochitrack/) | オプションの履帯の走行機構 **pochitrack**。設計スクリプト（CadQuery）、印刷用データ `stl/`、`step/`、部品表、ファームウェア `firmware/` |
| [klipper/](klipper/) | Klipper の設定ファイル `printer.cfg`（Raspberry Pi 上の Klipper で動かしていた頃のもの） |
| [gcodes/](gcodes/) | pochitron2 用の G-code（名刺、クリスマスカード、年賀状、3DBenchy、2DUnchy、ベルト、組立図、らせんと正方形の試し描き、テスト用の `test/`、本体から取ったバックアップ `backup_20261220/` と `backup_20261229/`（`printer.cfg` も含む））。描画範囲 X 0.7〜78.7mm、Y 3〜53.35mm に合わせて作成 |
| [tools/card/](tools/card/) | 名刺やカードの G-code を生成するスクリプト（`mkpochi.py`：pochitron2 の名刺、`mkcard.py`：秋葉原ロボット部の名刺、`mkxmas.py`：クリスマスカード、`mknewyear.py`：年賀状（`tracelib.py`：イラストをなぞる処理）、`mkopenforce.py`：秘密結社オープンフォースの名刺、`gcode_preview.py`：SVG でプレビュー） |
| [parts/](parts/) | 設計に使った STEP などの部品データ |
| [doc/](doc/) | 参考資料（SKR Pico のマニュアル、ソレノイドドライバの回路図など） |
| [archive/](archive/) | 旧版（v2〜v5） |

CAD データは SolidCraft の `.sc` 形式です。印刷部品の STL/3MF は `penplotter/stl/` にあります。同じ部品を複数個使う場合も、ファイルは1つです。

## ライセンス

| 対象 | ライセンス |
| --- | --- |
| 設計データ（CAD、STL/3MF、図、マニュアルなど） | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ja)（非営利に限り改変・再配布可。クレジットの表記と、同じライセンスでの公開が条件） |
| [pochitrack/firmware/](pochitrack/firmware/)、`pochitrack/`・`penplotter/`・`3dp/`・`archive/` の自作スクリプト（`*.py`） | [MIT](LICENSE-MIT)（スクリプトで作った CAD データや図は CC BY-NC-SA 4.0） |
| [klipper/](klipper/)、[tools/card/](tools/card/) のスクリプト | [GPL-3.0](klipper/LICENSE) |
| `tools/card/kvg/`（KanjiVG の字形データ）、`tools/card/hershey/`（Hershey フォント） | [CC BY-SA 3.0](http://kanjivg.tagaini.net)、[SIL OFL 1.1](tools/card/hershey/OFL.txt) |
| `tools/card/land-50m.json`（[world-atlas](https://github.com/topojson/world-atlas) の地図データ） | ISC（元データの Natural Earth はパブリックドメイン） |
| `tools/card/openforce_logo.png`（秘密結社オープンフォースのロゴ） | 権利は秘密結社オープンフォースに帰属 |
| `gcodes/` のうち、他者のモデルや画像から作成したもの（3DBenchy など） | それぞれの元データのライセンス |
| `parts/` のうち、他者の部品データ（SKR Pico、AtomS3 など） | それぞれの作者によるライセンス |

機構は3Dプリンター Positron（CC BY-SA 4.0）を参考にしていますが、CAD データはすべて作者が新規に作成したもので、Positron のデータは含んでいません。詳しくは [LICENSE](LICENSE) を参照してください。

## 作者

Kimiwo@pokibon
