# AME-Design-Skills

![AME-Design-Skills Header](asset/header.svg)

Claude Code 用の Skill 集です。TypeScript + Tailwind CSS を用いるプロダクト全般に適用可能な汎用 UI/UX デザイン規約を定義しています。
AI Agent（Claude Code）が実行時に参照・適用できる Skill として提供します。特定プロジェクト専用ではなく、同スタックを使う任意のリポジトリに導入できます。

本 README は **AI Agent がこのリポジトリを取得してインストール作業を代行する**ことを想定して書かれています。人間が読む場合も、同じ手順でセットアップできます。

## 収録スキル一覧

| Skill 名            | ディレクトリ                        | 概要                                                                                                                                        |
| ------------------- | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `ame-ui-philosophy` | `.claude/skills/ame-ui-philosophy/` | UI/UX の核心哲学・原則・配色・スペーシング・アニメーション・アクセシビリティ・多言語対応・アイコン/図表・実装ワークフローを規定する Skill。 |
| `ame-ui-typography` | `.claude/skills/ame-ui-typography/` | タイポグラフィ基準（言語別フォント定義・多言語フォント切替・見出し階層・読みやすさ）を規定する Skill。`ame-ui-philosophy` と併用する。      |

いずれも `SKILL.md` 1 ファイル構成（`name` / `description` の YAML frontmatter + 本文）です。

## デモページ & ヘッダー画像

本リポジトリのヘッダー画像（`asset/header.svg`）は、デザイン規約（`src/utils/generateHeaderSvg.ts`）から自動生成されます。
`npm run build` または `npm run generate:header` で最新化されます。

SVG 内の CSS は `ame-hdr-` 名前空間でスコープ化され、安全なインライン描画に対応しています。
単一情報源との同期や入力サニタイズは `npm test` で検証できます。

GitHub 上では環境に応じてシステムフォントへフォールバック表示されます。
Google Fonts による完全なタイポグラフィと動的カスタマイズ（言語・フォント・カラー切替）は、デモページで確認できます。

## インストール方法

Claude Code はユーザーレベルの Skill を `~/.claude/skills/<skill-name>/SKILL.md` から読み込みます。
本リポジトリの `.claude/skills/` 配下にある各 Skill フォルダを、そのままそのパスへ配置してください。

### 前提: リポジトリの取得

```bash
git clone git@github.com:tarminjapan/AME-Design-Skills.git
cd AME-Design-Skills
```

### macOS

```bash
mkdir -p ~/.claude/skills
cp -R .claude/skills/. ~/.claude/skills/
```

更新を追従させたい場合はコピーの代わりにシンボリックリンクを使用してください（`git pull` だけで Skill が最新化されます）。

```bash
mkdir -p ~/.claude/skills
for d in .claude/skills/*/; do
  name="$(basename "$d")"
  ln -sfn "$(pwd)/.claude/skills/$name" ~/.claude/skills/"$name"
done
```

### Linux

macOS と同一の手順です。

```bash
mkdir -p ~/.claude/skills
cp -R .claude/skills/. ~/.claude/skills/
```

シンボリックリンク版（更新追従）:

```bash
mkdir -p ~/.claude/skills
for d in .claude/skills/*/; do
  name="$(basename "$d")"
  ln -sfn "$(pwd)/.claude/skills/$name" ~/.claude/skills/"$name"
done
```

### Windows (PowerShell)

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force ".claude\skills\*" "$HOME\.claude\skills\"
```

シンボリックリンク版（更新追従。管理者権限または開発者モードが必要）:

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.claude\skills" | Out-Null
Get-ChildItem ".claude\skills" -Directory | ForEach-Object {
    $target = Join-Path "$HOME\.claude\skills" $_.Name
    if (Test-Path $target) { Remove-Item $target -Recurse -Force }
    New-Item -ItemType SymbolicLink -Path $target -Target $_.FullName | Out-Null
}
```

### インストール確認

配置後、以下のパスに `SKILL.md` が存在すれば成功です。

```text
~/.claude/skills/ame-ui-philosophy/SKILL.md
~/.claude/skills/ame-ui-typography/SKILL.md
```

Claude Code はこれらの `description` を基に、TypeScript + Tailwind CSS のコンポーネント生成・リファクタリング時に自動で Skill を適用します。

## 更新方法

コピーでインストールした場合は、`git pull` 後に該当 OS のコピー手順を再実行してください。
シンボリックリンクでインストールした場合は `git pull` のみで反映されます。

```bash
git pull
```

## アンインストール

```bash
rm -rf ~/.claude/skills/ame-ui-philosophy ~/.claude/skills/ame-ui-typography
```

```powershell
Remove-Item -Recurse -Force "$HOME\.claude\skills\ame-ui-philosophy"
Remove-Item -Recurse -Force "$HOME\.claude\skills\ame-ui-typography"
```

## 開発者向け: 静的解析（pre-commit / PR CI）

本リポジトリは、ローカルの pre-commit と PR 時の GitHub Actions で同一の厳格な静的解析を実行します。
設定の単一情報源は `.pre-commit-config.yaml` で、PR CI（`.github/workflows/static-analysis.yml`）は `pre-commit run --all-files` をそのまま実行します。

### 前提ツール

- Python 3.12 以上
- uv 0.12 以上
- Node.js 22 以上
- Go（gitleaks フックのビルドに使用）

### セットアップ

```bash
uv sync --locked --group dev
npm ci
pre-commit install --install-hooks
```

### 実行

```bash
pre-commit run --all-files
```

### 検証内容

- 拡張子カバレッジ: `.static-analysis.json` がリポジトリの全拡張子とフックの対応を定義します。
  未対応の拡張子が追加されると `scripts/check_static_analysis_coverage.py` が失敗します。
- フォーマッター: Prettier、ruff format、taplo fmt、shfmt。
- Linter: ESLint（typescript-eslint の strictTypeChecked と stylisticTypeChecked、`--max-warnings=0`）、tsc（strict 系フラグ最大）、stylelint。
  Python は ruff（ALL + preview）、mypy（strict）、pyright（strict）、bandit、semgrep を使用します。
  YAML・Markdown・スペルは yamllint、markdownlint-cli2（`noInlineConfig`）、textlint、codespell、gitleaks を使用します。
- 依存関係とパッケージ: `uv lock --check`、`pip-audit`、`npm ls --all`、`npm audit --audit-level=low`、`scripts/check_package.py`。
- 資産: `scripts/check_assets.py` が PNG の構造（シグネチャ・IHDR・チャンク CRC・IEND）と SVG の XML 妥当性・スクリプト禁止を検証します。
- エラー抑制コメントは禁止です。`scripts/check_suppression_comments.py` が検出した時点で失敗します。
  根本原因を修正するか、設定ファイル側で理由を付けて調整してください。

### 主要ファイル

- `.pre-commit-config.yaml` … 全フックの定義
- `.static-analysis.json` … 全拡張子のフック対応表
- `eslint.config.js` / `tsconfig*.json` … TypeScript と ESLint の厳格設定
- `pyproject.toml` / `uv.lock` … Python ツールチェーン（開発専用）
- `package.json` / `package-lock.json` … Node.js ツールチェーン
- `scripts/` … 依存フリーのリポジトリ検査スクリプト
