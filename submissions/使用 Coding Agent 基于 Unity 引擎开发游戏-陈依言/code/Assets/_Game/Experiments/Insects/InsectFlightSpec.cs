using UnityEngine;

namespace SproutHarbor
{
    internal static class InsectFlightSpec
    {
        private const double CycleSeconds = 8.5;
        private const double RestSeconds = 1.25;
        private const double FlightSeconds = CycleSeconds - RestSeconds;
        private const double FullTurn = 2.0 * System.Math.PI;

        internal static Vector3 Offset(float seconds, float phase, float radius, float lift)
        {
            double heading = phase % FullTurn;
            double cycleTime = (seconds % CycleSeconds + heading / FullTurn * CycleSeconds) % CycleSeconds;
            if (cycleTime < 0.0)
                cycleTime += CycleSeconds;

            // The insect stays at the perch throughout this interval.
            if (cycleTime <= RestSeconds)
                return Vector3.zero;

            double flightTime = (cycleTime - RestSeconds) / FlightSeconds;
            double progress = flightTime * flightTime * (3.0 - 2.0 * flightTime);
            double envelope = System.Math.Sin(System.Math.PI * progress);
            envelope *= envelope;
            double angle = heading + FullTurn * progress;

            // The horizontal direction is unit length and the shared envelope stays in [0, 1].
            // The envelope and its derivative vanish at both ends, joining the perch smoothly.
            return new Vector3(
                (float)(radius * envelope * System.Math.Cos(angle)),
                (float)(lift * envelope),
                (float)(radius * envelope * System.Math.Sin(angle)));
        }
    }
}
