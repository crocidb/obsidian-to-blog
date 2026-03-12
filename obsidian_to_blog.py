#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""
obsidian-to-blog.py

This is a personal tool to copy an Obsidian draft to a Hugo blog post. This way I can keep writing and editing texts on my Obsidian vault and copy that straight into my website.

Usage:
    python3 obsidian-to-blog.py [draft-post.md] [hugo-content-folder]
"""

import argparse
import re
import shutil
import sys
from datetime import date
from pathlib import Path

def find_vault_root(note_path: Path) -> Path:
    """Walk up from the note's directory until a .obsidian folder is found."""
    current = note_path.parent.resolve()
    while True:
        if (current / ".obsidian").is_dir():
            return current
        parent = current.parent
        if parent == current:
            # Reached filesystem root without finding .obsidian
            print(
                f"Warning: could not locate .obsidian folder; "
                f"using note directory as vault root: {note_path.parent}",
                file=sys.stderr,
            )
            return note_path.parent.resolve()
        current = parent


def slugify(text: str) -> str:
    """Convert a title string into a URL-friendly slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-{2,}", "-", text)
    return text.strip("-")


def extract_title(body: str, fallback: str) -> str:
    """
    Extract the first H1 heading from the markdown body.
    Falls back to `fallback` (usually the filename stem) if none is found.
    """
    match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if match:
        return match.group(1).strip()
    return fallback


def strip_frontmatter(content: str) -> str:
    """Remove YAML frontmatter block (--- ... ---) from the top of the content."""
    if content.startswith("---"):
        end = content.find("\n---", 3)
        if end != -1:
            return content[end + 4:].lstrip("\n")
    return content


def find_media_references(body: str) -> list[tuple[str, str]]:
    """
    Return a list of (original_match, filename) tuples for all media embeds.

    Handles:
      - Obsidian wiki-links:        ![[image.png]]  or  ![[image.png|alt text]]
      - Standard markdown images:   ![alt](image.png)
    """
    results = []

    # Obsidian wiki-link embeds: ![[filename]] or ![[filename|alt]]
    for m in re.finditer(r"!\[\[([^\]|]+?)(?:\|[^\]]*)?\]\]", body):
        filename = m.group(1).strip()
        results.append((m.group(0), filename))

    # Standard markdown images: ![alt](path)  — skip http(s) URLs
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", body):
        path = m.group(2).strip()
        if not path.startswith("http://") and not path.startswith("https://"):
            filename = Path(path).name
            results.append((m.group(0), filename))

    return results


def rewrite_media(body: str, found_files: dict[str, str]) -> str:
    """
    Rewrite media references for files that were successfully located.

    found_files maps original filename → sanitized destination filename.

    Wiki-links   ![[image.png]]          → ![image.png](images/image.png)
    Markdown img ![alt](some/image.png)  → ![alt](images/image.png)
    """
    # Rewrite wiki-link embeds
    def replace_wikilink(m: re.Match) -> str:
        filename = m.group(1).strip()
        alt = m.group(2)
        if filename not in found_files:
            return m.group(0)  # leave unchanged
        clean_name = found_files[filename]
        # group(2) is "|alt text" — strip the leading pipe
        alt_text = alt.lstrip("|").strip() if alt else clean_name
        return f"![{alt_text}](images/{clean_name})"

    body = re.sub(
        r"!\[\[([^\]|]+?)(\|[^\]]*)?\]\]",
        replace_wikilink,
        body,
    )

    # Rewrite standard markdown images
    def replace_md_image(m: re.Match) -> str:
        alt = m.group(1)
        path = m.group(2).strip()
        if path.startswith("http://") or path.startswith("https://"):
            return m.group(0)
        filename = Path(path).name
        if filename not in found_files:
            return m.group(0)  # leave unchanged
        clean_name = found_files[filename]
        return f"![{alt}](images/{clean_name})"

    body = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace_md_image, body)

    return body


def sanitize_filename(filename: str) -> str:
    """Remove spaces from a filename, preserving the extension."""
    stem = Path(filename).stem.replace(" ", "")
    suffix = Path(filename).suffix
    return stem + suffix


def build_frontmatter(title: str) -> str:
    today = date.today().isoformat()
    return f"---\ntitle: \"{title}\"\ndate: {today}\n---\n"


# Main
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert an Obsidian note to a Hugo blog post."
    )
    parser.add_argument("note", help="Path to the Obsidian markdown file")
    parser.add_argument("content_dir", help="Path to the Hugo content directory")
    args = parser.parse_args()

    note_path = Path(args.note).resolve()
    content_dir = Path(args.content_dir).resolve()

    # validate inputs
    if not note_path.is_file():
        print(f"Error: note file not found: {note_path}", file=sys.stderr)
        sys.exit(1)
    if not content_dir.is_dir():
        print(f"Error: Hugo content directory not found: {content_dir}", file=sys.stderr)
        sys.exit(1)

    # get content
    raw_content = note_path.read_text(encoding="utf-8")
    body = strip_frontmatter(raw_content)

    # get title and slug
    title = extract_title(body, fallback=note_path.stem)
    slug = slugify(title)
    print(f"Title : {title}")
    print(f"Slug  : {slug}")

    # get the resources fold
    vault_root = find_vault_root(note_path)
    attachments_dir = vault_root / "Files"
    if not attachments_dir.is_dir():
        print(
            f"Warning: attachments folder not found at {attachments_dir}; "
            "media files will not be copied.",
            file=sys.stderr,
        )

    # scan medias
    references = find_media_references(body)
    print(f"Media : {len(references)} reference(s) found")

    # copy media files, with sanitized title (hugo doesn't like spaces in media files)
    found_files: dict[str, str] = {}
    post_dir = content_dir / slug
    images_dir = post_dir / "images"

    if references and attachments_dir.is_dir():
        images_dir.mkdir(parents=True, exist_ok=True)

    for _original, filename in references:
        src = attachments_dir / filename if attachments_dir.is_dir() else None
        if src and src.is_file():
            clean_name = sanitize_filename(filename)
            dest = images_dir / clean_name
            shutil.copy2(src, dest)
            found_files[filename] = clean_name
            label = f"{filename} → {clean_name}" if clean_name != filename else filename
            print(f"  Copied: {label}")
        else:
            print(f"  Warning: media file not found, skipping: {filename}", file=sys.stderr)

    # get the body output
    rewritten_body = rewrite_media(body, found_files)
    frontmatter = build_frontmatter(title)
    output_content = frontmatter + "\n" + rewritten_body.lstrip("\n")

    # write the post file
    post_dir.mkdir(parents=True, exist_ok=True)
    index_path = post_dir / "index.md"
    index_path.write_text(output_content, encoding="utf-8")
    print(f"Output: {index_path}")


if __name__ == "__main__":
    main()
