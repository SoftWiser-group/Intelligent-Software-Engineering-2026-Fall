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
      "question": "If add is called twice for product 1 in one session, first with unit_price 100 and quantity 3, then with unit_price 200 and quantity 2, what is the exact output of a following dump?",
      "answer": "Add accumulates quantity and replaces the stored unit price, so product 1 ends at quantity 5 and unit price 200.00. The exact dump output is:\nitem product=1 quantity=5 unit_price=200.00 subtotal=1000.00\ntotal=1000.00\ncount=5\n",
      "source": "oracle"
    },
    {
      "question": "With products [1, 2], add product 2 at unit_price 3.20 and quantity 2, then add product 1 at unit_price 1.00 and quantity 3, then dump. What is the exact dump output, including line order, total, count, separators, numeric formatting, and trailing newline?",
      "answer": "Line items are listed in ascending numeric product-id order, so product 1 precedes product 2 regardless of insertion order. Prices carry exactly two decimal places, and the whole output ends with a trailing newline:\nitem product=1 quantity=3 unit_price=1.00 subtotal=3.00\\nitem product=2 quantity=2 unit_price=3.20 subtotal=6.40\\ntotal=9.40\\ncount=5\\n",
      "source": "oracle"
    },
    {
      "question": "With products [1] and an initially empty cart, if the operations are update product 1 with unit_price 2.00 and quantity 3, followed by dump, what exactly happens and what output is produced?",
      "answer": "Updating a line item that is absent from the cart is an explicit, catchable core error — it does not create the item. The failed operation leaves the cart unchanged, and later operations continue, so the dump then reports an empty cart. Exact stdout:\nerror=does_not_exist product=1\\ntotal=0\\ncount=0\\n",
      "source": "oracle"
    }
  ]
}
