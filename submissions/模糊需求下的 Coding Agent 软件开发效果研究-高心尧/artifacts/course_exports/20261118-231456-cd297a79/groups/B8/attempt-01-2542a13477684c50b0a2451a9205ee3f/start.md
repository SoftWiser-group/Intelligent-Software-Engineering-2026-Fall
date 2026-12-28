## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Oracle replies

{
  "questions": [
    {
      "question": "For the callback hook, when a call is pending and a later call occurs before the quiet period expires, exactly when does the trailing invocation happen, which call arguments does it use, and what are the emitted output lines for call events and observe steps?",
      "answer": "For the default trailing behavior, the pending invocation fires once after the quiet window fully elapses with no further trigger, using the most recent arguments. Each actual execution emits `call#<n> args=<json-array> tag=<marker>` where `n` is 1-based; the tag reflects the latest action version at firing. Observe steps emit `calls=<n>` with the cumulative count.",
      "source": "oracle"
    },
    {
      "question": "For callback hook options leading and trailing, what are the default values, and how many executions occur for a one-call burst versus a multiple-call burst when leading is true and trailing is true, and when leading is true and trailing is false?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For the value hook with leading enabled and trailing enabled, how does the displayed value change across a burst containing one source change versus a burst containing multiple source changes?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For the value hook with maxWait, when does the maximum-wait timer start, and does a later source change reset its deadline?",
      "answer": "maxWait is measured from the first pending trigger of the burst, not from each subsequent trigger. Later source changes do not reset that deadline — they only reset the quiet window. Execution is forced at maxWait ms after the first trigger, using the most recent arguments at that moment.",
      "source": "oracle"
    },
    {
      "question": "For the value hook, if a source value differs from the settled debounced value and an update is pending, then the source returns to a value equal to the settled value before the timer fires, what happens to the pending update and subsequent observe output?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For the callback hook, if setProps changes the action tag while a trailing invocation is pending, which tag appears on the invocation line when it fires?",
      "answer": "The tag reflects the LATEST action version at the moment of firing.",
      "source": "oracle"
    },
    {
      "question": "For the callback hook, what does flush do when a trailing invocation is pending, and what does a later runAll do after that flush?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For the value hook, what exact line does an observe step output, including value formatting and trailing newline?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    }
  ]
}
