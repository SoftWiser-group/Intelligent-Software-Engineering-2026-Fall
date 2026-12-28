using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    internal sealed class FishingSpecies : FarmProduct
    {
        public float difficulty;
        public bool rainOnly;
        public int fromHour, untilHour;

        internal bool Available(bool rain, float minute)
        {
            if (rainOnly && !rain) return false;
            int hour = Mathf.FloorToInt(minute / 60f) % 24;
            if (fromHour == untilHour) return true;
            return fromHour < untilHour ? hour >= fromHour && hour < untilHour
                : hour >= fromHour || hour < untilHour;
        }
    }

    [Serializable]
    internal sealed class FishingSpot
    {
        [Serializable]
        internal sealed class Entry
        {
            public string fish;
            public int weight;
            [NonSerialized] internal FishingSpecies species;
        }

        public string id;
        public Vector2 stand, cast;
        public float radius;
        public Entry[] pool;
        [NonSerialized] internal int ordinal;

        internal Vector3 StandingPoint => new(stand.x, 0, stand.y);
        internal Vector3 FloatPoint(float waterHeight) => new(cast.x, waterHeight, cast.y);

        internal FishingSpecies Choose(FarmState state, int seed)
        {
            bool rain = state.IsRainy;
            float minute = FarmClock.Dawn + state.minutesSinceDawn;
            bool InPool(Entry entry) => entry.species.Available(rain, minute) &&
                state.Item(entry.fish).produce < FarmState.StackLimit;

            int total = 0;
            foreach (var entry in pool)
                if (InPool(entry)) total += entry.weight;
            if (total == 0) return null;

            int roll = new System.Random(seed).Next(total);
            foreach (var entry in pool)
            {
                if (!InPool(entry)) continue;
                roll -= entry.weight;
                if (roll < 0) return entry.species;
            }
            return null;
        }
    }

    [Serializable]
    internal sealed class FishingCatalog
    {
        public int dailyLimit;
        public FishingSpecies[] species;
        public FishingSpot[] spots;

        static FishingCatalog current;
        internal static FishingCatalog Current => current ??= Load();

        static FishingCatalog Load()
        {
            var asset = Resources.Load<TextAsset>("FishingCatalog");
            var data = asset ? JsonUtility.FromJson<FishingCatalog>(asset.text) : null;
            if (data?.species?.Length is null or 0 || data.spots?.Length is null or 0 || data.dailyLimit <= 0)
                throw new InvalidOperationException("The fishing catalog needs species, shore spots and a daily limit.");

            var fish = new Dictionary<string, FishingSpecies>(StringComparer.Ordinal);
            foreach (var entry in data.species)
            {
                if (entry == null || string.IsNullOrWhiteSpace(entry.id) || string.IsNullOrWhiteSpace(entry.name)
                    || string.IsNullOrWhiteSpace(entry.produceModel) || entry.sell <= 0
                    || !float.IsFinite(entry.difficulty) || entry.difficulty < 0 || entry.difficulty > 1
                    || (uint)entry.fromHour >= 24 || (uint)entry.untilHour >= 24 || !fish.TryAdd(entry.id, entry))
                    throw new InvalidOperationException("Invalid or duplicate fish: " + entry?.id);
            }

            var spotIds = new HashSet<string>(StringComparer.Ordinal);
            for (int i = 0; i < data.spots.Length; i++)
            {
                var spot = data.spots[i];
                if (spot == null || string.IsNullOrWhiteSpace(spot.id) || !spotIds.Add(spot.id)
                    || !float.IsFinite(spot.radius) || spot.radius <= 0 || spot.pool?.Length is null or 0
                    || !float.IsFinite(spot.stand.x) || !float.IsFinite(spot.stand.y)
                    || !float.IsFinite(spot.cast.x) || !float.IsFinite(spot.cast.y)
                    || Vector2.Distance(spot.stand, spot.cast) <= spot.radius)
                    throw new InvalidOperationException("Invalid river fishing spot: " + spot?.id);
                spot.ordinal = i + 1;
                foreach (var entry in spot.pool)
                {
                    if (entry == null || string.IsNullOrEmpty(entry.fish) || entry.weight is < 1 or > 1000
                        || !fish.TryGetValue(entry.fish, out entry.species))
                        throw new InvalidOperationException("Invalid fish population at " + spot.id);
                }
            }
            return data;
        }

        internal FishingSpecies FindSpecies(string id) => Array.Find(species, fish => fish.id == id);

        internal FishingSpot Near(Vector3 position)
        {
            FishingSpot nearest = null;
            float best = float.PositiveInfinity;
            var point = new Vector2(position.x, position.z);
            foreach (var spot in spots)
            {
                float distance = (point - spot.stand).sqrMagnitude;
                if (distance > spot.radius * spot.radius || distance >= best) continue;
                best = distance;
                nearest = spot;
            }
            return nearest;
        }
    }

    public sealed partial class FarmState
    {
        [SerializeField] int fishingDay, fishCaught;

        internal int FishCaughtToday => fishingDay == day ? fishCaught : 0;
        internal bool RiverResting => FishCaughtToday >= FishingCatalog.Current.dailyLimit;

        void BindFishing()
        {
            if (fishingDay != day) { fishingDay = 0; fishCaught = 0; }
            fishCaught = Mathf.Clamp(fishCaught, 0, FishingCatalog.Current.dailyLimit);
        }

        internal bool LandFish(FishingSpecies fish)
        {
            var stock = fish == null ? null : Item(fish.id);
            if (stock == null || stock.produce >= StackLimit || RiverResting) return false;
            fishCaught = FishCaughtToday + 1;
            fishingDay = day;
            stock.produce++;
            RememberFish(fish.id);
            return true;
        }
    }
}
