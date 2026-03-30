# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

番茄小说 (Fanqie Novel) downloader system — a collection of Python scripts for downloading novels from fanqienovel.com and serving them to mobile reading apps. All UI and documentation is in Chinese.

## Components

Three independent tools, plus a bundled third-party project:

1. **`book_source_server.py`** — Local HTTP server (port 8080) that acts as a book source for the Legado (阅读) mobile reading app. Endpoints: `/book?id=`, `/chapter?id=`, `/search?q=`. Uses full browser cookie for auth.

2. **`download_novel.py`** — Interactive CLI downloader with resume support. Takes `novel_web_id` cookie and novel URL/ID as input. Only downloads free chapters (`needPay == 0`). Saves progress every 10 chapters to `*_progress.json`.

3. **`download_all_chapters.py`** — Simplified batch downloader with hardcoded book ID and full cookie. Downloads all chapters regardless of pay status.

4. **`xing-yv-downloader/`** — Bundled third-party project (星隅, GPLv3). Full-featured downloader with multiple modes (normal, debug, batch, chapter-by-chapter, EPUB, update). Has its own `requirements.txt` and build system. **Upstream project is archived/suspended.**

## Key Technical Concept: Text Decoding

The site uses character obfuscation — content characters are mapped to Unicode Private Use Area (U+E000–U+F8FF). Decoding requires:
- **`charset.json`** — mapping table (two modes: ranges `[58344,58715]` and `[58345,58716]`)
- The `decode_content()` function tries mode 0 first; if Private Use Area characters remain, falls back to mode 1
- This decoding logic is duplicated across all three scripts

## Running

```bash
# Install dependencies (root scripts)
pip install requests lxml tqdm

# Install dependencies (xing-yv-downloader)
pip install -r xing-yv-downloader/requirements.txt

# Start local book source server (requires cookie configured in file)
python book_source_server.py

# Interactive novel downloader
python download_novel.py

# Batch downloader (hardcoded book ID)
python download_all_chapters.py
```

## Configuration

- **Cookie**: Scripts require a valid fanqienovel.com cookie. `book_source_server.py` and `download_all_chapters.py` have it hardcoded at the top of the file. `download_novel.py` prompts for `novel_web_id` at runtime.
- **`legado_book_source.json`**: Book source config for Legado app. Must replace `localhost` with actual LAN IP before use.
- **`generate_qr.py`**: Generates QR code from `legado_book_source.json` for easy mobile import.

## Data Flow

```
Novel page URL → Parse window.__INITIAL_STATE__ JSON → Extract chapter list
→ Fetch each /reader/{chapter_id} → XPath extract p tags from muye-reader-content
→ Decode obfuscated characters via charset.json → Save to .txt
```

## Notes

- Rate limiting: all downloaders use `random.uniform(0.3, 0.8)` second delays between requests
- No test suite exists
- Not a git repository
- The `xing-yv-downloader/` subdirectory is a standalone project with its own structure — treat it as a dependency, not part of the main codebase
