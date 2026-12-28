namespace SproutHarbor
{
    internal static class SpecPastureCare
    {
        internal static PastureCarePlan Plan(PastureCareInput input, PastureFeed feed)
        {
            if (!input.Built || input.Cared || feed == null)
                return default;

            bool weatherMatches = feed.weather switch
            {
                PastureWeather.Any => true,
                PastureWeather.Clear => !input.Rainy,
                PastureWeather.Rain => input.Rainy,
                _ => false
            };

            if (!weatherMatches || feed.coins < 0 || feed.count < 0 || feed.bottles < 1)
                return default;

            if (feed.count > 0 && string.IsNullOrWhiteSpace(feed.ingredient))
                return default;

            if (input.Coins < feed.coins || input.Stock < feed.count || input.Space < feed.bottles)
                return default;

            return new PastureCarePlan(feed.coins, feed.count, feed.bottles);
        }
    }
}
