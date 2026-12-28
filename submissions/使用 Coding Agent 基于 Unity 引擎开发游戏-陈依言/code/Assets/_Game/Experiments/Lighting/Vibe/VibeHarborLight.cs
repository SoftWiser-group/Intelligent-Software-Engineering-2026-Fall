using UnityEngine;

namespace SproutHarbor
{
    internal static class VibeHarborLight
    {
        internal static void Apply(ref HarborLightFrame frame, HarborLookProfile profile, bool raining)
        {
            if (profile == null) return;

            // Warm key light preserves the selected palette while separating sunlit surfaces.
            frame.SunColor = Color.Lerp(frame.SunColor, new Color(1f, .93f, .80f, 1f), raining ? .10f : .20f);
            frame.SunIntensity *= raining ? 1.015f : 1.075f;
            frame.ShadowStrength = Mathf.Clamp01(frame.ShadowStrength * (raining ? 1.025f : 1.12f));

            // Cool sky bounce and a restrained green ground bounce keep shaded forms legible.
            frame.Ambient = Color.Lerp(frame.Ambient, new Color(.69f, .79f, .78f, 1f), raining ? .09f : .14f);
            frame.SkyFill = Vector3.Lerp(frame.SkyFill, new Vector3(.60f, .73f, .91f), raining ? .10f : .18f);
            frame.GroundFill = Vector3.Lerp(frame.GroundFill, new Vector3(.51f, .57f, .39f), raining ? .08f : .14f);
            frame.Daylight = Vector3.Lerp(frame.Daylight, new Vector3(1.23f, 1.12f, .91f), raining ? .04f : .12f);

            // A broad, soft toon transition keeps small produce and leaves readable.
            frame.Terminator = Mathf.Clamp(frame.Terminator + .025f, .08f, .38f);
            frame.Softness = Mathf.Clamp(frame.Softness + (raining ? .018f : .012f), .025f, .12f);
            frame.ContinuousDiffuse = Mathf.Clamp01(frame.ContinuousDiffuse + .07f);
            frame.Rim = Vector3.Lerp(frame.Rim, new Vector3(.33f, .30f, .20f), raining ? .08f : .18f);

            // Keep canopy bounce and broad cloud variation gentle, especially in rain.
            frame.CharacterFill = Mathf.Clamp01(frame.CharacterFill + (raining ? .015f : .045f));
            frame.CrownRelight = Mathf.Clamp01(Mathf.Max(frame.CrownRelight, raining ? .58f : .68f));
            frame.CloudShadow = Mathf.Clamp(frame.CloudShadow + (raining ? .01f : .045f), 0f, .42f);
            frame.HazeAmount = Mathf.Clamp01(frame.HazeAmount + (raining ? .015f : .045f));
        }
    }
}
