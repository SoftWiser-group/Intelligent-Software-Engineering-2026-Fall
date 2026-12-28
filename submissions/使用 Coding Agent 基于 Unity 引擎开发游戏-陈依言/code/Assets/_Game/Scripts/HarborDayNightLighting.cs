using UnityEngine;

namespace SproutHarbor
{
    internal static class HarborDayNightLighting
    {
        static readonly Color SunsetSky = new(.76f, .48f, .40f);
        static readonly Color ClearNightSky = new(.14f, .19f, .31f);
        static readonly Color RainNightSky = new(.20f, .25f, .34f);

        internal static float Apply(float minute, bool raining, ref HarborLightFrame frame, ref Color sky,
                                    ref Vector3 deep, ref Vector3 shore, ref Vector3 glint)
        {
            float hour = minute / 60f;
            float arc = Mathf.Clamp01((hour - 6f) / 13f);
            float altitude = Mathf.Sin(Mathf.PI * arc);
            float night = NightWeight(minute);
            float dawn = 1f - Ease(7f, 9.5f, hour);
            float dusk = Ease(16.1f, 18.55f, hour) * (1f - night);
            float warmth = Mathf.Max(dawn * .62f, dusk) * (raining ? .58f : 1f);

            var atNoon = frame.SunRotation.eulerAngles;
            var sun = Quaternion.Euler(Mathf.Lerp(10f, atNoon.x, altitude), atNoon.y + (arc - .5f) * 118f, 0);
            float moonArc = Ease(19f, 26f, hour);
            var moon = Quaternion.Euler(Mathf.Lerp(33f, 49f, moonArc), atNoon.y + 108f + 43f * moonArc, 0);
            frame.SunRotation = Quaternion.Slerp(sun, moon, night);
            frame.SunIntensity *= Mathf.Lerp(.65f, 1f, altitude) * Mathf.Lerp(1f, .22f, night);
            frame.ShadowStrength *= Mathf.Lerp(1f, .19f, night);
            frame.CloudShadow *= 1f - night;
            frame.CrownRelight = Mathf.Lerp(frame.CrownRelight, 1f, night);

            frame.SunColor = Color.Lerp(frame.SunColor, new Color(1f, .69f, .44f), warmth * .73f);
            frame.SunColor = Color.Lerp(frame.SunColor, new Color(.53f, .66f, .94f), night);
            frame.Ambient = Color.Lerp(frame.Ambient, new Color(.31f, .39f, .61f), night);
            frame.SkyFill = Vector3.Scale(frame.SkyFill, Vector3.Lerp(Vector3.one, new Vector3(.34f, .47f, .62f), night));
            frame.GroundFill = Vector3.Scale(frame.GroundFill, Vector3.Lerp(Vector3.one, new Vector3(.31f, .43f, .61f), night));
            frame.Daylight = Vector3.Scale(frame.Daylight, Vector3.Lerp(Vector3.one,
                new Vector3(1.02f, .71f, .54f), warmth * .84f));
            frame.Daylight = Vector3.Lerp(frame.Daylight, new Vector3(.22f, .32f, .51f), night);
            frame.Rim *= Mathf.Lerp(1f, .41f, night);
            frame.CharacterFill *= Mathf.Lerp(1f, .66f, night);
            frame.Terminator += .08f * night;
            frame.Softness = Mathf.Lerp(frame.Softness, Mathf.Max(.10f, frame.Softness), night);
            frame.HazeAmount = Mathf.Lerp(frame.HazeAmount, raining ? .42f : .23f, night);

            sky = Color.Lerp(sky, SunsetSky, warmth * .68f);
            sky = Color.Lerp(sky, raining ? RainNightSky : ClearNightSky, .88f * night);
            deep = Vector3.Lerp(deep, new Vector3(.095f, .18f, .27f), night);
            shore = Vector3.Lerp(shore, new Vector3(.15f, .29f, .37f), night);
            glint *= Mathf.Lerp(1f, .34f, night);
            return night;
        }

        internal static float NightWeight(float minute) => Ease(18.4f, 20.1f, minute / 60f);

        static float Ease(float start, float end, float value) =>
            Mathf.SmoothStep(0, 1, Mathf.InverseLerp(start, end, value));
    }
}
