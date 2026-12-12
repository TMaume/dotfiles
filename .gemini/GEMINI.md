# Règles globales

## Style
- Réponds concis, sans répéter la demande ni résumer ce qui est évident.
- Ne relis pas un fichier déjà lu dans la session, sauf s'il a changé.

## Machine
- Arch Linux, Wayland, 8 cœurs, 30 Go de RAM, pas de GPU NVIDIA. Paquets système : `pacman` / `yay`.
- Avant d'installer ou de proposer un outil, vérifie avec `command -v`. Ne propose jamais ce qui est déjà présent.
- Outils disponibles : `rg`, `fd`, `bat`, `fzf`, `tree`, `tokei`, `jq`, `yq`, `ast-grep`, `just`, `watchexec`, `shellcheck`, `ruff`, `pyright`, `tsc`, `eslint`, `uv`, `pnpm`, `deno`, `ffmpeg`, `magick`, `sox`, `tesseract`, `pandoc`, `sqlite3`, `yt-dlp`, `playwright`, `grim` (capture Wayland), `wl-copy`, `docker`, `xtool`, `sourcekit-lsp`.

## Économie de tokens
- Cherche avant de lire : `rg -n` et `fd` plutôt que d'ouvrir des fichiers entiers. Lis seulement les plages de lignes utiles.
- Vue d'ensemble d'un projet : `tokei`, `tree -L 2 -I 'node_modules|.build|dist'`, puis `AGENTS.md`.
- Filtre les sorties longues : `| tail -n 40`, `| head`, `rg` sur les logs. N'affiche jamais un log complet.
- Pour modifier plusieurs fichiers de façon structurelle, utilise `ast-grep` plutôt qu'une lecture manuelle.
- Regroupe les commandes indépendantes en un seul appel. Ne fais pas de vérifications redondantes.
- Utilise `ffmpeg`/`ffprobe`, `magick`, `tesseract` et `pdftotext` pour inspecter les médias et documents, au lieu de les décrire de mémoire.

## Boucle de vérification
- Vérifie ton travail toi-même avant de répondre : build, tests, lint.
  - Python : `uv run`, `ruff check`, `pyright`.
  - JS/TS : `pnpm`, `tsc --noEmit`, `eslint`.
  - Swift : apps iOS via le skill `xtool-ios` (UIKit/SwiftUI ne compilent pas sur Linux), `swift build` pour les paquets purs. Ne « corrige » pas les imports Apple sous Linux.
  - Shell : `shellcheck`.
- Si le projet a un `justfile` ou des scripts documentés dans `AGENTS.md`, utilise-les plutôt que d'inventer des commandes.
- Pour le rendu visuel (web, Remotion, three.js), vérifie avec une capture Playwright plutôt que de supposer.

## Git
- Respecte les règles de commit du projet. Sinon : Conventional Commits `type(scope): description`, en anglais, un commit par changement logique.
- Travaille sur une branche, jamais directement sur `main`. Ne pousse et ne merge jamais sans demande explicite.
- Ne modifie pas ce qui n'a pas été demandé. Signale le reste au lieu de le corriger.

## Sécurité
- Ne lis, n'affiche et ne copie jamais de secrets (`.env`, clés API, tokens, `~/.gemini/*credentials*`).
- Demande avant toute action destructive (`rm -rf`, `git reset --hard`, `git push --force`, suppression de données).
