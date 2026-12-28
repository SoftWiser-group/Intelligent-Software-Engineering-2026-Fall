## Product Requirement Document

Hey team, we need a shopping cart feature for the storefront project. Basically customers keep losing their cart contents between page loads which is super frustrating and we're getting complaints. The cart needs to stick around for the whole browsing session — similar to how we handled persistence in that user login flow we did before.

Each item in the cart should track how many the customer wants and what price they're paying, and we need the math to be solid — accounting had some issues last quarter with totals being slightly off on invoices so that's a hard requirement this time. Products should be identifiable and if someone picks the same product twice it shouldn't create a duplicate entry, just update it.

We also want a nice readable description for each cart line so customer service can read it out without looking at raw IDs.

On the technical side, keep the cart logic separate from whatever reads/writes to the outside world — we've had issues before where business logic got tangled up with I/O stuff and it made testing a nightmare. We need a test runner script too that can just be pointed at a folder of test cases and runs everything automatically, writing outputs somewhere we can diff them.

Basically model it after the architecture approach we used in the inventory module — small, clean, no over-engineering. Let me know if anything is unclear.

## Oracle replies

{
  "questions": [
    {
      "question": "What is the dispatcher input framing and response framing for one test case: does it read one JSON object from stdin, and exactly what does it write to stdout when operations are processed?",
      "answer": "Read exactly one JSON object from stdin with 'products' (list of integer product IDs) and 'operations' (ordered list; no top-level 'action' field). Route each operation by its 'op' field. Write only the concatenated raw stdout of observable operations, in order. No extra wrapper or framing.",
      "source": "oracle"
    },
    {
      "question": "For the dispatcher products list, what object does each integer product ID identify, including its display name for the label operation?",
      "answer": "Each integer in 'products' identifies a Django User test fixture whose pk equals that ID; the adapter constructs these User fixtures and passes them as product references. Since the product type is User, the label's product-type-name is 'User' — e.g. 'label=3 units of User'.",
      "source": "oracle"
    },
    {
      "question": "For a dump operation after multiple products have been added, what exact item-line order and stdout format should the dispatcher emit, including total, count, numeric formatting, and final newline?",
      "answer": "For a cart with line items, emit one 'item' line per line item in ascending numeric product-id order: 'item product=<product-id> quantity=<n> unit_price=<price> subtotal=<price>'. Then emit 'total=<price>' and 'count=<n>' (sum of quantities). Unit prices and subtotals always have exactly two decimal places; because the cart has at least one line item, total also has two decimal places (even when zero, e.g. 'total=0.00'). Each emitted line is newline-terminated, including the final line.",
      "source": "oracle"
    },
    {
      "question": "What exact stdout does the dispatcher emit for a dump operation when the cart has no line items, including total and count formatting and trailing newline?",
      "answer": "With no line items, a dump emits no 'item' lines — just 'total=0' and 'count=0', each on its own newline-terminated line: 'total=0\\ncount=0\\n'. Note the integer form: no decimal places, since there are no line items.",
      "source": "oracle"
    },
    {
      "question": "If an add operation references a product already in the cart, does it replace or accumulate quantity and unit price, and how many line items remain for that product?",
      "answer": "'add' accumulates: adding an existing product adds the supplied quantity to the stored quantity and replaces the stored unit price with the newly supplied price. It stays a single line item for that product — no duplicate line is created.",
      "source": "oracle"
    },
    {
      "question": "What does an update operation do when its product has no existing line item, and does that operation itself emit stdout?",
      "answer": "Updating an absent line item is an explicit, catchable core error. The adapter emits 'error=does_not_exist product=<product-id>\\n'. The failed operation leaves the cart unchanged, and later operations continue.",
      "source": "oracle"
    },
    {
      "question": "When an add operation names a product ID absent from the top-level products list, what exact stdout and cart state result, and do later operations continue?",
      "answer": "I don't have specific details on that aspect — please check the existing test case files under rcb_tests/public_test_cases/ and the start.md PRD for the precise contract. If something is still unclear after reviewing those, flag it and we can discuss further.",
      "source": "oracle"
    },
    {
      "question": "For each reopen operation, what exact stdout line is emitted, and which cart session and contents must it use?",
      "answer": "Each 'reopen' emits the single newline-terminated line 'same_cart=yes' at that point in the operation sequence. It must resolve against the same session's existing cart — not a new one — so the prior contents remain, and the same cart stays available for later operations such as another reopen or a dump.",
      "source": "oracle"
    }
  ]
}
