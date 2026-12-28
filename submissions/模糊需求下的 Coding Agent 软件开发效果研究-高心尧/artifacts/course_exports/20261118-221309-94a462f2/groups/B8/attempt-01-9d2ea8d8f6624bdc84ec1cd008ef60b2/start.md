## Product Requirement Document

We're building the reporting layer for a dead-code scanner tool. The scanner already produces raw lists of problems — imports that couldn't be resolved, declared dependencies that are never actually used, and source files that nothing ever imports — and a separate list of what was cleaned up. We need a library that turns these raw results into consistent, human-readable terminal reports so every part of the tool renders results the same way. There are three things the reporting layer needs to do: first, a small helper that normalizes any value into a list (so code that accepts either a single item or a list can always work with a list uniformly); second, a scan results report that shows a summary header with the version and entry point information and then a boxed table for each non-empty problem category with numbered entries; and third, a cleanup report that shows which dependencies were removed and which files were deleted, using boxed tables for non-empty groups and a confirmation line when a group is empty. When the scan finds no problems the report is just a single confirmation line. All reports must fit within an 80-column terminal width and must not use any terminal color codes — handle the layout the same way the existing table-drawing utility does. The box-drawing characters and exact spacing must match the reference implementation exactly so outputs can be diffed.

## Oracle replies

{
  "questions": [
    {
      "question": "For scan_summary when clean is false, how is the entry file line rendered when entryFiles has multiple entries? Specify the exact joining, order, and formatting of the file values in that line.",
      "answer": "With multiple entry files, each entry file occupies its own row in the summary and is labeled 'entry file 1', 'entry file 2', etc. — numbered sequentially in the order they appear in the entryFiles array, with a trailing space before the number. Each row's value is the file path; if that entry file carries an optional label, it is appended as ' — <label>' after the file path.",
      "source": "oracle"
    },
    {
      "question": "In scan_summary non-empty category tables, what input shapes are supported for unresolved, unused, and unimported entries, and how is each entry rendered in its numbered row?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For scan_summary, what determines whether the single clean confirmation line is emitted: the clean input flag, the emptiness of the three result arrays, or both?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For removal_summary when removedDeps is empty and deletedFiles has one value, what is the exact output string, including confirmation text, table order, separators, and trailing newline?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For a scan_summary table row whose entry text exceeds the 80-column terminal width, what exact wrapping or truncation rule does the table-drawing layout use?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For normalize_array when value is null, what exact JSON output is returned?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For an entryFiles object in scan_summary, what property supplies the optional label appended after the file path, and what exact punctuation surrounds that label?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "In scan_summary with two entryFiles values {\"file\":\"a.js\"} and {\"file\":\"b.js\"}, what are the exact two summary rows for those entry files, including spaces around labels and colon?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    }
  ]
}
