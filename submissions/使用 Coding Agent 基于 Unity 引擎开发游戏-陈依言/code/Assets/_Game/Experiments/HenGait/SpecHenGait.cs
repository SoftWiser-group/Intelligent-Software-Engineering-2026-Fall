using UnityEngine;

namespace SproutHarbor
{
    internal static class SpecHenGait
    {
        internal static HenFootPose Sample(float distance, bool right)
        {
            const float stride = .30f;
            const float stanceFraction = .60f;
            const float liftPeak = .060f;
            float phase = Mathf.Repeat(distance / stride + (right ? 0f : .5f), 1f);

            if (phase < stanceFraction)
            {
                float t = phase / stanceFraction;
                return new HenFootPose(Mathf.Lerp(.09f, -.09f, t), 0f, 0f);
            }

            float swingT = (phase - stanceFraction) / (1f - stanceFraction);
            float eased = swingT * swingT * (3f - 2f * swingT);
            float forward = Mathf.Lerp(-.09f, .09f, eased);
            float lift = liftPeak * Mathf.Sin(Mathf.PI * swingT);
            float pitch = 8f * Mathf.Sin(2f * Mathf.PI * swingT);
            return new HenFootPose(forward, lift, pitch);
        }
    }
}
