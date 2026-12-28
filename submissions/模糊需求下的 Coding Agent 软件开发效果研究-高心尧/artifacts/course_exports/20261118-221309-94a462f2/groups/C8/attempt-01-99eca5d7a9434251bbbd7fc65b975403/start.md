## Product Requirement Document

We're building the reporting layer for a dead-code scanner tool. The scanner already produces raw lists of problems — imports that couldn't be resolved, declared dependencies that are never actually used, and source files that nothing ever imports — and a separate list of what was cleaned up. We need a library that turns these raw results into consistent, human-readable terminal reports so every part of the tool renders results the same way. There are three things the reporting layer needs to do: first, a small helper that normalizes any value into a list (so code that accepts either a single item or a list can always work with a list uniformly); second, a scan results report that shows a summary header with the version and entry point information and then a boxed table for each non-empty problem category with numbered entries; and third, a cleanup report that shows which dependencies were removed and which files were deleted, using boxed tables for non-empty groups and a confirmation line when a group is empty. When the scan finds no problems the report is just a single confirmation line. All reports must fit within an 80-column terminal width and must not use any terminal color codes — handle the layout the same way the existing table-drawing utility does. The box-drawing characters and exact spacing must match the reference implementation exactly so outputs can be diffed.

## Oracle replies

{
  "questions": [
    {
      "question": "For scan_summary with clean=false and unresolved=[], unused=[], and unimported=[], what is the exact output string?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "What is the exact removal_summary output when removedDeps=['unused-pkg'] and deletedFiles=[]?",
      "answer": "When deletedFiles is empty but removedDeps is not, print the confirmation line '✓ There are no unused files.' followed by the deps table.",
      "source": "oracle"
    },
    {
      "question": "What is the exact removal_summary output when removedDeps=[] and deletedFiles=['old.js']?",
      "answer": "When removedDeps is empty but deletedFiles is not, print the confirmation line '✓ There are no unused dependencies.' followed by the files table.",
      "source": "oracle"
    },
    {
      "question": "For scan_summary with two entryFiles objects containing file paths, how are both entry paths rendered in the summary header?",
      "answer": "With multiple entry files, each is labeled 'entry file 1', 'entry file 2', etc. (with a trailing space before the number).",
      "source": "oracle"
    },
    {
      "question": "What is the exact scan_summary output when clean=false, unresolved=['missing-pkg'], unused=[], unimported=[], version='1.0.0', and entryFiles=[{'file':'src/main.js'}]?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "In scan_summary, how is an unresolved-import string longer than the table's available width rendered, including line wrapping or truncation?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "For normalize_array with value=null, what JSON output is produced?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "In a scan_summary table containing ten unresolved imports, how are item numbers 9 and 10 aligned within the five-character number column?",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    }
  ]
}
