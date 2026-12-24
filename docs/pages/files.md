title: Static files
lead: Serve HTML, CSS and JavaScript with ETags, conditional requests and byte ranges.

```blood files
```

A path that ends in `/` serves the `index.html` inside it. This site is served this way.

## What you get

- a content type from the file name
- an `ETag`, and a **304** when the browser already has the file
- `Range` requests: `bytes=0-99`, `bytes=100-` and `bytes=-100`, as a **206**
- a **416** with the file's size when a range starts past the end

## What is refused

Anything that could leave the folder is a **404**: `..`, a leading slash, a backslash. So are hidden files, so a stray `.env` stays private.

> Files must be UTF-8 text. An image or font is a 415; serve those from the proxy in front of your app.
