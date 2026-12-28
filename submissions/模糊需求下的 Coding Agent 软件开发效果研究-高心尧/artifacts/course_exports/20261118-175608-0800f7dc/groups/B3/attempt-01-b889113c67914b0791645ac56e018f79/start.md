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
      "question": "When an add operation targets a product already in the cart, does it replace the existing line quantity and unit price or increase the quantity, and which unit price is retained?",
      "answer": "'add' accumulates: it adds the supplied quantity to the existing line quantity and replaces the stored unit price with the newly supplied price. It does not replace the quantity.",
      "source": "oracle"
    },
    {
      "question": "For a dump after adding two distinct products, what exact lines and ordering are emitted, including each item field, total, count, separators, two-decimal formatting, and final newline? For example, products [1,2], add product 2 at 3.20 quantity 2, then add product 1 at 1 quantity 3, then dump.",
      "answer": "Line items are listed in ascending numeric product-id order, then total, then count (sum of quantities). For your example:\n\nitem product=1 quantity=3 unit_price=1.00 subtotal=3.00\nitem product=2 quantity=2 unit_price=3.20 subtotal=6.40\ntotal=9.40\ncount=5\n\nEach line ends with a newline, including the final 'count' line.",
      "source": "oracle"
    },
    {
      "question": "What does an update operation do when its product is listed in products but has no line item in the cart yet: create a line, leave the cart unchanged, or raise an error, and what output does the dispatcher emit for that operation?",
      "answer": "It is an explicit, catchable core error — the cart is left unchanged and later operations continue. The adapter emits exactly: 'error=does_not_exist product=<product-id>\\n' (with the actual product id substituted). It does not create a line item.",
      "source": "oracle"
    }
  ]
}
