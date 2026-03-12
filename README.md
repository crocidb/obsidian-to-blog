# Obsidian draft to Hugo blog post

This is a personal tool to copy an Obsidian draft to a Hugo blog post. This way I can keep writing and editing texts on my Obsidian vault and copy that straight into my website.

This was mostly _vibe-coded_.

## How to use

```shell
python3 obsidian-to-blog.py [draft-post.md] [hugo-content-folder]
```

## Details

It will copy the `draft-post.md` into `hugo-content-folder/draft-post/index.md`, then copy all images referenced in that post to `hugo-content-folder/draft-post/images/`. Obsidian references the image files by their name, but uses the _default resource path_ to find it. For now, this script is assuming that default path is `vault-root/Files`.

## License

This is MIT-licensed.
