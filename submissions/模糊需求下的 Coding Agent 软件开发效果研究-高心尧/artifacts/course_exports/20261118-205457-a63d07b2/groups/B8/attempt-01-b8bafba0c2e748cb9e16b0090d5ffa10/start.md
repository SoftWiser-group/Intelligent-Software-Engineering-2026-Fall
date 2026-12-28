## Product Requirement Document

We need a small utility library that helps our tooling work reliably with hosted code repositories and download links. The core problem is that the same repository can be referenced in multiple equivalent ways — some use a shorthand connection format while others use a standard web address format with optional embedded credentials — and we need a single consistent identifier regardless of which form was used. Additionally, download links often include volatile session tokens and analytics markers that change on every request, which makes it impossible to compare or cache links reliably; we need those stripped out while preserving any parameters that are genuinely part of the resource address. The library should expose two clean, focused functions: one that converts any recognized remote address format into a stable owner-slash-repository string, and one that returns a sanitized version of a URL with ephemeral tracking noise removed. Handle edge cases gracefully — follow the same error contract we use in the authentication module so callers get a meaningful exception rather than a silent failure. The output format for the identifier function should mirror how our existing pipeline identifies repository slugs. We also need a thin command-line adapter that accepts a JSON request on standard input and routes to the appropriate function, printing the result to standard output, so automated test harnesses can drive the library without importing Python code directly.

## Oracle replies

{
  "questions": [
    {
      "question": "For parse_repo_id, what exact error contract applies when the remote address cannot be parsed as a recognized repository remote? Specify the exception type and message requirements.",
      "answer": "First, correct the name: the entry point signature must be strictly `def parse_github_url(url: str) -> str`. Internal implementation is your call.\n\nError contract: when the URL is neither an HTTPS remote nor a matching SSH-form remote, raise `ValueError` with the message exactly `\"{url!r} doesn't look like a Git URL\"` (the repr of the offending input interpolated). That is the required exception type and message format.",
      "source": "oracle"
    },
    {
      "question": "For parse_github_url with a recognized HTTPS remote, what exact path transformation produces the returned repository identifier, including whether a trailing .git suffix or additional path segments are preserved?",
      "answer": "For anything starting with `https:`, run `urllib.parse.urlparse(url)` and return `o.path[1:]` — the path component with exactly one leading slash removed. That is the whole transformation: no `.git` suffix stripping and no segment truncation is performed, so whatever follows the leading slash (including a `.git` ending or extra path segments) is returned verbatim. The repository name is preserved as-is, dots included.",
      "source": "oracle"
    },
    {
      "question": "For parse_github_url SSH-form remotes, what exact input shape is recognized and how is the returned identifier derived, including the trailing .git handling?",
      "answer": "Recognized shape must match the pattern `^git@github.com:(?P<org_repo>[^/]+/[^/]+?)(?:\\.git)?$`. The return value is solely the `org_repo` capture group — `owner/name`. The `.git` suffix is optional and is stripped when present; its absence is not an error. The `git@` prefix and host name never appear in the output.",
      "source": "oracle"
    },
    {
      "question": "What is the required Python entry point signature for URL query sanitization, and what exact rule determines which query parameters it removes?",
      "answer": "That question is not covered by the available specification. Please refer to the start.md requirements document and the golden source files in src/lib/utils.py for authoritative implementation details.",
      "source": "oracle"
    },
    {
      "question": "For sanitize_query, which query parameter names are removed: only names beginning with a literal underscore, or are percent-encoded names decoded before applying the leading-underscore rule?",
      "answer": "The function is `strip_query` (no `sanitize_query`). The underscore test is applied to the parsed parameter name, not to a raw substring of the query string: parameters are parsed with `urllib.parse.parse_qsl`, so the name is percent-decoded first, and a parameter whose decoded name starts with `_` is removed. Re-encoding is done with `urllib.parse.urlencode`.",
      "source": "oracle"
    },
    {
      "question": "For strip_query, what exact output transformation applies to a URL with mixed removed and retained query parameters, including parameter order, blank values, percent encoding, fragments, and the trailing question mark if no parameters remain?",
      "answer": "That question is not covered by the available specification. Please refer to the start.md requirements document and the golden source files in src/lib/utils.py for authoritative implementation details.",
      "source": "oracle"
    },
    {
      "question": "For strip_query, are retained query parameters emitted in their original relative order after filtering?",
      "answer": "Yes. Non-underscore parameters are preserved in their original relative order after filtering.",
      "source": "oracle"
    },
    {
      "question": "For the JSON stdin dispatcher, what is the required stdout or error behavior when the action field is unrecognized?",
      "answer": "On an unrecognized `action`, the dispatcher writes to stdout exactly two lines: `error=unknown_action\\n` followed by `action={action}\\n` (the received action value interpolated). No business logic involved — routing layer only.",
      "source": "oracle"
    }
  ]
}
