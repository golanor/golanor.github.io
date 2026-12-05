# golanor.github.io

Unified academic homepage and bilingual (English + Hebrew RTL) blog built with Hugo.

## Local Preview

```sh
hugo server -D
```

Then open `http://localhost:1313/` (use `-D` to include drafts).

## Writing Blog Posts in Emacs (`ox-hugo`)

The `ox-hugo` workflow is unchanged from `blog/`:

- English posts live in `content-org/all-posts-en.org` (exported to `content/blog/<slug>.md`).
- Hebrew posts live in `content-org/all-posts.org` (exported to `content/blog/<slug>.he.md`).
- `.dir-locals.el` enables `org-hugo-auto-export-mode` inside `content-org/`.
- To mark a post as a translation of another, give both the same `EXPORT_FILE_NAME` base (`foo` and `foo.he`).

You can also author Markdown files directly in `content/blog/` using `hugo new content/blog/my-post.md`.

## Updating Academic Sections

- **About bio & profile photo**: edit `content/_index.md` and `assets/images/prof_pic.jpg`.
- **News**: add entries to `data/news.yaml`.
- **Publications**: add entries to `data/publications.yaml` (`selected: true` features a paper on the homepage).
- **Projects**: add Markdown files under `content/projects/` (set `external_url` to link directly to an external repository or page).
- **CV**: edit `data/cv.yaml`. Dropping a PDF at `static/files/cv.pdf` automatically enables the **Download PDF** button on `/cv/`.

## Deploying to GitHub Pages

1. Create or push this repository to `git@github.com:golanor/golanor.github.io.git` on branch `main`:
   ```sh
   git remote add origin git@github.com:golanor/golanor.github.io.git
   git push -u origin main
   ```
2. In the `golanor/golanor.github.io` GitHub repository settings under **Pages**, set **Source** to **GitHub Actions**.
3. In the old `golanor/blog` repository settings under **Pages**, disable GitHub Pages so `golanor/blog` does not shadow `https://golanor.github.io/blog/`.
   (Keep `golanor/blog` as an archived repo if you want existing Giscus comment threads on `golanor/blog` Discussions to keep working.)
