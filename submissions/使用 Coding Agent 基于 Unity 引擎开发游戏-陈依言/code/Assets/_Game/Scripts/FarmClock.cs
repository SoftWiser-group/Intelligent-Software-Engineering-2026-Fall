using UnityEngine;

namespace SproutHarbor
{
    internal static class FarmClock
    {
        internal const int Dawn = 7 * 60;
        internal const int Bedtime = 26 * 60;
        internal const int DayLength = Bedtime - Dawn;
        internal const float SecondsPerHour = 24f;
        internal const float MinutesPerSecond = 60f / SecondsPerHour;

        internal static float Clamp(float elapsed) =>
            float.IsFinite(elapsed) ? Mathf.Clamp(elapsed, 0, DayLength) : 0;

        internal static int DisplayMinute(float elapsed) =>
            ((Dawn + Mathf.FloorToInt(Clamp(elapsed))) / 10 * 10) % (24 * 60);
    }
}
