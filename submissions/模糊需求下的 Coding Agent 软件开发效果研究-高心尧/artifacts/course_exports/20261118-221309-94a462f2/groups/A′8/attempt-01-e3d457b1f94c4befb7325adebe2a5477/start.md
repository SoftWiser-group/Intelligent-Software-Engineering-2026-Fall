## Product Requirement Document

We're building the reporting layer for a dead-code scanner tool. The scanner already produces raw lists of problems — imports that couldn't be resolved, declared dependencies that are never actually used, and source files that nothing ever imports — and a separate list of what was cleaned up. We need a library that turns these raw results into consistent, human-readable terminal reports so every part of the tool renders results the same way. There are three things the reporting layer needs to do: first, a small helper that normalizes any value into a list (so code that accepts either a single item or a list can always work with a list uniformly); second, a scan results report that shows a summary header with the version and entry point information and then a boxed table for each non-empty problem category with numbered entries; and third, a cleanup report that shows which dependencies were removed and which files were deleted, using boxed tables for non-empty groups and a confirmation line when a group is empty. When the scan finds no problems the report is just a single confirmation line. All reports must fit within an 80-column terminal width and must not use any terminal color codes — handle the layout the same way the existing table-drawing utility does. The box-drawing characters and exact spacing must match the reference implementation exactly so outputs can be diffed.

## Agent assumptions

{
  "questions": [
    {
      "question": "What should normalize_array return for null or a missing value?",
      "answer": "Treat null as a single value and return [null]. Treat a missing value as null.",
      "source": "agent_assumption"
    },
    {
      "question": "What should the dispatcher return for each action?",
      "answer": "Return the rendered result directly: a compact JSON array string for normalize_array and a plain report string for the summary actions.",
      "source": "agent_assumption"
    },
    {
      "question": "Does the scan_summary clean flag or the result lists decide whether to show the confirmation line?",
      "answer": "Treat clean as authoritative. When true, return the single confirmation line even if result lists contain entries.",
      "source": "agent_assumption"
    },
    {
      "question": "How should scan_summary display multiple entry files?",
      "answer": "Display their file values in input order on the entry file line, separated by commas.",
      "source": "agent_assumption"
    },
    {
      "question": "How should non-string problem or removal entries appear in tables?",
      "answer": "Convert each entry to a readable string before rendering its numbered row.",
      "source": "agent_assumption"
    },
    {
      "question": "What should removal_summary show when one group is empty and the other is non-empty?",
      "answer": "Show a confirmation line for the empty group and a boxed table for the non-empty group, in dependency-then-file order.",
      "source": "agent_assumption"
    },
    {
      "question": "Should table headings use singular nouns when a category has one entry?",
      "answer": "Keep the fixed plural wording shown by the one-entry removal examples.",
      "source": "agent_assumption"
    },
    {
      "question": "How should content longer than the 80-column width be rendered?",
      "answer": "Wrap long table content onto continuation lines within the box so no report line exceeds 80 columns.",
      "source": "agent_assumption"
    }
  ]
}
