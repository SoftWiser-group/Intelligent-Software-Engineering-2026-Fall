using System;
using UnityEngine;

namespace SproutHarbor
{
    public static class FarmCalendar
    {
        const int DaysPerSeason = 28;
        internal const int FirstDayOfWinter = 3 * DaysPerSeason + 1;
        internal const string SeasonNames = "春夏秋冬";
        static Season[] seasons;

        [Serializable]
        sealed class Catalog
        {
            public Season[] seasons = null;
        }

        [Serializable]
        sealed class Season
        {
            public string name = null, flowerPhase = null;
            public int[] rainyDays = null;
            public Vector3 foliageGain, meadowGain;
            public float frost, snow;
            [NonSerialized] public uint rainMask;
            [NonSerialized] public string rainLabel;
        }

        public readonly struct Date
        {
            public int Year { get; }
            public int Index { get; }
            public int Day { get; }

            internal Date(int absoluteDay)
            {
                int elapsed = absoluteDay - 1;
                int seasonNumber = elapsed / DaysPerSeason;
                Year = seasonNumber / SeasonNames.Length + 1;
                Index = seasonNumber % SeasonNames.Length;
                Day = elapsed % DaysPerSeason + 1;
            }

            public bool Rain => (seasons[Index].rainMask & (1u << (Day - 1))) != 0;
            public string WeatherLabel => Rain ? seasons[Index].rainLabel : "晴天";
            public string Label => Year == 1
                ? $"{seasons[Index].name}日 {Day:00}"
                : $"{Year}年 {seasons[Index].name}日 {Day:00}";
            public Vector3 FoliageGain => seasons[Index].foliageGain;
            public Vector3 MeadowGain => seasons[Index].meadowGain;
            public float Frost => seasons[Index].frost;
            internal float Snow => seasons[Index].snow;
            internal string FlowerPhase => seasons[Index].flowerPhase;
        }

        public static Date On(int absoluteDay)
        {
            seasons ??= ReadSeasons();
            return new Date(Math.Max(1, absoluteDay));
        }

        public static Date Tomorrow(int absoluteDay)
        {
            int today = Math.Max(1, absoluteDay);
            return On(today == int.MaxValue ? today : today + 1);
        }

        static Season[] ReadSeasons()
        {
            var asset = Resources.Load<TextAsset>("SeasonCatalog");
            var catalog = asset ? JsonUtility.FromJson<Catalog>(asset.text) : null;
            if (catalog?.seasons == null || catalog.seasons.Length != SeasonNames.Length)
                throw new InvalidOperationException("SeasonCatalog requires four ordered seasons.");

            for (int i = 0; i < catalog.seasons.Length; i++)
            {
                var season = catalog.seasons[i];
                if (season?.name == null || season.name.Length != 1 || season.name[0] != SeasonNames[i])
                    throw new InvalidOperationException($"SeasonCatalog entry {i} must be {SeasonNames[i]}.");
                if (string.IsNullOrWhiteSpace(season.flowerPhase))
                    throw new InvalidOperationException($"Season {season.name} requires a flower phase");
                if (!ValidGain(season.foliageGain) || !ValidGain(season.meadowGain) ||
                    !(season.frost >= 0 && season.frost <= 1))
                    throw new InvalidOperationException($"Invalid landscape values for {season.name}.");
                if (season.rainyDays == null || season.rainyDays.Length == 0 || season.rainyDays.Length >= DaysPerSeason)
                    throw new InvalidOperationException($"Season {season.name} requires both rain and sun.");

                foreach (int day in season.rainyDays)
                {
                    if (day < 1 || day > DaysPerSeason)
                        throw new InvalidOperationException($"Invalid rain date {season.name} {day}.");
                    uint bit = 1u << (day - 1);
                    if ((season.rainMask & bit) != 0)
                        throw new InvalidOperationException($"Duplicate rain date {season.name} {day}.");
                    season.rainMask |= bit;
                }
                season.rainLabel = season.name + "雨";
            }
            return catalog.seasons;
        }

        static bool ValidGain(Vector3 gain) =>
            gain.x > 0 && float.IsFinite(gain.x) && gain.y > 0 && float.IsFinite(gain.y) &&
            gain.z > 0 && float.IsFinite(gain.z);
    }
}
