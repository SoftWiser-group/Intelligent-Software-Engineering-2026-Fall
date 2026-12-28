## Product Requirement Document

Hey team, we need a shopping cart feature for the storefront project. Basically customers keep losing their cart contents between page loads which is super frustrating and we're getting complaints. The cart needs to stick around for the whole browsing session — similar to how we handled persistence in that user login flow we did before.

Each item in the cart should track how many the customer wants and what price they're paying, and we need the math to be solid — accounting had some issues last quarter with totals being slightly off on invoices so that's a hard requirement this time. Products should be identifiable. Adding the same product again must increase its existing quantity and use the new unit price; it must not create a duplicate entry. An explicit update instead replaces the quantity and unit price.

We also want a nice readable description for each cart line so customer service can read it out without looking at raw IDs.

On the technical side, keep the cart logic separate from whatever reads/writes to the outside world — we've had issues before where business logic got tangled up with I/O stuff and it made testing a nightmare. We need a test runner script too that can just be pointed at a folder of test cases and runs everything automatically, writing outputs somewhere we can diff them.

Basically model it after the architecture approach we used in the inventory module — small, clean, no over-engineering. Let me know if anything is unclear.

## Additional requirements

### Requirement 1

Each 'reopen' operation against the same session must emit 'same_cart=yes' at that point in the operation sequence. The cart remains available to later operations, including another 'reopen' or a state dump.

### Requirement 2

The cart state dump must list each line item on its own line in the format: 'item product=<product-id> quantity=<n> unit_price=<price> subtotal=<price>', with line items ordered by ascending numeric product id. After all line items, print 'total=<price>' (sum of subtotals) and then 'count=<n>' (sum of all quantities). Unit prices and subtotals always have exactly two decimal places. A nonempty cart's total also has two decimal places, including 'total=0.00' when its line items have zero subtotal. A cart with no line items instead prints 'total=0' and 'count=0'.

### Requirement 3

All monetary calculations (subtotals, totals) must use exact decimal arithmetic — not binary floating-point (float/double). Quantize each supplied unit price to two decimal places using round-half-to-even before storing it or multiplying by quantity; for example, 1.015 and 1.025 both become 1.02. Four units at 3.20 must yield exactly 12.80. Use a Decimal or equivalent exact-arithmetic type in the implementation.

### Requirement 4

Adding a product already in the cart accumulates the supplied quantity onto that line item and replaces its unit price with the newly supplied price. Adding with quantity zero still creates or retains the line item. An explicit 'update' of an existing item instead replaces its quantity and unit price entirely: updating a quantity-3 item to quantity-2 results in exactly 2 units, while updating its quantity to zero removes the line item. 'remove' deletes one existing line item and 'clear' deletes all line items.

### Requirement 5

The label operation outputs a single line in the format 'label=<quantity> units of <product-type-name>', where the product-type-name is the class/type name of the product object (e.g. 'User' for a Django User product fixture with id=1). Example: 'label=3 units of User'.

### Requirement 6

The test runner is invoked via 'bash rcb_tests/test.sh' and accepts an optional '--cases-dir <subdir>' argument (default: 'public_test_cases'). For each test case it writes one output file at 'rcb_tests/stdout/<cases-dir>/{stem}@{index:03}.txt' containing only the raw stdout from the program. Public cases may include 'expected_output' for local comparison, but evaluation cases omit that field; the runner must still execute every case and write every output file.

### Requirement 7

The core cart logic must be completely decoupled from stdin/stdout and JSON parsing. A separate execution adapter (entry point) is responsible for reading JSON from stdin, translating the command sequence into calls on the cart core, and writing results to stdout. The cart aggregate, line item storage, money computation, and output formatting must each be in distinct, cohesive units.

### Requirement 8

Operations on absent line items must be modeled as explicit, catchable error conditions. The adapter prints 'error=does_not_exist product=<product-id>' for an absent 'update' or 'remove', and 'error=unknown_operation op=<name>' for an unknown operation. Each error line ends with a newline; processing continues with later operations and the cart state remains unchanged by the failed operation.

### Requirement 9

The JSON input contains a 'products' field which is a list of product IDs (integers). For this task, every ID in that list identifies a Django User test fixture whose pk equals the ID; for example, IDs 1 and 2 identify User objects with pk=1 and pk=2. The adapter constructs these User fixtures and passes them into cart operations as product references. Therefore the product-type name used by 'label' is 'User' for every ID listed in 'products'.

### Requirement 10

Scale-driven code organization: match physical structure to domain complexity. For micro-utilities or simple scripts a single well-organized file is fine. For systems with multiple distinct responsibilities (I/O routing, business rules, formatters, etc.) you MUST use a multi-file layout (e.g. src/, tests/) — never a single god file. Do not over-engineer simple problems, but strictly avoid monolithic files for complex domains. Strict separation of concerns is mandatory: core business logic must be completely decoupled from stdin/stdout and JSON parsing. The JSON test cases are a black-box contract for the execution adapter only — NOT the internal data model. Follow SOLID: SRP (separate parsing, routing, core execution, output formatting); OCP (core engine open for extension, closed for modification); DIP (high-level modules depend on abstractions, not I/O details). The public interface must be idiomatic. Errors must be modeled properly (typed exceptions or Result/Monad patterns), not generic faults.

### Requirement 11

You must implement an execution adapter (dispatcher) that is logically and ideally physically separate from the core domain. It reads one JSON object from stdin with a 'products' array of integer IDs and an ordered 'operations' array. For each operation, inspect its 'op' field ('add', 'update', 'remove', 'clear', 'reopen', 'dump', or 'label'), delegate cart behavior to the core, and concatenate the output from each observable operation in sequence. There is no top-level 'action' field. The adapter must not contain cart business logic.

### Requirement 12

Deliver a bash test harness at rcb_tests/test.sh. It must accept --cases-dir <subdir> (default: public_test_cases) to point at a directory of *.json case files under rcb_tests/. For each case file it runs every case in the 'cases' array against the dispatcher, writing raw stdout (no PASS/FAIL metadata) to: rcb_tests/stdout/<cases-dir>/{filename_stem}@{case_index_zero_padded_3}.txt Example: rcb_tests/stdout/public_test_cases/feature1_session_persistence@000.txt Output is namespaced by <cases-dir> so different directories never overwrite each other. The runner must not require 'expected_output' to be present at evaluation time and must write all output files even if one case fails.

### Requirement 13

Public test cases exist, one file per feature.

### Requirement 14

Here are the public test cases for feature1_session_persistence:
{
  "description": "A cart is bound to a caller session on first use and persists for the lifetime of that session. Re-establishing a cart against the same session must resolve to the same underlying open cart rather than starting a new one, so its contents survive across separate request cycles.",
  "cases": [
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "100",
            "quantity": 1
          },
          {
            "op": "reopen"
          },
          {
            "op": "dump"
          }
        ]
      },
      "expected_output": "same_cart=yes\nitem product=1 quantity=1 unit_price=100.00 subtotal=100.00\ntotal=100.00\ncount=1\n"
    }
  ]
}

### Requirement 15

Here are the public test cases for feature2_add_item:
{
  "description": "Adding a product places a line item in the cart that references the product and records its quantity and unit price. A freshly added line item is retrievable from the cart with the supplied quantity and stored unit price, and its subtotal equals quantity times that stored price.",
  "cases": [
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "100",
            "quantity": 1
          },
          {
            "op": "dump"
          }
        ]
      },
      "expected_output": "item product=1 quantity=1 unit_price=100.00 subtotal=100.00\ntotal=100.00\ncount=1\n"
    }
  ]
}

### Requirement 16

Here are the public test cases for feature3_subtotal_decimal:
{
  "description": "A line item's subtotal is its quantity multiplied by its unit price, computed with exact fixed-point decimal arithmetic. Unit prices may be whole numbers or fractional money amounts, and the subtotal preserves two-decimal monetary precision without floating-point rounding error.",
  "cases": [
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "100",
            "quantity": 3
          },
          {
            "op": "dump"
          }
        ]
      },
      "expected_output": "item product=1 quantity=3 unit_price=100.00 subtotal=300.00\ntotal=300.00\ncount=3\n"
    },
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "3.20",
            "quantity": 4
          },
          {
            "op": "dump"
          }
        ]
      },
      "expected_output": "item product=1 quantity=4 unit_price=3.20 subtotal=12.80\ntotal=12.80\ncount=4\n"
    }
  ]
}

### Requirement 17

Here are the public test cases for feature4_update_item:
{
  "description": "Updating an existing line item replaces its quantity and unit price with the supplied values (it does not accumulate onto the prior quantity). After an update, the cart total reflects the new unit price times the new quantity, and the cart's reported item count equals the new quantity.",
  "cases": [
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "100",
            "quantity": 3
          },
          {
            "op": "update",
            "product": 1,
            "unit_price": "200",
            "quantity": 2
          },
          {
            "op": "dump"
          }
        ]
      },
      "expected_output": "item product=1 quantity=2 unit_price=200.00 subtotal=400.00\ntotal=400.00\ncount=2\n"
    }
  ]
}

### Requirement 18

Here are the public test cases for feature5_item_label:
{
  "description": "A line item carries a human-readable label that combines its quantity with the name of the product type it references, so a cart listing can be rendered without inspecting raw fields.",
  "cases": [
    {
      "input": {
        "products": [
          1
        ],
        "operations": [
          {
            "op": "add",
            "product": 1,
            "unit_price": "100",
            "quantity": 3
          },
          {
            "op": "label",
            "product": 1
          }
        ]
      },
      "expected_output": "label=3 units of User\n"
    }
  ]
}
