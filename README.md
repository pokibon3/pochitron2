# pochitron2

Positronベースのペンプロッタです。
カードサイズのテーブルをCore XY で動かして描画します。ボディは130ｍｍサイズの八角形ベースで、ペンは固定した位置でソレノイドにより上下します。

<p align="center">
  <img src="penplotter/img/manual/cover_assembly_clear.png" alt="pochitron2 の完成図" width="360">
</p>

## 仕様

- **ベース**：130mm 角の八角形、3 層構造（BASE_BOTTOM / BASE_BODY / BASE_TOP）
- **XY 機構**：Y 軸 MGN12 100mm、X 軸 MGN9 120mm。ベルト 1 本と 2 モーターで動かす
- **ペンヘッド**：リニアガイド LWL7B とソレノイドでペンを上げ下げ
- **制御**：AtomS3R ＋ BTT SKR Pico、ファームウェアは [ESP32Klipper](https://github.com/pokibon3/ESP32Klipper)（Klipper のホストを ESP32 に移植したもの）
- **電源**：USB PD（デコイ基板）

## 関連リポジトリ

| リポジトリ | 内容 |
| --- | --- |
| [ESP32Klipper](https://github.com/pokibon3/ESP32Klipper) | 本体のファームウェア。Klipper のホストを ESP32 に移植したもの（Moonraker/Mainsail 対応） |
| [ESP32KlipperRemocom](https://github.com/pokibon3/ESP32KlipperRemocom) | ESP32Klipper 用のリモコン。WiFi で本体に接続し、CYD などのタッチパネル付きボードや M5StickS3 から操作する。CYD 用ケースの設計データも収録 |

## 組立マニュアル

[penplotter/manual/pochitron2_assembly_manual.pdf](penplotter/manual/pochitron2_assembly_manual.pdf)

パーツリスト（印刷部品・購入品・ねじ）、11 の組立工程、配線、ファームウェアの書き込みまでを載せています。元の文書は [pochitron2_assembly_manual.md](penplotter/manual/pochitron2_assembly_manual.md) で、`build_manual.py` で PDF にします。

## フォルダ構成

| フォルダ | 内容 |
| --- | --- |
| [penplotter/](penplotter/) | 現行版（ペンプロッター専用）。組立図 `pochitron2_v7.sc`、部品 `parts_sc/`、印刷用 `stl/`、図 `img/`、マニュアル `manual/`、要求仕様 `REQUIREMENTS.md` |
| [3dp/](3dp/) | 3D プリンター版（Z 軸あり、v6）。**開発中** |
| [klipper/](klipper/) | Klipper の設定 `printer.cfg` とサンプル G-code |
| [parts/](parts/) | 元になった STEP などの部品データ |
| [doc/](doc/) | 参考資料（SKR Pico のマニュアル、ソレノイドドライバの回路図など） |
| [archive/](archive/) | 旧版 v2〜v5 |

CAD データは SolidCraft の `.sc` 形式です。印刷する部品の STL/3MF は `penplotter/stl/` にあり、同じ部品を複数使う場合もファイルは 1 つです。

## ライセンス

| 対象 | ライセンス |
| --- | --- |
| 設計データ（CAD、STL/3MF、図、マニュアルなど） | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ja)（非営利なら改変・再配布可、クレジット表記と同じライセンスでの公開が条件） |
| [klipper/](klipper/) | [GPL-3.0](klipper/LICENSE) |
| `parts/` の他者の部品データ（SKR Pico、AtomS3 など） | それぞれの作者の元のライセンス |

機構は 3D プリンター Positron（CC BY-SA 4.0）を参考にしていますが、CAD データはすべて作者が新たに作成したもので、Positron のデータは含みません。詳しくは [LICENSE](LICENSE) を参照してください。

## 作者

Kimiwo@pokibon
