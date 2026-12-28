using UnityEngine;

namespace SproutHarbor
{
    /// <summary>Side lighting tuned for the farm camera and the existing look profiles.</summary>
    internal static class SpecHarborLight
    {
        // Keep weather behavior grouped here so every application starts from the
        // profile's freshly composed frame and never accumulates across toggles.
        static class ClearWeather
        {
            public const float StorybookElevation = 35f;
            public const float StorybookYaw = 66f;
            public const float StorybookShadow = 0.89f;
            public const float OtherShadowGain = 1.08f;
            public const float MaxShadow = 0.93f;
            public const float WarmSunMix = 0.055f;
            public const float WarmAmbientMix = 0.035f;
            public const float TerminatorGain = 1.08f;
            public const float SoftnessGain = 1.15f;
            public const float FillGain = 1.035f;
            public const float HazeStartShift = 0.24f;
        }

        static class RainWeather
        {
            public const float MaxShadow = 0.42f;
            public const float CoolMix = 0.08f;
            public const float AmbientMix = 0.045f;
            public const float SoftnessGain = 1.15f;
            public const float CrownRelightFloor = 0.08f;
            public const float HazeGain = 1.04f;
        }

        internal static void Apply(ref HarborLightFrame frame, HarborLookProfile profile, bool raining)
        {
            if (profile == null) return;

            if (raining)
            {
                ApplyRain(ref frame);
                return;
            }

            ApplyClear(ref frame, profile);
        }

        static void ApplyClear(ref HarborLightFrame frame, HarborLookProfile profile)
        {
            bool storybook = profile.id == "storybook";
            if (storybook)
            {
                // Light from screen left at the standard farm camera bearing (-23 degrees).
                // The road beside the cottage receives the shadow where it can be seen.
                frame.SunRotation = Quaternion.Euler(ClearWeather.StorybookElevation, ClearWeather.StorybookYaw, 0f);
                frame.ShadowStrength = ClearWeather.StorybookShadow;
            }
            else
            {
                frame.SunRotation = Quaternion.AngleAxis(5f, Vector3.up) * frame.SunRotation;
                frame.ShadowStrength = Mathf.Min(ClearWeather.MaxShadow,
                    frame.ShadowStrength * ClearWeather.OtherShadowGain);
            }

            frame.SunColor = Color.Lerp(frame.SunColor, new Color(1f, 0.91f, 0.78f, frame.SunColor.a), ClearWeather.WarmSunMix);
            frame.Ambient = Color.Lerp(frame.Ambient, new Color(0.78f, 0.83f, 0.78f, frame.Ambient.a), ClearWeather.WarmAmbientMix);
            frame.SunIntensity *= storybook ? 1.025f : 1.015f;
            frame.Terminator *= ClearWeather.TerminatorGain;
            frame.Softness *= ClearWeather.SoftnessGain;
            frame.ContinuousDiffuse = Mathf.Max(frame.ContinuousDiffuse, storybook ? 0.055f : 0.025f);
            frame.CharacterFill = Mathf.Clamp01(frame.CharacterFill + (storybook ? 0.045f : 0.02f));
            frame.CrownRelight = Mathf.Max(frame.CrownRelight, storybook ? 0.24f : 0.08f);
            frame.SkyFill *= ClearWeather.FillGain;
            frame.GroundFill = storybook
                ? Vector3.Scale(frame.GroundFill, new Vector3(.95f, .97f, 1.04f))
                : frame.GroundFill * ClearWeather.FillGain;
            frame.Daylight = Vector3.Scale(frame.Daylight, new Vector3(1.025f, 1.012f, 0.99f));
            frame.Rim *= 1.025f;
            frame.HazeStart = Mathf.Lerp(frame.HazeStart, profile.hazeEnd, ClearWeather.HazeStartShift);
        }

        static void ApplyRain(ref HarborLightFrame frame)
        {
            // The incoming frame already contains the rain multipliers for sun, shadows
            // and clouds. Cap the shadows and leave the composed sun intensity intact.
            frame.ShadowStrength = Mathf.Min(RainWeather.MaxShadow, frame.ShadowStrength);
            frame.SunColor = Color.Lerp(frame.SunColor, new Color(0.78f, 0.86f, 0.96f, frame.SunColor.a), RainWeather.CoolMix);
            frame.Ambient = Color.Lerp(frame.Ambient, new Color(0.66f, 0.75f, 0.84f, frame.Ambient.a), RainWeather.AmbientMix);
            frame.Softness *= RainWeather.SoftnessGain;
            frame.CharacterFill = Mathf.Clamp01(frame.CharacterFill + 0.035f);
            frame.CrownRelight = Mathf.Max(frame.CrownRelight, RainWeather.CrownRelightFloor);
            frame.HazeAmount = Mathf.Clamp01(frame.HazeAmount * RainWeather.HazeGain);
            frame.SkyFill = Vector3.Lerp(frame.SkyFill, new Vector3(0.63f, 0.71f, 0.80f), 0.06f);
            frame.GroundFill = Vector3.Lerp(frame.GroundFill, new Vector3(0.54f, 0.61f, 0.66f), 0.05f);
            frame.Daylight = Vector3.Scale(frame.Daylight, new Vector3(0.99f, 1.0f, 1.025f));
        }
    }
}
