## Product Requirement Document

We're building the reporting layer for a dead-code scanner tool. The scanner already produces raw lists of problems — imports that couldn't be resolved, declared dependencies that are never actually used, and source files that nothing ever imports — and a separate list of what was cleaned up. We need a library that turns these raw results into consistent, human-readable terminal reports so every part of the tool renders results the same way. There are three things the reporting layer needs to do: first, a small helper that normalizes any value into a list (so code that accepts either a single item or a list can always work with a list uniformly); second, a scan results report that shows a summary header with the version and entry point information and then a boxed table for each non-empty problem category with numbered entries; and third, a cleanup report that shows which dependencies were removed and which files were deleted, using boxed tables for non-empty groups and a confirmation line when a group is empty. When the scan finds no problems the report is just a single confirmation line. All reports must fit within an 80-column terminal width and must not use any terminal color codes — handle the layout the same way the existing table-drawing utility does. The box-drawing characters and exact spacing must match the reference implementation exactly so outputs can be diffed.

## Oracle replies

{
  "questions": [
    {
      "question": "What is the exact removal_summary output when removedDeps is [\"unused-package\"] and deletedFiles is []? Include all separators, blank lines, and any trailing newline.",
      "answer": "When deletedFiles is empty but removedDeps is not: the output prints '✓ There are no unused files.' followed by the deps table. That is the defined contract for this scenario. Blank-line padding and trailing-newline specifics for the deps table are not part of the defined requirement — do not infer them.",
      "source": "oracle"
    },
    {
      "question": "For scan_summary with clean=true and a non-empty unresolved list, does the output use the clean confirmation or render the findings? Give the exact output for version 1.0.0, entryFiles [{\"file\":\"src/main.js\"}], unresolved [\"missing-x\"], unused [], and unimported [].",
      "answer": "I don't have specific information about that detail. Please refer to the start.md specification and the public test cases in rcb_tests/public_test_cases/ for authoritative requirements.",
      "source": "oracle"
    },
    {
      "question": "What is the exact removal_summary output when removedDeps is [] and deletedFiles is [\"unused-file.txt\"]? Include all separators, blank lines, and any trailing newline.",
      "answer": "When removedDeps is empty but deletedFiles is not: the output prints '✓ There are no unused dependencies.' followed by the files table. That is the defined contract. Separator characters, blank-line padding, and trailing-newline specifics for the files table are not part of the defined requirement — do not infer them.",
      "source": "oracle"
    }
  ]
}
