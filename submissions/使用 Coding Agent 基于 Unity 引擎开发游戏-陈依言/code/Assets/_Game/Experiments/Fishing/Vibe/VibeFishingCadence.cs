namespace SproutHarbor
{
    internal static class VibeFishingCadence
    {
        internal static FishingCadence Create(int seed, bool raining, float difficulty)
        {
            var random = new System.Random(seed);
            float tension = System.Math.Clamp(difficulty, 0, 1);
            var nibbles = raining ? new[] { 1.15f, 2.25f, 3.35f } : new[] { 1.45f, 2.75f };
            for (int i = 0; i < nibbles.Length; i++)
                nibbles[i] += (float)(random.NextDouble() * .28 - .14);

            float biteAt = (raining ? 4.1f : 4.8f) + (float)random.NextDouble() * 1.2f - tension * .45f;
            float reelWindow = 1.15f - tension * .25f;
            return new FishingCadence(nibbles, biteAt, reelWindow);
        }
    }
}
