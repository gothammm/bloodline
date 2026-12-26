title: Static files
lead: Serve a directory with content types, ETags, conditional requests and byte ranges.

`bl.serve_file` serves a file from a directory. It sets the content type and an `ETag`, and supports conditional and range requests.

```blood files
```

The first argument is the directory, relative to the working directory. For an empty path or a path that ends in `/`, the function serves `index.html` from that directory. This documentation is served with it.

> The path is not percent-decoded, so files with spaces or other escaped characters in their name are not found.

## Content Types

The content type is derived from the file extension, for common types of pages, scripts, images and fonts. All other files are sent as `application/octet-stream`.

## Caching

Every response has an `ETag`, which is a hash of the content. If the request contains the same value in `If-None-Match`, the response is a `304` without a body.

## Range Requests

`GET` requests can ask for a part of the file with `bytes=0-99`, `bytes=100-` or `bytes=-100`, and receive a `206`:

- If `If-Range` does not match the current `ETag`, the response contains the whole file.
- A range that starts past the end of the file returns a `416`.
- Malformed ranges and requests for multiple ranges are ignored, and the response is a `200` with the whole file.

## Security

Paths that could expose files outside the directory, or hidden files in it, return a `404`:

- Paths that contain `..` or a backslash, or start with a slash
- Files and directories whose name starts with a dot, such as `.env`

> Symbolic links are followed, including links to files outside the directory.
