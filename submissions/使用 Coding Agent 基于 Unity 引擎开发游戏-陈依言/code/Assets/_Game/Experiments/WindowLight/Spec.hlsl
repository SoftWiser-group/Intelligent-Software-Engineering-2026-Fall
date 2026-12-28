#ifndef SPROUT_HARBOR_WINDOW_LIGHT_SPEC_INCLUDED
#define SPROUT_HARBOR_WINDOW_LIGHT_SPEC_INCLUDED

float WindowPaneSpecOverlap(float p, float softness, float lower, float upper)
{
    // Filter-relative coordinates preserve narrow footprints near a pane edge.
    float clippedLower = max(lower - p, -softness);
    float clippedUpper = min(upper - p, softness);
    return max(clippedUpper - clippedLower, 0.0);
}

float WindowPaneSpecAxis(float p, float bar, float softness)
{
    if (softness <= 0.0)
    {
        // Use the box filter's zero-width limit at each boundary.
        float distance = abs(p);
        if (bar >= 1.0 || distance < bar || distance > 1.0)
            return 0.0;
        if (distance == 1.0 || (bar > 0.0 && distance == bar))
            return 0.5;
        return 1.0;
    }

    float left = WindowPaneSpecOverlap(p, softness, -1.0, -bar);
    float right = WindowPaneSpecOverlap(p, softness, bar, 1.0);
    return saturate((left + right) / (2.0 * softness));
}

// The separable box filter antialiases the bars and frame. Each axis has
// finite support: coverage is zero once the footprint clears [-1, 1].
float WindowPaneSpec(float2 p, float2 barHalfWidth, float2 softness)
{
    return WindowPaneSpecAxis(p.x, barHalfWidth.x, softness.x)
         * WindowPaneSpecAxis(p.y, barHalfWidth.y, softness.y);
}

#endif
