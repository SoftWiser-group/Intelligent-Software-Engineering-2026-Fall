## Product Requirement Document

Hey team, we need a shopping cart feature for the storefront project. Basically customers keep losing their cart contents between page loads which is super frustrating and we're getting complaints. The cart needs to stick around for the whole browsing session — similar to how we handled persistence in that user login flow we did before.

Each item in the cart should track how many the customer wants and what price they're paying, and we need the math to be solid — accounting had some issues last quarter with totals being slightly off on invoices so that's a hard requirement this time. Products should be identifiable and if someone picks the same product twice it shouldn't create a duplicate entry, just update it.

We also want a nice readable description for each cart line so customer service can read it out without looking at raw IDs.

On the technical side, keep the cart logic separate from whatever reads/writes to the outside world — we've had issues before where business logic got tangled up with I/O stuff and it made testing a nightmare. We need a test runner script too that can just be pointed at a folder of test cases and runs everything automatically, writing outputs somewhere we can diff them.

Basically model it after the architecture approach we used in the inventory module — small, clean, no over-engineering. Let me know if anything is unclear.

## Agent assumptions

{
  "questions": [
    {
      "question": "Does the dispatcher receive one case input or the surrounding test-file object?",
      "answer": "Assume it receives one JSON object shaped like each case's `input`, with `products` and `operations`; the test-file `description`, `cases`, and `expected_output` fields belong to the runner.",
      "source": "agent_assumption"
    },
    {
      "question": "How is a browsing session identified across separate dispatcher calls?",
      "answer": "Assume the dispatcher owns one implicit session per case, and `reopen` resolves its existing cart. The examples provide no session identifier or cross-process persistence contract.",
      "source": "agent_assumption"
    },
    {
      "question": "What happens when `add` targets a product already in the cart?",
      "answer": "Assume it updates the existing line by replacing its quantity and unit price, leaving one line for that product.",
      "source": "agent_assumption"
    },
    {
      "question": "What happens when `update` targets a product absent from the cart?",
      "answer": "Assume it has no effect and creates no line; the public example covers only an existing product.",
      "source": "agent_assumption"
    },
    {
      "question": "What quantities are valid?",
      "answer": "Assume quantities are positive integers. Behavior for zero, negative, or noninteger quantities is unspecified by the examples.",
      "source": "agent_assumption"
    },
    {
      "question": "How should prices with more than two decimal places be handled?",
      "answer": "Assume unit prices are valid decimal money amounts with at most two fractional digits; output always uses exactly two digits. No rounding rule is established for finer precision.",
      "source": "agent_assumption"
    },
    {
      "question": "In what order are multiple cart lines printed by `dump`?",
      "answer": "Assume insertion order, with one line per distinct product, followed by `total` and the sum of quantities as `count`.",
      "source": "agent_assumption"
    },
    {
      "question": "Where does the human-readable product name in `label` come from?",
      "answer": "Assume the dispatcher resolves the referenced product's type name; for the supplied product, that name is `User`. The input provides no separate name field or general naming rule.",
      "source": "agent_assumption"
    }
  ]
}
