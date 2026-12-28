## Product Requirement Document

We need a small scheduling library that lets developers rate-limit noisy event handlers without writing their own timer bookkeeping. The core idea: wrap an action or a value, declare a quiet window in milliseconds, and get back a version that only fires or settles after activity has paused for that long. There are two primitives — one for functions/actions that take arguments and run side effects, and one for values that track a frequently-changing source. Both should support leading-edge execution (fire immediately on the first event), trailing-edge (the default, fire after the quiet window), or both together. When both edges are enabled, a burst with only one trigger fires just once; more than one trigger fires on both edges. There must also be a hard upper bound option: if the source keeps firing continuously, execution is forced no later than that bound measured from the first pending trigger. Both primitives need explicit cancel (discard pending) and flush (run immediately) controls. After teardown, any pending action is suppressed — handle disposal the same way the value primitive handles its equality check, where cleanup happens predictably. For the value primitive, a custom equality function can suppress updates when the new value is considered the same as the current one. The library must use a deterministic virtual clock for testing rather than real wall-clock time.

## Agent assumptions

{
  "questions": [
    {
      "question": "When leading is true and trailing is omitted, is the trailing edge enabled?",
      "answer": "Yes. Omitted trailing defaults to true, so a burst with multiple triggers fires on both edges.",
      "source": "agent_assumption"
    },
    {
      "question": "How does callAt interact with the virtual clock?",
      "answer": "callAt schedules a call at the current virtual time plus its delay; it runs when advance or runAll reaches that time.",
      "source": "agent_assumption"
    },
    {
      "question": "What happens when a callAt event and a debounce timer are due at the same time?",
      "answer": "Process events in the order they were scheduled.",
      "source": "agent_assumption"
    },
    {
      "question": "What does runAll execute?",
      "answer": "Run every scheduled virtual-clock event until no timers remain, including callAt events and timers they create.",
      "source": "agent_assumption"
    },
    {
      "question": "Does setProps replace or merge existing props?",
      "answer": "Merge the supplied props with the current props; omitted fields retain their values.",
      "source": "agent_assumption"
    },
    {
      "question": "How are non-string values written in value observation lines?",
      "answer": "Convert the settled value to a string using JavaScript-style string conversion, then write `value=<converted value>\\n`.",
      "source": "agent_assumption"
    },
    {
      "question": "What does flush do after a leading-edge invocation when no trailing invocation is pending?",
      "answer": "It does nothing and produces no additional invocation.",
      "source": "agent_assumption"
    },
    {
      "question": "What dispatcher step represents teardown, and what happens afterward?",
      "answer": "Assume `unmount` represents teardown. It discards pending work, and later timer advancement produces no action or value update.",
      "source": "agent_assumption"
    }
  ]
}
