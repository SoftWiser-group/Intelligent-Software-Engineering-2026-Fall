using UnityEngine;

namespace SproutHarbor
{
    internal static class VibeHenGait
    {
        internal static HenFootPose Sample(float distance, bool right)
        {
            const float strideLength = .42f;
            const float strideAmplitude = .12f;
            const float liftHeight = .075f;

            float phase = distance / strideLength * Mathf.PI * 2f;
            if (!right)
                phase += Mathf.PI;

            float forward = Mathf.Sin(phase) * strideAmplitude;
            float swing = Mathf.Max(0f, Mathf.Cos(phase));
            float lift = liftHeight * swing * swing;
            float pitch = swing * 18f;
            return new HenFootPose(forward, lift, pitch);
        }
    }
}
