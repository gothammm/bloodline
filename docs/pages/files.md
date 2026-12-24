title: Static files
lead: Serve HTML, CSS and JavaScript with ETags, conditional requests and byte ranges.

```blood files
```

The first argument is the folder, relative to where the app runs. An empty path, or one that ends in `/`, serves the `index.html` there. The path is used as it was sent, without decoding, so a file with a space in its name is not found.

This site is served with `serve_file`.

## What you get

- a content type from the extension: `.html`, `.css`, `.js`, `.json`, `.svg` or `.txt`. Anything else is `application/octet-stream`
- an `ETag`, which is a hash of the content, and a **304** when `If-None-Match` has the same one
- byte ranges on `GET`: `bytes=0-99`, `bytes=100-` and `bytes=-100`, as a **206**
- the whole file instead of a range when `If-Range` is anything but the current `ETag`
- a **416** with the file's size when a range starts past the end

A range that makes no sense is ignored, and so is a list of several ranges. A range that would cut a character in half gets the whole file too. Each of these is a **200**.

## What is refused

These paths are a **404**:

- `..`, a leading slash or a backslash, which could leave the folder
- a file or folder whose name starts with a dot, so a stray `.env` stays private
- a name longer than the disk allows

> Symbolic links are followed, even to a place outside the folder. Only put a link in the folder if you mean to publish what it points to.

> Files must be UTF-8 text. An image or font is a **415**. Serve those from the proxy in front of your app.
