"""Fit ranked source lines and explicit omission counts into a model-facing view."""
from functools import lru_cache


def ranked_lines(lines, priorities, budget, counter):
    """Prefer early priorities, retain source order and mark each omitted interval."""
    if not lines or budget < 1:
        return None
    count = len(lines)
    chosen = []
    seen = set()
    remaining = budget

    @lru_cache(maxsize=512)
    def cost(text):
        return counter.text(text)

    for index in priorities:
        if not 0 <= index < count or index in seen:
            continue
        seen.add(index)
        size = cost(lines[index]) + 1
        if size <= remaining:
            chosen.append(index)
            remaining -= size
        if remaining < 2:
            break

    def render(prefix):
        last = -1
        output = []
        for index in sorted(chosen[:prefix]):
            if index > last + 1:
                output.append(f"… {index - last - 1} lines omitted …")
            output.append(lines[index])
            last = index
        if last + 1 < count:
            output.append(f"… {count - last - 1} lines omitted …")
        return "\n".join(output)

    # Line costs are estimates. Count the final serialized view, including every marker.
    if chosen:
        view = render(len(chosen))
        if counter.text(view) <= budget:
            return view
    low, high = 0, len(chosen)
    while low + 1 < high:
        mid = (low + high) // 2
        if counter.text(render(mid)) <= budget:
            low = mid
        else:
            high = mid
    return render(low) if low else None
