# manpages-darwin-zh

Simplified Chinese translations of the man pages in Apple's open source
releases. README.md covers installation and the translation conventions.

## Commands

```sh
uv run tools/manzh.py fetch [page...]      # download originals into en/
uv run tools/manzh.py translate [page...]  # translate, default: missing pages
uv run tools/manzh.py check [page...]      # verify translations
uv run tools/manzh.py link [page...]       # create alias symlinks
uv run tools/manzh.py half [page...]       # generate the half-width edition
uvx ruff format tools && uvx ruff check tools
```

## Rules

- Run `check` after editing any page. It must report `ok` for all of them.
- Never edit `en/`. It mirrors the tags pinned in pages.txt.
- Write full-width Chinese punctuation in `man*/`. Never edit `half/`: it is
  generated and ignored by git.
- Keep license headers and the change notice before `.Dd`.
- Translate one page at a time, to keep the load on the model service low.
- When a page shows a new kind of mistake, add a rule to `tools/manzh.py`
  as well as fixing the page.
