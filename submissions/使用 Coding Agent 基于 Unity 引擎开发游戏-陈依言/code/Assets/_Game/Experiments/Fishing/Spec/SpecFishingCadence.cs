using System;

namespace SproutHarbor
{
    internal static class SpecFishingCadence
    {
        internal static FishingCadence Create(int seed, bool raining, float difficulty)
        {
            var random = new StableRandom(seed);
            difficulty = Math.Clamp(difficulty, 0, 1);

            float biteAt = 1.8f + random.NextFloat() * 2.1f;
            int count = 1 + random.NextInt(3);

            const float firstTapMinimum = .60f;
            const float tapSpacing = .32f;
            const float biteSeparation = .44f;
            float slack = biteAt - biteSeparation - firstTapMinimum - tapSpacing * (count - 1);
            var weights = new float[count + 1];
            float weightTotal = 0;
            for (int i = 0; i < weights.Length; i++)
            {
                weights[i] = .1f + random.NextFloat();
                weightTotal += weights[i];
            }

            // Distribute the time beyond the minimum gaps, including a reserve before the bite.
            var nibbles = new float[count];
            float time = firstTapMinimum + slack * weights[0] / weightTotal;
            for (int i = 0; i < count; i++)
            {
                nibbles[i] = time;
                if (i + 1 < count)
                    time += tapSpacing + slack * weights[i + 1] / weightTotal;
            }

            float reelWindow = 1.36f - .44f * difficulty;
            if (raining) reelWindow = Math.Min(1.36f, reelWindow + .12f);
            return new FishingCadence(nibbles, biteAt, reelWindow);
        }

        struct StableRandom
        {
            uint state;

            internal StableRandom(int seed)
            {
                state = unchecked((uint)seed);
                if (state == 0) state = 0x9E3779B9u;
            }

            uint NextUInt()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return state;
            }

            internal float NextFloat() => (NextUInt() >> 8) * (1f / 16777216f);
            internal int NextInt(int maximum) => (int)(NextUInt() % (uint)maximum);
        }
    }
}
