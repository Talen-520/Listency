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

Listency は、店舗の Mac や Windows PC で使える AI 電話アシスタントです。営業時間、サービス内容、予約ルールを登録すると、問い合わせへの回答、スタッフへの転送、受信箱への依頼の記録ができます。**予約リクエストは確定済みの予約ではありません。最終判断は店舗が行います。**

サーバーの運用は不要です。インターネット接続と OpenAI または Gemini の API キー、実際の着信には音声通話に対応した Twilio 番号が必要です。着信を受ける間は PC をスリープさせず、アプリ、ランタイム、電話接続を起動したままにしてください。番号を接続する前にマイクでテストできます。

## 主な機能

**公開版 [v0.5.1](https://github.com/Talen-520/Listency/releases/tag/v0.5.1)**

- 音声の選択と保存したエージェントの切り替え。会話できる言語はモデルによって異なります。
- 営業時間、休業日、時間外の対応を設定。予約候補を案内し、不足している情報を聞き取ります。
- 受信箱で折り返し、予約依頼、転送失敗を確認。ログには文字起こし、通話結果、ツールの実行履歴が残ります。
- ローカルでの集計、サンプルを使った動作確認、診断情報の出力。

**開発ブランチ `main` の追加機能（v0.5.1 には未収録）**

- 初回通話ガイド、5 種類のテンプレート、マイク波形、通話時間の上限設定（1～60 分、初期値は 5 分）。
- ダッシュボードに本日の着信、AI 応答率、前日以前を含む未対応の依頼を表示。応答率はアプリが記録した着信のうち AI セッションにつながった割合です。
- スタッフ名や部署による転送。カレンダーの日・週表示から予約を確定、変更、取消。[Google カレンダーと SMS](docs/PHONE_SETUP.md#staff-and-bookings) は任意です。
- 直近 24 時間・7 日間・30 日間と直前の同じ長さの期間を比較。予約確定率は、各期間の依頼のうち現在も確定している割合です。識別できるテストと手動登録は除外します。
- AI サービスに接続せずに[シナリオを選択・再実行](docs/DEVELOPMENT.md#local-evaluations)。新しい予約依頼、不在着信、スタッフの対応が必要な案件ごとに通知を設定できます。
- 開発版の電話接続は Twilio のみです。[自動復旧](docs/PHONE_SETUP.md#automatic-recovery)では、障害時にトンネルを再起動して Webhook を更新し、次の着信に備えます。

## クイックスタート

1. [GitHub Releases](https://github.com/Talen-520/Listency/releases/latest) から **macOS または Windows 用の ZIP** をダウンロードし、展開します。アプリは OS レベルでは未署名です。[インストールと検証手順](docs/ALPHA_TESTING.md)をご確認ください。
2. 「設定」で OpenAI または Gemini の API キーを保存し、プロバイダー、モデル、音声を選びます。
3. 「ビジネス情報」を入力し、エージェントと有効なツールを確認します。
4. 「開始」を押し、テスト通話でマイクと応答を確認します。着信を受ける前にテスト通話を終了してください。
5. 「設定 → 電話接続」で Twilio を選び、Account SID、Auth Token、電話番号を入力して「電話を接続」を押します。この操作で着信先が変わります。準備完了後にその番号へ電話し、ログを確認します。

開発版では「設定 → AI プロバイダー」と「設定 → 電話接続」で個別に保存します。[電話の設定手順](docs/PHONE_SETUP.md)もご覧ください。

## 自動アップデート

v0.5.0 以降のアプリは起動後と稼働中の 12 時間ごとに更新を確認します。「設定 → アプリのアップデート」（開発版では「一般」内）でも確認できます。「今すぐ更新」または「後で」を選択してください。テスト通話中や接客中はインストールできません。v0.4.x 以前では一度だけ現行の正式版を手動でインストールしてください。

更新機能は最新の正式版パッケージの署名を検証します。下書きやプレリリースは対象外です。更新用の署名と OS の署名は別です。データはアプリの外に保存されますが、更新前に[バックアップ](docs/DEVELOPMENT.md#upgrade-from-v051)を取ってください。

## 仕組み

<p align="center">
  <a href="assets/how-it-works.svg">
    <img src="assets/how-it-works.svg" alt="Listency アーキテクチャフロー図" width="100%" />
  </a>
</p>

## ローカルデータとプライバシー

- 認証情報はローカルの `.env` に、店舗情報、文字起こし、タスク、ログは SQLite に保存します。ファイルとバックアップを適切に管理してください。
- ローカル優先でも通信は必要です。選択した AI サービスに音声、指示、関連するツールの結果が送られます。未保存の音声サンプルを生成するときも通信します。
- 自動接続では cloudflared を通じて Twilio のコールバックと通話音声をローカルに届けます。アプリに届かなかった着信は通知できません。
- 開発版ではスタッフ名や部署名が AI に送られる場合があります。Google カレンダーのサービスアカウント鍵は SQLite に平文で保存されます。[カレンダーと SMS の説明](docs/PHONE_SETUP.md#owner-approved-bookings)をご確認ください。

## 開発

Python 3.11 以上、Node.js、pnpm を用意し、リポジトリのルートで実行します。

```bash
pnpm run dev:web
```

Vite が表示する URL（通常は `http://127.0.0.1:5173/`）を開きます。Rust をコンパイルせずに Python バックエンドとブラウザー版 UI を起動できます。Tauri 版の確認には `pnpm dev` を使います。

- [開発とテスト](docs/DEVELOPMENT.md)
- [構成とデータの流れ](docs/DEVELOPMENT.md#architecture)
- [リリース手順](docs/RELEASE.md)

変更範囲を絞り、関連するドキュメントを更新してください。秘密鍵や顧客データはコミットしないでください。

## ライセンス

[Apache License 2.0](LICENSE)。
