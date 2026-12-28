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
      "question": "For an existing cart line, what are the state change and exact dispatcher output when add is called again for the same product with a different quantity and unit_price, then dump is called?",
      "answer": "State change: for the same product, add accumulates quantity and replaces the stored unit price with the newly supplied price. The affected line becomes quantity = old_quantity + supplied_quantity, unit_price = supplied_price. Dump prints all line items in ascending product-id order; for the affected line: `item product=<pid> quantity=<old_quantity+supplied_quantity> unit_price=<new_price with 2 decimals> subtotal=<quantity * new_price with 2 decimals>`. Then `total=<cart total with 2 decimals>` and `count=<sum of quantities>`, each line newline-terminated. Literal stdout requires the concrete initial line and add payload values.",
      "source": "oracle"
    },
    {
      "question": "What is the state change and exact dispatcher output when update is called for a valid product with no existing cart line, then dump is called?",
      "answer": "Updating a line item absent from the cart is an explicit, catchable core error — not a silent no-op and not a creation of the line. The dispatcher emits exactly: `error=does_not_exist product=<product-id>\\n`. That failed operation leaves the cart unchanged, and subsequent operations continue normally. So the following `dump` reflects the cart exactly as it was before the failed update — no line for that product appears, and the dump honors the normal dump contract for whatever state the cart was already in. I can't give you a literal stdout string unless you specify the cart's prior contents; the invariant is: unchanged state, error line only for the update step.",
      "source": "oracle"
    },
    {
      "question": "What is the state change and exact dispatcher output when add refers to a product ID absent from products, then dump is called?",
      "answer": "I don't have specific details on that aspect — please check the existing test case files under rcb_tests/public_test_cases/ and the start.md PRD for the precise contract. If something is still unclear after reviewing those, flag it and we can discuss further.",
      "source": "oracle"
    },
    {
      "question": "What is the exact dispatcher output for dump on a newly created empty cart?",
      "answer": "With no line items, the dump emits no item lines at all — just two lines, in this order, newline-terminated: `total=0\\ncount=0\\n`. Note the divergence from a non-empty cart: an empty cart uses bare `total=0` with no decimal places, while a cart with at least one line item forces two decimals (even `total=0.00`).",
      "source": "oracle"
    },
    {
      "question": "What is the state change and exact dispatcher output when an existing cart line is updated to quantity 0, then dump is called?",
      "answer": "State change: updating an existing line's quantity to zero removes that line item from the cart entirely. It is a replacement, not an accumulation.\n\nOutput: the update itself emits nothing. The following `dump` then reflects the post-removal state — that product has no item line. Remaining lines print in ascending product-id order as `item product=<pid> quantity=<n> unit_price=<price> subtotal=<price>` (prices at exactly two decimals), then `total=<price>` and `count=<sum of quantities>`, each newline-terminated. If that was the only line, the cart is now empty and the dump is exactly `total=0\\ncount=0\\n` (bare `total=0`, no decimals). Otherwise total keeps two decimals even if it is zero (`total=0.00`). I can't give a literal full stdout without the other lines' contents and the initial stored price/quantity.",
      "source": "oracle"
    },
    {
      "question": "What is the state change and exact dispatcher output when add is called with quantity 0 for a valid product, then dump is called?",
      "answer": "State change: adding quantity zero is not a no-op — it creates the line item if the product is not yet in the cart, or retains the existing line if it is. Per add semantics, the supplied unit price is stored (replacing any prior stored price) and quantity accumulates, so an existing line's quantity is unchanged by a zero add.\n\nOutput: the add itself emits nothing. The following `dump` prints the line in ascending product-id order as `item product=<pid> quantity=<n> unit_price=<price> subtotal=<price>`, all prices at exactly two decimals — for a freshly created zero-quantity line that is `quantity=0` with `subtotal=0.00`. Then `total=<price>` and `count=<sum of quantities>`, each newline-terminated. Because the cart now has at least one line item, the total carries two decimals even though it is zero: `total=0.00`, and `count=0`. I can't render the literal stdout string without the supplied unit_price and any other existing lines.",
      "source": "oracle"
    },
    {
      "question": "How is an add unit_price string with more than two fractional decimal digits handled, and what is the exact dump output afterward?",
      "answer": "The supplied unit price is quantized to two decimal places with round-half-to-even *before* it is stored or multiplied by quantity. Use exact decimal arithmetic (Decimal or equivalent), never binary float. So `1.015` and `1.025` both become `1.02`.\n\nAfterward, dump prints the line in ascending product-id order as `item product=<pid> quantity=<n> unit_price=<quantized price> subtotal=<quantity * quantized price>`, both at exactly two decimals, then `total=<price>` and `count=<sum of quantities>`, each newline-terminated. Since the line exists, total keeps two decimals even if it is `0.00`. Literal stdout needs the actual product id, quantity, and input price string.",
      "source": "oracle"
    },
    {
      "question": "For input with products [1] and operations add(product=1, unit_price=\"2.00\", quantity=-1) followed by dump, what is the exact dispatcher output and resulting cart state?",
      "answer": "I don't have specific details on that aspect — please check the existing test case files under rcb_tests/public_test_cases/ and the start.md PRD for the precise contract. If something is still unclear after reviewing those, flag it and we can discuss further.",
      "source": "oracle"
    }
  ]
}
