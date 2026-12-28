using UnityEngine;

namespace SproutHarbor
{
    internal static class MeadowBladeVibe
    {
        internal static Vector4 Sample(float t, float height, float halfWidth, float lean, float curl)
        {
            float u = Mathf.Clamp01(t);
            float u2 = u * u;

            // Lean grows steadily from the root; curl eases in near the tip so
            // the blade finishes with a soft hook instead of a sharp kink.
            float tipEase = u2 * (3f - 2f * u);
            float sideways = lean * u + curl * tipEase * 0.28f;
            float forward = curl * tipEase;
            float bladeHeight = height * u;

            // Keep a broad lower leaf and a gently narrowing shoulder before
            // closing cleanly to a point at the tip.
            float taper = (1f - u) * (1f + 0.34f * Mathf.Sin(Mathf.PI * u));
            float bladeHalfWidth = Mathf.Max(0f, halfWidth * taper);

            return new Vector4(sideways, bladeHeight, forward, bladeHalfWidth);
        }
    }
}
