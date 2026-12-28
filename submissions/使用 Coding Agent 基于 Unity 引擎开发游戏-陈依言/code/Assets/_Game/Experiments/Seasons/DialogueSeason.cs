using System;

namespace SproutHarbor.Experiments
{
    /// <summary>The date and market offer for a saved FarmState.day (day 1 is the first of spring).</summary>
    public readonly struct DialogueSeason
    {
        public enum SeasonKind { Spring, Summer, Autumn, Winter }

        public const int DaysPerSeason = 28;
        static readonly (SeasonKind season, string name, string produceId)[] MarketCalendar =
        {
            (SeasonKind.Spring, "春", "radish"),
            (SeasonKind.Summer, "夏", "strawberry"),
            (SeasonKind.Autumn, "秋", "pumpkin"),
            (SeasonKind.Winter, "冬", "mandarin")
        };

        readonly int elapsedDays;

        DialogueSeason(int day) => elapsedDays = day - 1;

        public static DialogueSeason ForDay(int day)
        {
            if (day < 1) throw new ArgumentOutOfRangeException(nameof(day), "Farm days start at one.");
            return new DialogueSeason(day);
        }

        int SeasonIndex => elapsedDays / DaysPerSeason % MarketCalendar.Length;
        public int Year => elapsedDays / DaysPerSeason / MarketCalendar.Length + 1;
        public SeasonKind Season => MarketCalendar[SeasonIndex].season;
        public string SeasonName => MarketCalendar[SeasonIndex].name;
        public int DayOfSeason => elapsedDays % DaysPerSeason + 1;

        /// <summary>Days left after today. Zero means the market offer changes overnight.</summary>
        public int DaysRemaining => DaysPerSeason - DayOfSeason;
        public string FeaturedProduceId => MarketCalendar[SeasonIndex].produceId;

        /// <summary>Unit price on this date. The featured fresh crop earns 25% more, rounded to the nearest coin.</summary>
        public int SalePrice(string itemId, int basePrice)
        {
            if (basePrice < 0) throw new ArgumentOutOfRangeException(nameof(basePrice));
            if (!string.Equals(itemId, FeaturedProduceId, StringComparison.Ordinal)) return basePrice;

            long price = (basePrice * 5L + 2) / 4;
            return (int)Math.Min(price, int.MaxValue);
        }
    }
}
