# Obsidian draft to Hugo blog post

This is a personal tool to copy an Obsidian draft to a Hugo blog post. This way I can keep writing and editing texts on my Obsidian vault and copy that straight into my website.

This was mostly _vibe-coded_.

## Install

Install directly from GitHub using `pipx` or `uv`:

```shell
pipx install git+https://github.com/crocidb/obsidian-to-blog.git
# or
uv tool install git+https://github.com/crocidb/obsidian-to-blog.git
```

## How to use

After installing, run the command from anywhere:

```shell
obsidian-to-blog [draft-post.md] [hugo-content-folder]
```

Alternatively, run it directly without installing using `uv`:

```shell
uv run https://raw.githubusercontent.com/crocidb/obsidian-to-blog/main/obsidian_to_blog.py [draft-post.md] [hugo-content-folder]
```

Or run it manually with Python:

```shell
python3 obsidian_to_blog.py [draft-post.md] [hugo-content-folder]
```

## Details

It will copy the `draft-post.md` into `hugo-content-folder/draft-post/index.md`, then copy all images referenced in that post to `hugo-content-folder/draft-post/images/`. Obsidian references the image files by their name, but uses the _default resource path_ to find it. For now, this script is assuming that default path is `vault-root/Files`.

## License

This is MIT-licensed.
