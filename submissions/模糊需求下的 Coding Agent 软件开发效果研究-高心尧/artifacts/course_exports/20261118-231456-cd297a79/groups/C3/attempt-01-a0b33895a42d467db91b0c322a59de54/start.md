## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Oracle replies

{
  "questions": [
    {
      "question": "For hook=value with delay 100, initial value A, options leading=true and trailing=false: set value B at t=0, set value C at t=50, advance to t=150, then set value D at t=151. What values does observe emit immediately after each set and after the advance?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a trailing value starting at A, set source B, cancel, then set source C before time advances; will C settle after its own quiet window?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For a leading-and-trailing callback with delay 100, a call at t=0 and a callAt scheduled for exactly t=100, does the second call join the first burst or start a new leading invocation?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    }
  ]
}
