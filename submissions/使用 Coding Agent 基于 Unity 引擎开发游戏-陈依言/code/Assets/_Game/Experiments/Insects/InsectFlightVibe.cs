using UnityEngine;

namespace SproutHarbor
{
    internal static class InsectFlightVibe
    {
        internal static Vector3 Offset(float seconds, float phase, float radius, float lift)
        {
            // Ease into and out of each pass so the insect briefly hangs in reach.
            float pass = 0.95f * seconds + phase
                + 0.9f * Mathf.Sin(0.84f * seconds + phase);
            float crosswind = 0.63f * seconds + phase;

            // The lateral sweep changes from one pass to the next.
            float along = radius * Mathf.Sin(pass);
            float across = radius * Mathf.Cos(pass)
                * (0.22f + 0.55f * Mathf.Sin(crosswind));
            float height = lift * (0.5f + 0.32f * Mathf.Sin(pass - 0.65f)
                + 0.12f * Mathf.Sin(1.72f * seconds + phase));

            // Give each insect a different heading without changing its reach.
            float headingX = Mathf.Cos(phase);
            float headingZ = Mathf.Sin(phase);
            return new Vector3(
                along * headingX - across * headingZ,
                height,
                along * headingZ + across * headingX);
        }
    }
}
