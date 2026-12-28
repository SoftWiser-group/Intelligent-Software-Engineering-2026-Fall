## Product Requirement Document

We need a small utility library that helps our tooling work reliably with hosted code repositories and download links. The core problem is that the same repository can be referenced in multiple equivalent ways — some use a shorthand connection format while others use a standard web address format with optional embedded credentials — and we need a single consistent identifier regardless of which form was used. Additionally, download links often include volatile session tokens and analytics markers that change on every request, which makes it impossible to compare or cache links reliably; we need those stripped out while preserving any parameters that are genuinely part of the resource address. The library should expose two clean, focused functions: one that converts any recognized remote address format into a stable owner-slash-repository string, and one that returns a sanitized version of a URL with ephemeral tracking noise removed. Handle edge cases gracefully — follow the same error contract we use in the authentication module so callers get a meaningful exception rather than a silent failure. The output format for the identifier function should mirror how our existing pipeline identifies repository slugs. We also need a thin command-line adapter that accepts a JSON request on standard input and routes to the appropriate function, printing the result to standard output, so automated test harnesses can drive the library without importing Python code directly.

## Agent assumptions

{
  "questions": [
    {
      "question": "Does an HTTPS repository URL ending in .git lose that suffix?",
      "answer": "No. The HTTPS case description says to return the path after its leading slash; only the SSH cases specify removing .git.",
      "source": "agent_assumption"
    },
    {
      "question": "Which remote schemes and hosts are recognized?",
      "answer": "Recognize SSH-style user@host:owner/name and HTTPS URLs on any host. Other schemes have no demonstrated contract.",
      "source": "agent_assumption"
    },
    {
      "question": "How should an HTTPS path with extra segments or a trailing slash be handled?",
      "answer": "Return the entire path after its leading slash, including extra segments or a trailing slash, as the HTTPS case description states.",
      "source": "agent_assumption"
    },
    {
      "question": "What should happen when a remote URL cannot yield a repository identifier?",
      "answer": "Raise a meaningful exception, following the error behavior requested in start.md; do not return an empty identifier.",
      "source": "agent_assumption"
    },
    {
      "question": "What should the dispatcher do with an unknown action or a missing url?",
      "answer": "Treat the request as invalid, exit unsuccessfully, and avoid printing a success result to standard output.",
      "source": "agent_assumption"
    },
    {
      "question": "Does the dispatcher print JSON around a successful result?",
      "answer": "No. It reads one JSON request with action and url, then prints the resulting string followed by a newline, matching every public expected_output.",
      "source": "agent_assumption"
    },
    {
      "question": "How are duplicate, blank, and bare nontracking query parameters handled?",
      "answer": "Keep each nontracking parameter in its original order and spelling; remove only parameters whose name begins with an underscore.",
      "source": "agent_assumption"
    },
    {
      "question": "How should sanitization handle percent-encoded parameter names and URL fragments?",
      "answer": "Interpret a percent-encoded leading underscore as an underscore when deciding whether to remove a parameter, and preserve any fragment unchanged.",
      "source": "agent_assumption"
    }
  ]
}
