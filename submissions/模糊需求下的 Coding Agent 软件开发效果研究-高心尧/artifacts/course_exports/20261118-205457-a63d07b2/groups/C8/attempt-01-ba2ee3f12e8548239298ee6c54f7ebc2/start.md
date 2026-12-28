## Product Requirement Document

We need a small utility library that helps our tooling work reliably with hosted code repositories and download links. The core problem is that the same repository can be referenced in multiple equivalent ways — some use a shorthand connection format while others use a standard web address format with optional embedded credentials — and we need a single consistent identifier regardless of which form was used. Additionally, download links often include volatile session tokens and analytics markers that change on every request, which makes it impossible to compare or cache links reliably; we need those stripped out while preserving any parameters that are genuinely part of the resource address. The library should expose two clean, focused functions: one that converts any recognized remote address format into a stable owner-slash-repository string, and one that returns a sanitized version of a URL with ephemeral tracking noise removed. Handle edge cases gracefully — follow the same error contract we use in the authentication module so callers get a meaningful exception rather than a silent failure. The output format for the identifier function should mirror how our existing pipeline identifies repository slugs. We also need a thin command-line adapter that accepts a JSON request on standard input and routes to the appropriate function, printing the result to standard output, so automated test harnesses can drive the library without importing Python code directly.

## Oracle replies

{
  "questions": [
    {
      "question": "For parse_repo_id, what exact stdout is produced for input {\"action\":\"parse_repo_id\",\"url\":\"https://github.com/acme/widget.git\"}?",
      "answer": "For an `https:` URL, `parse_github_url` returns the path component with the leading slash stripped — no other transformation. For `https://github.com/acme/widget.git` that is `acme/widget.git` (the `.git` is preserved on the HTTPS path). The dispatcher writes that result followed by exactly one trailing newline. So the exact stdout is:\n\nacme/widget.git\\n",
      "source": "oracle"
    },
    {
      "question": "For parse_repo_id, what exception type and message result when the url is not-a-remote?",
      "answer": "`parse_github_url` raises `ValueError`. The message is built as `\"{url!r} doesn't look like a Git URL\"`, so for `not-a-remote` the message is: `'not-a-remote' doesn't look like a Git URL`.",
      "source": "oracle"
    },
    {
      "question": "For parse_repo_id, what exact stdout or exception results from url git@gitlab.com:acme/widget.git?",
      "answer": "That URL is not `https:` and does not match the SSH pattern (the pattern is host-specific to `github.com`), so `parse_github_url` raises `ValueError`. At the `parse_repo_id` action level the dispatcher catches it and emits stdout only — no exception escapes. Exact stdout:\n\nerror=invalid_git_url\\nurl=git@gitlab.com:acme/widget.git\\n",
      "source": "oracle"
    },
    {
      "question": "For sanitize_query, what exact stdout is produced for input {\"action\":\"sanitize_query\",\"url\":\"https://example.com/file?a=&_t=1&a=2&flag\"}?",
      "answer": "`strip_query` drops every parameter whose name starts with `_` (`_t` here) and re-encodes the rest via `parse_qsl`/`urlencode`. The remaining pairs are `a=` , `a=2` , and `flag` (the bare flag parses to an empty value, so it re-encodes as `flag=`). The dispatcher appends exactly one trailing newline. Exact stdout:\n\nhttps://example.com/file?a=&a=2&flag=\\n",
      "source": "oracle"
    },
    {
      "question": "What exact dispatcher stdout, stderr, and exit status result from input {\"action\":\"unknown\",\"url\":\"https://example.com/x\"}?",
      "answer": "That question is not covered by the available specification. Please refer to the start.md requirements document and the golden source files in src/lib/utils.py for authoritative implementation details.",
      "source": "oracle"
    },
    {
      "question": "For parse_repo_id, what exact stdout is produced for input {\"action\":\"parse_repo_id\",\"url\":\"git@github.com:team/subteam/widget.git\"}?",
      "answer": "The SSH pattern captures exactly one `org_repo` pair (`[^/]+/[^/]+?`). This input has three path segments (`team/subteam/widget`), so it does not match the pattern. The function raises `ValueError`, which the dispatcher catches and turns into stdout only — no exception escapes. Exact stdout:\n\nerror=invalid_git_url\\nurl=git@github.com:team/subteam/widget.git\\n",
      "source": "oracle"
    },
    {
      "question": "For parse_repo_id, what exact stdout or exception results from url alice@github.com:acme/widget.git?",
      "answer": "The SSH pattern is anchored to the literal `git@github.com:` prefix. `alice@github.com:...` does not start with `https:` and does not match that pattern, so `parse_github_url` raises `ValueError`. The dispatcher catches it, so nothing escapes — stdout only. Exact stdout:\n\nerror=invalid_git_url\\nurl=alice@github.com:acme/widget.git\\n",
      "source": "oracle"
    },
    {
      "question": "For sanitize_query, what result does the url value not a URL produce: a returned string or an exception, and what is its exact value or type and message?",
      "answer": "That question is not covered by the available specification. Please refer to the start.md requirements document and the golden source files in src/lib/utils.py for authoritative implementation details.",
      "source": "oracle"
    }
  ]
}
