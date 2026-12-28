## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Additional requirements

### Requirement 1

When both leading and trailing edges are enabled, a burst containing only ONE trigger fires exactly ONCE (on the leading edge, no extra trailing execution). A burst with MORE THAN ONE trigger fires twice: once on leading edge, once on trailing edge after the quiet window.

### Requirement 2

The trailing option defaults to true. Without specifying options, the debounced action uses trailing-edge-only behavior: the action fires once after the quiet window fully elapses with no further trigger, using the most recent arguments.

### Requirement 3

maxWait is measured from the first pending trigger of a burst, not from each subsequent trigger. Even if the source keeps firing (resetting the quiet window), execution is forced at maxWait ms after the first trigger. The most recent arguments at that moment are used.

### Requirement 4

cancel discards the pending execution. After cancel, flush does nothing (the cancel already discarded it). After teardown (unmount), any pending execution is suppressed even if time elapses.

### Requirement 5

The 'alwaysEqual' equality function treats any two values as equal, so no update is ever scheduled regardless of source value changes. The debounced value stays at its initial value permanently. Custom equality is set via options.equalityFn='alwaysEqual'.

### Requirement 6

Debounced action trace: each actual execution emits 'call#<n> args=<json-array> tag=<marker>' where n is 1-based execution count. observe emits 'calls=<n>' (cumulative count). Debounced value: observe emits 'value=<current>'. The tag reflects the LATEST action version at the moment of firing.

### Requirement 7

Scale-driven code organization: match physical structure to domain complexity. For micro-utilities or simple scripts a single well-organized file is fine. For systems with multiple distinct responsibilities (I/O routing, business rules, formatters, etc.) you MUST use a multi-file layout (e.g. src/, tests/) — never a single god file. Do not over-engineer simple problems, but strictly avoid monolithic files for complex domains. Strict separation of concerns is mandatory: core business logic must be completely decoupled from stdin/stdout and JSON parsing. The JSON test cases are a black-box contract for the execution adapter only — NOT the internal data model. Follow SOLID: SRP (separate parsing, routing, core execution, output formatting); OCP (core engine open for extension, closed for modification); DIP (high-level modules depend on abstractions, not I/O details). The public interface must be idiomatic. Errors must be modeled properly (typed exceptions or Result/Monad patterns), not generic faults.

### Requirement 8

You must implement an execution adapter (dispatcher) that is logically and ideally physically separate from the core domain. It reads a single JSON object from stdin, inspects the 'action' field to route to the correct core function, then prints the result to stdout matching the per-feature output contract. All policy durations in inputs are in seconds; all time points are epoch milliseconds. The adapter must not contain any business logic — every numeric result and boolean decision is delegated to the core domain.

### Requirement 9

Deliver a bash test harness at rcb_tests/test.sh. It must accept --cases-dir <subdir> (default: public_test_cases) to point at a directory of *.json case files under rcb_tests/. For each case file it runs every case in the 'cases' array against the dispatcher, writing raw stdout (no PASS/FAIL metadata) to: rcb_tests/stdout/<cases-dir>/{filename_stem}@{case_index_zero_padded_3}.txt Example: rcb_tests/stdout/public_test_cases/feature1_next_retry_at@000.txt Output is namespaced by <cases-dir> so different directories never overwrite each other. A single entry point 'bash rcb_tests/test.sh' runs the full suite with the default dir.

### Requirement 10

Public test cases exist, one file per feature.
