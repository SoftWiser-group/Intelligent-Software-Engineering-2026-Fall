## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Oracle replies

{
  "questions": [
    {
      "question": "For a callback with leading=true and trailing=false, if a second call occurs before the delay expires, is the next leading call allowed delay milliseconds after the first call or delay milliseconds after the second call?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "What step name represents callback teardown in the dispatcher, and what output results from a pending callback followed by that step and runAll?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a value hook configured with leading=true and trailing=false, if the source changes twice within the delay, what value is observed after runAll?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a value hook with a pending change, if the source reverts to the currently settled value before either timer fires, are both the trailing and maxWait timers canceled?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "Which equalityFn selector strings are accepted by the value dispatcher, and what does each compare?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a trailing callback with maxWait, after maxWait forces a call while triggers continue, does the next trigger start a new maxWait window measured from that trigger?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a callback with leading=true, after cancel discards a pending burst, does the next call immediately invoke as a new leading edge?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a value hook whose settled value is the JSON object {\"a\":1}, what exact line does an observe step emit?",
      "answer": "Value hook observe emits `value=<current>`. With a settled value of {\"a\":1}, the line is: value={\"a\":1}",
      "source": "oracle"
    }
  ]
}
