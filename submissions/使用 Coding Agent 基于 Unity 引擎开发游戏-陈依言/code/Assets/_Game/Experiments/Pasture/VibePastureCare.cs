namespace SproutHarbor
{
    internal static class VibePastureCare
    {
        internal static PastureCarePlan Plan(PastureCareInput input, PastureFeed feed)
        {
            if (!input.Built || input.Cared || feed == null)
                return default;

            var weatherMatches = feed.weather switch
            {
                PastureWeather.Any => true,
                PastureWeather.Clear => !input.Rainy,
                PastureWeather.Rain => input.Rainy,
                _ => false
            };

            if (!weatherMatches || feed.coins < 0 || feed.count < 0 || feed.bottles <= 0)
                return default;

            if (input.Coins < feed.coins || input.Stock < feed.count || input.Space < feed.bottles)
                return default;

            return new PastureCarePlan(feed.coins, feed.count, feed.bottles);
        }
    }
}
