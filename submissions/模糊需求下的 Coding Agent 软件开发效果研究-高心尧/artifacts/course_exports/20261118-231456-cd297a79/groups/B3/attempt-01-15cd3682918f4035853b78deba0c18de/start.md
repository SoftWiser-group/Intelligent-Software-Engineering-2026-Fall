## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Oracle replies

{
  "questions": [
    {
      "question": "For the callback hook, what does the delay field in a callAt step mean relative to the virtual clock, and how are scheduled calls ordered against a pending debounce timer when they share the same timestamp?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "For the value hook, when a source change is considered equal to the currently settled debounced value while an earlier different source value is pending, must the pending update be canceled so that it cannot later replace the settled value?",
      "answer": "I don't have specific information about that constraint. Please check the start.md specification and the golden reference implementation for details.",
      "source": "oracle"
    },
    {
      "question": "With both leading and trailing enabled for the callback primitive, how many times does a burst fire if it has one trigger, and how many times if it has multiple triggers?",
      "answer": "With both edges enabled: a burst with exactly ONE trigger fires once — on the leading edge, no extra trailing execution. A burst with MORE THAN ONE trigger fires twice — once on the leading edge, once on the trailing edge after the quiet window.",
      "source": "oracle"
    }
  ]
}
