using UnityEngine;

namespace SproutHarbor
{
    internal enum FishingMode { Spec, Vibe }
    internal enum FishingPhase { Casting, Waiting, Bite, Reeling }

    internal readonly struct FishingCadence
    {
        internal readonly float[] Nibbles;
        internal readonly float BiteAt, ReelWindow;

        internal FishingCadence(float[] nibbles, float biteAt, float reelWindow)
        {
            Nibbles = nibbles;
            BiteAt = biteAt;
            ReelWindow = reelWindow;
        }
    }

    internal sealed class FishingCast
    {
        internal const float FlightStart = .23f, CastSeconds = .64f, ReelSeconds = 1.16f;

        internal readonly FishingSpot Spot;
        internal readonly FishingSpecies Fish;
        internal readonly FishingCadence Cadence;
        internal readonly int Day;
        float age, reel = -1;

        internal FishingCast(FishingSpot spot, FishingSpecies fish, FishingCadence cadence, int day)
        {
            Spot = spot;
            Fish = fish;
            Cadence = cadence;
            Day = day;
        }

        internal float WaterAge => age - CastSeconds;
        internal float BiteAge => WaterAge - Cadence.BiteAt;
        internal float CastProgress => Mathf.Clamp01(age / CastSeconds);
        internal float Flight => Mathf.InverseLerp(FlightStart, CastSeconds, age);
        internal float ReelProgress => Mathf.Clamp01(reel / ReelSeconds);
        internal bool Overdue => reel < 0 && BiteAge >= Cadence.ReelWindow;
        internal bool Completed => reel >= ReelSeconds;
        internal FishingPhase Phase => reel >= 0 ? FishingPhase.Reeling
            : WaterAge < 0 ? FishingPhase.Casting : BiteAge >= 0 ? FishingPhase.Bite : FishingPhase.Waiting;

        internal float LatestTapAge
        {
            get
            {
                var taps = Cadence.Nibbles;
                for (int i = taps.Length - 1; i >= 0; i--)
                    if (WaterAge >= taps[i]) return WaterAge - taps[i];
                return float.PositiveInfinity;
            }
        }

        internal void Advance(float dt)
        {
            if (reel >= 0) reel += dt;
            else age += dt;
        }

        internal void StartReel() => reel = 0;
    }
}
