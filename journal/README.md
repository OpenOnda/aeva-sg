# How to publish an article

1. Copy `_example.md`, give it a short name in lowercase with dashes, for example `bto-renovation-timeline.md`. The name becomes the web address: aeva.sg/journal-bto-renovation-timeline.html
2. Fill in the details between the two `---` lines, then write the article below them.
3. Upload the cover photo into the `images/journal/` folder, and put its path on the `cover:` line.
4. Upload the .md file into this `journal/` folder on GitHub and commit. Netlify builds the page, adds it to the Articles page and the sitemap, usually within a minute.

## The details at the top

    ---
    title: How long does an HDB BTO renovation take?
    date: 2026-12-05
    category: Guides
    summary: One or two sentences. Shown on the Articles page and in Google results.
    cover: images/journal/bto-timeline.jpg
    author: Alan Tan
    ---

- `date` is year-month-day. Newest articles show first.
- `author` is optional. Leave it out and it shows "AEVA".
- Add `draft: yes` to upload an article without publishing it yet.

## Writing the article

    ## A section heading
    ### A smaller heading

    A normal paragraph. Use **bold** and *italic*.
    Link like this: [book a free consultation](contact.html)

    - A bullet point
    - Another one

    1. A numbered step
    2. The next step

    > A quote, for example from a client.

    ![What the photo shows](images/journal/photo.jpg "Optional caption under the photo")

Leave an empty line between paragraphs.

## Chinese version (optional)

Give it the same name ending in `.zh.md`, for example `bto-renovation-timeline.zh.md`. It goes on the Chinese Articles page, and the 中文 / EN switch links the two versions.

Files that start with `_` are ignored, so `_example.md` never goes live.
