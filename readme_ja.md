<p align="center">
  <img src="assets/Listency.png" alt="Listency" width="520" />
</p>

<h1 align="center">Listency</h1>

<p align="center">
小規模ビジネス向けに AI 電話アシスタントを動かす、ローカルファーストのデスクトップアプリです。
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="readme_cn.md">简体中文</a> · <a href="readme_ja.md">日本語</a>
</p>

<p align="center">
  <img alt="Tests" src="https://img.shields.io/badge/tests-unittest%20passing-brightgreen" />
  <a href="https://github.com/Talen-520/Listency/actions/workflows/windows-packaged-smoke.yml">
    <img alt="Windows packaged smoke" src="https://github.com/Talen-520/Listency/actions/workflows/windows-packaged-smoke.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/macos-packaged-smoke.yml">
    <img alt="macOS packaged smoke" src="https://github.com/Talen-520/Listency/actions/workflows/macos-packaged-smoke.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/release-draft.yml">
    <img alt="Release draft" src="https://github.com/Talen-520/Listency/actions/workflows/release-draft.yml/badge.svg" />
  </a>
  <a href="https://github.com/Talen-520/Listency/releases">
    <img alt="Releases" src="https://img.shields.io/github/v/release/Talen-520/Listency?include_prereleases&label=release" />
  </a>
  <a href="https://github.com/Talen-520/Listency/actions/workflows/coverage.yml">
    <img alt="Coverage" src="https://github.com/Talen-520/Listency/actions/workflows/coverage.yml/badge.svg" />
  </a>
  <img alt="Python" src="https://img.shields.io/badge/python-%3E%3D3.11-blue" />
  <img alt="Last commit" src="https://img.shields.io/github/last-commit/Talen-520/Listency?label=last%20commit" />
</p>

## インターフェースプレビュー

<details open>
  <summary><strong>ダークテーマ</strong></summary>
  <br />
  <a href="assets/dark.png">
    <img src="assets/dark.png" alt="Listency ダークテーマのダッシュボード" width="100%" />
  </a>
</details>

<details>
  <summary><strong>ライトテーマ</strong></summary>
  <br />
  <a href="assets/light.png">
    <img src="assets/light.png" alt="Listency ライトテーマのダッシュボード" width="100%" />
  </a>
</details>

## Listency とは？

Listency は、小規模ビジネスがローカルのデスクトップアプリから AI 電話アシスタントを運用できるようにするアプリです。

店舗、ホテル、レストラン、サロン、クリニック、サービス業などが電話番号を AI 音声エージェントにつなげることで、顧客からの電話に応答し、営業時間やサービス内容を説明し、予約に必要な情報を集め、よくある問い合わせに対応し、必要に応じて人へ転送し、会話記録を後から確認できます。

Listency は非技術者の事業者向けに作られています。カスタム backend、クラウドダッシュボード、コールセンター基盤を用意しなくても、シンプルなローカル操作画面から使えます。

Listency は macOS と Windows でローカル実行できます。API key、事業情報、transcripts、tool calls、logs はユーザーの PC に保存されます。電話機能を有効にすると、Listency は一時的な安全な tunnel を作成し、Twilio からの着信をローカルアプリへ転送できるようにします。

## 主な機能

- 着信対応用の AI 電話アシスタント
- 自分の PC 上で音声エージェントを実行でき、外部ホスティング不要でいつでも停止可能
- 実際の電話番号を接続する前に使えるマイクテストモード
- 選択した AI provider とモデルに応じた多言語音声会話
- 営業時間、サービス、価格、ポリシー、FAQ、予約ルールを保存できるローカル事業ナレッジベース
- 候補枠の空き確認、不足情報チェック、スタッフ最終確認の境界を含む予約情報収集
- 人の対応が必要な会話の call transfer
- 会話完了時に AI 側から通話終了
- オーナー対応が必要なタスク用の follow-up Inbox と任意のデスクトップ通知
- Conversation transcripts、tool call 履歴、phone call 履歴、runtime logs
- 通話結果、フォローアップ依頼、ツール利用、オーナー確認事項を確認できるローカル分析
- 実際の通話テスト前に主要なエージェントフローを確認できるローカル評価センター
- provider、電話接続、runtime 問題の切り分けに使える diagnostics export
- API key、事業データ、logs、transcripts のローカルファースト保存
- macOS と Windows 向けデスクトップアプリ体験
- 自動の安全な tunnel による Twilio 電話番号接続

**開発版の新機能（v0.5.1 には未収録）：** 初期設定ガイド、5 種類のテンプレート、
マイク波形、通話時間の設定、スタッフ別の転送、店舗側での予約確定・変更・取消。
Google カレンダーと Twilio SMS は任意です。[設定手順](docs/PHONE_SETUP.md#staff-and-bookings)
をご覧ください。
開発版では「設定 > AI プロバイダー」で API キーとモデルを、「設定 > 電話接続」で
電話の設定を個別に保存します。通話時間の上限とアプリの更新は「一般」にあります。

開発版のダッシュボードは店舗の現地時間（未設定なら PC の時刻）で午前 0 時からの着信を集計します。
AI 応答率はアプリが記録した着信のうち AI セッションに接続した割合であり、通信事業者への全着信や問題解決率を示すものではありません。
予約確認待ちと折り返し待ちには前日以前の未対応分も含まれます。件数から受信箱の対象一覧へ、最近の依頼から詳細へ移動できます。

開発版の**カレンダー**では、Listency で確定した予約を日・週単位で表示できます。
空き時間を選んで予約を追加するか、**予約確認待ち**から電話での依頼を確定します。
ドラッグで日時や長さを調整し、確認してから保存します。予約を選択すると取り消しもできます。
Google カレンダーに接続すると、表示中の日・週は約 30 秒ごとに更新されます。
外部の予定は読み取り専用の「予定あり」として表示され、連携済み予約の日時変更や明示的な取消は
SMS を送信せずに反映されます。

開発版の**評価**画面では、全 10 項目または選択したシナリオを実行できます。
履歴からツール呼び出しや作成されたタスクを確認し、失敗した項目だけを再実行できます。
各チェックは独立したサンプルデータを使い、発信や AI サービスへの接続、実際の応答の採点は行いません。

開発版の**分析**では、直近 24 時間・7 日間・30 日間のデータを直前の同じ長さの期間と比較し、
店舗のタイムゾーンで着信数の推移とピーク時間帯を確認できます。予約確定率は、各期間に受け付けた
依頼のうち、現在も予約が確定している割合です。キャンセル分は依頼総数にのみ含め、テストと手動登録は除外します。

開発版の**設定 → 通知**では、新しい予約リクエスト、不在着信、スタッフの対応を個別に設定できます。
アプリ内通知から受信箱の該当項目を開けます。デスクトップ通知は任意で、お客様の情報は表示されません。
通知には Listency の起動が必要です。電話事業者から着信情報が届かなかった場合、不在着信は検出できません。

## クイックスタート

一般ユーザー:

1. [GitHub Releases](https://github.com/Talen-520/Listency/releases) から Listency の packaged build をダウンロードします。
2. デスクトップアプリを開きます。
3. Settings で OpenAI と/or Gemini API key を入力し、保存します。
4. provider、model、voice を選択します。
5. Business Info を入力し、Agent prompt を選択または編集します。複数の agent を保存して、通話フローごとに切り替えられます。
6. 右上の `Start` をクリックして Runtime を起動します。ボタンは `Stop` に切り替わります。
7. 実際の着信には phone provider の接続が必要です。最初の公開版では [Twilio](https://www.twilio.com) を推奨します。Settings に Twilio Account SID、Auth Token、電話番号を入力し、`Connect Phone` をクリックしてから、設定した番号へ電話してください。

Telnyx は現在 experimental であり、最初の公開版での production 利用は推奨していません。

### 未署名リリースの信頼プロンプト

現在の公開 build は意図的に unsigned です。以下のコマンドは、この repository からダウンロードした build にのみ使用してください。

macOS で `"Listency" is damaged and can't be opened` と表示される場合は、解凍またはインストール後に quarantine flag を削除します。

```bash
xattr -dr com.apple.quarantine /path/to/Listency.app
```

Windows がダウンロードした installer または portable app をブロックする場合は、展開した release フォルダで PowerShell を開き、Mark-of-the-Web flag を削除します。

```powershell
Unblock-File .\Listency_*_x64-setup.exe
Get-ChildItem .\portable -Recurse | Unblock-File
```

これらの警告は unsigned build では想定される動作です。

## 自動アップデート

`v0.5.0` 以降の packaged Listency app は、起動直後と app の実行中
12 時間ごとに、最新の公開済み GitHub Release を確認します。
`設定 -> アプリのアップデート` から手動確認することもできます。

- 「今すぐ更新」で download、検証、install、restart を実行します。
- 「後で」を選ぶと作業を続け、準備ができたときに Settings から更新できます。
- Test Call または顧客との通話中は install を禁止し、通話を中断しません。
- Local API key、business data、Agent、transcript、log は保持されます。

Updater package は暗号署名で検証されますが、macOS と Windows app
自体は OS レベルでは unsigned のままです。Draft と prerelease は
`latest` update channel には配信されません。`v0.4.x` 以前のユーザーは
一度だけ `v0.5.0` を手動 install する必要があり、その後は自動更新を
利用できます。

開発者:

```bash
corepack enable
pnpm run dev:web
```

初回実行時に backend virtual environment を作成し、Python と desktop dependencies をインストールしてから、FastAPI backend と Vite frontend を起動します。ローカル UI 開発では `http://127.0.0.1:5173/` を開いてください。

完全なローカル開発手順は [Development](docs/DEVELOPMENT.md) を参照してください。

## 現在の状態

Listency は最初の public unsigned release 段階です。推奨される電話接続は Twilio です。Telnyx は experimental のままで、今後の release で削除または再設計される可能性があります。

## 仕組み

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency アーキテクチャフロー図" width="100%" />
  </a>
</p>

backend は意図的に薄く保っています。session 管理、ローカル config の読み込み、tool callbacks、phone webhook 処理、log 永続化を担当します。provider API は、Test Call または実際の着信が AI session を開始したときだけ呼び出されます。

## ローカルデータとプライバシー

- API key と phone provider credentials はローカルの `.env` に保存されます。
- Sessions、transcripts、tool calls、phone records はローカル SQLite に保存されます。
- packaged build はローカルデータを OS の app data directory に保存します。
- Business profile text と prompts は、active session 中に選択した provider へ送信されるまではローカルに残ります。
- 開発版の公開トンネルは選択した電話サービスのコールバックとメディアストリームに限定し、Twilio の署名を検証します。
- Google カレンダーのサービスアカウント鍵はローカルの SQLite に平文で保存されます。データベースとバックアップを保護してください。スタッフ名や部署名は AI への指示に含まれる場合があります。

active session 中は、provider API が audio、text、prompts、tool results を受け取る可能性があります。実際の顧客データを使う前に、各 provider のデータポリシーを確認してください。

## ドキュメント

- [GitHub Releases](https://github.com/Talen-520/Listency/releases)
- [Unsigned Build Testing](docs/ALPHA_TESTING.md)
- [Phone Setup](docs/PHONE_SETUP.md)
- [Unsigned Release Workflow](docs/RELEASE.md)
- [Development](docs/DEVELOPMENT.md)

agent 向けの architecture、design、development notes は、git ignored のローカル `.agent/` ディレクトリに保存します。

## コントリビュート

この repository はまだ初期段階です。焦点の絞られた issue と小さな PR が最も review しやすいです。local-first の設計を保ち、secrets や顧客データを commit しないでください。挙動が変わる場合は `README.md` または `docs/` を更新してください。

## License

Apache License 2.0. See `LICENSE`.
