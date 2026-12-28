using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        void PastureSheet()
        {
            var yard = game.ActivePasture;
            if (yard == null) { Close(); return; }
            var profile = yard.Profile;
            var farm = game.State;
            var memory = farm.Pasture(profile);
            const float width = 446;
            const float inner = width - 40;
            var sheet = BeginSheet(ScreenPanel.Pasture, memory.built ? profile.name : "西南牧棚", "dairy_cow", width);
            var items = List(sheet, width, out var viewport);
            float y = 0;
            if (memory.built)
            {
                string status = memory.lastCare == farm.day ? $"已照料 · 明早 {memory.pending} 瓶"
                    : memory.ready >= profile.milkCapacity ? "先收下鲜奶"
                    : farm.IsRainy ? "雨天 · 在棚里" : "晴天 · 可以放牧";
                TextAt(items, status, 4, 0, inner-8, 33, 18, Subtle, true);
                y = 41;
                int milk = farm.PastureMilkAvailable(profile);
                var collect = Top(items, "挤奶", 0, y, inner, 54);
                Surface(collect, milk > 0 ? Marigold : Quiet);
                Icon(collect, profile.product.id, 14, 8, 37);
                TextAt(collect, "挤奶", 58, 0, 160, 54, 20, Ink, true);
                TextAt(collect, $"{memory.ready} 瓶", inner-100, 0, 80, 54, 18, Subtle, true, TextAnchor.MiddleRight);
                Bind(collect, game.MilkActivePasture, milk > 0);
                y += 64;

                if (memory.lastCare != farm.day && memory.ready < profile.milkCapacity)
                foreach (var feed in profile.feeds)
                {
                    if (feed.weather == PastureWeather.Clear && farm.IsRainy ||
                        feed.weather == PastureWeather.Rain && !farm.IsRainy) continue;
                    var plan = game.PastureCare(feed);
                    var choice = Top(items, feed.label, 0, y, inner, 50);
                    Surface(choice, plan.Available ? Biscuit : Quiet);
                    TextAt(choice, feed.label, 14, 0, 172, 50, 19, Ink, true);
                    string cost = feed.coins > 0 ? $"{feed.coins} 枚" : feed.count > 0
                        ? $"{farm.ProductDefinition(feed.ingredient).name} ×{feed.count}" : "";
                    TextAt(choice, cost, 164, 0, 112, 50, 16, Subtle, false, TextAnchor.MiddleRight);
                    TextAt(choice, $"明早 {feed.bottles} 瓶", inner-103, 0, 87, 50, 16,
                        plan.Available ? Clay : Subtle, true, TextAnchor.MiddleRight);
                    Bind(choice, () => game.FeedActivePasture(feed), plan.Available);
                    y += 58;
                }
            }
            else
            {
                if (!farm.Open)
                {
                    TextAt(items, "早市开张后可以修牧棚", 4, 0, inner-8, 36, 19, Ink);
                    y += 44;
                }
                foreach (var need in profile.repairs)
                {
                    var row = Top(items, need.id, 0, y, inner, 42);
                    Surface(row, Biscuit);
                    Icon(row, need.id, 10, 4, 34);
                    TextAt(row, farm.ProductDefinition(need.id).name, 55, 0, 160, 42, 18, Ink, true);
                    int have = farm.Item(need.id).produce;
                    TextAt(row, $"{have} / {need.count}", inner-108, 0, 92, 42, 18,
                        have >= need.count ? Ink : Clay, true, TextAnchor.MiddleRight);
                    y += 47;
                }

                Button(items, "修好牧棚", $"修好牧棚 · {profile.repairCoins} 枚", 0, y+4, inner, 44,
                    game.BuildActivePasture, farm.CanRepairPasture(profile), true);
                y += 54;
            }
            FinishSheet(sheet, viewport, items, width, y);
        }
    }
}
