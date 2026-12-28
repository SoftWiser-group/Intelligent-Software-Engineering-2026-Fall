using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string FreshMilk = "fresh_milk";
        const string BerryMilk = "strawberry_milk";

        IEnumerator CheckPasture()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use the native pasture comparison resolution");
            var farm = game.State;
            var yard = game.World.DairyYards[0];
            var profile = yard.Profile;
            var memory = farm.Pasture(profile);
            if (HarborGame.Flag("-harbor-pasture-resume"))
            {
                var receipt = farm.shipping.LastReceipt;
                Need(farm.day == 32 && farm.coins == 49 && yard.IsBuilt && memory.built &&
                    farm.Item(FreshMilk).produce == 2 && farm.DishCount(BerryMilk) == 0 &&
                    yard.VisibleMilk == 0 && receipt != null && receipt.total == 35,
                    "Cold restart must keep the barn, two bottles and the settlement");
                Debug.Log("SPROUT_PASTURE_COLD_RESTART day=32 coins=49 milk=2 shipping=35 barn=true");
                yield break;
            }
            Need(farm.day == 28 && !farm.IsRainy && farm.Open && !yard.IsBuilt && !memory.built &&
                farm.Item(FreshMilk).produce == 0 && farm.Item("driftwood").produce == 2,
                "Use the old-save pasture fixture");
            ComparePastureRules(profile);

            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            game.SelectTool(GardenTool.Pick);
            game.SelectSceneLook("storybook", false);
            Vector3 access = yard.Access + Vector3.right * .65f;
            game.Warp(access + Vector3.right * 1.64f);
            yield return WalkToRanch(access);
            game.Player.rotation = Quaternion.LookRotation(Vector3.left);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Pasture &&
                game.ActivePasture == yard, "The pasture plot is reachable in the ordinary field");
            Need(!NamedButton("修好牧棚").interactable, "Building button must show the material shortage");
            game.BuildActivePasture();
            Need(farm.coins == 40 && farm.Item("riverstone").produce == 2 && !memory.built,
                "Trying before the last branch cannot spend any resources");
            yield return ClickVisible("Close");

            var site = Array.Find(WorkshopCatalog.Current.Sites, item => item.id == "meadow-drift");
            game.Warp(site.position + Vector3.back * .74f);
            game.Player.rotation = Quaternion.LookRotation(Vector3.forward);
            Need(game.Interact() && farm.Item("driftwood").produce == 3 && !farm.WorkshopFindAvailable(site),
                "The pasture shares the regular gathering inventory");
            OpenPasture(yard);
            yield return ClickVisible("修好牧棚");
            game.BuildActivePasture();
            Need(yard.IsBuilt && memory.built && farm.coins == 16 && farm.Item("driftwood").produce == 0 &&
                farm.Item("riverstone").produce == 0, "Building spends the exact resources once and places the cow");
            Need(!NamedButton("挤奶").interactable && !NamedButton("添干草"), "Daytime care and milk buttons");
            yield return ClickVisible("放去吃草");
            game.FeedActivePasture(profile.feeds[0]);
            Need(memory.lastCare == 28 && memory.pending == 1 && yard.VisibleMilk == 0 && farm.coins == 16,
                "Clear-day grazing is free with one bottle scheduled only once");
            yield return ClickVisible("Close");

            float previousWalk = yard.Walked;
            double deadline = Time.realtimeSinceStartupAsDouble + 6;
            while (yard.Walked - previousWalk < .37f && Time.realtimeSinceStartupAsDouble < deadline)
                yield return null;
            Need(yard.Walked - previousWalk >= .37f, "The cow did not walk between grass patches");
            var p = profile.position;
            yield return PropDetailPicture("Pasture-Clear", p + new Vector3(.54f, 0, .16f), .66f, 1.72f, offscreen: true, movePlayer: false);
            yield return SleepAndCheckMorning();

            Need(farm.day == 29 && farm.IsRainy && yard.VisibleMilk == 1 &&
                Vector3.Distance(yard.CowPosition, p + profile.shelter + Vector3.up*.066f) < .13f,
                "The fed cow is sheltered with one bottle ready at the rainy dawn");
            OpenPasture(yard);
            Need(!NamedButton("放去吃草"), "The wet pasture is closed in the care menu");
            yield return ClickVisible("添干草");
            game.FeedActivePasture(profile.feeds[1]);
            Need(farm.coins == 14 && memory.pending == 1 && yard.HayVisible, "Rain feed spends two coins and shows in the trough");
            yield return ClickVisible("挤奶");
            game.MilkActivePasture();
            Need(farm.Item(FreshMilk).produce == 1 && yard.VisibleMilk == 0, "The first bottle enters the regular basket once");
            yield return ClickVisible("Close");
            game.Reload();
            farm = game.State;
            memory = farm.Pasture(profile);
            Need(memory.lastCare == 29 && memory.pending == 1 && farm.coins == 14 && yard.HayVisible,
                "The paid rain feeding and next yield survive loading before bed");
            yield return PropDetailPicture("Pasture-Shelter", p + new Vector3(-.65f, 0, .31f), .74f, 1.35f,
                offscreen: true, movePlayer: false, viewDirection: new Vector3(1.02f, .43f, -1f));

            yield return SleepAndCheckMorning();
            Need(farm.day == 30 && !farm.IsRainy && memory.ready == 1 && yard.VisibleMilk == 1 && !yard.HayVisible,
                "Rain feed pays out the next morning, the trough clears");
            OpenPasture(yard);
            yield return ClickVisible("喂小萝卜");
            Need(farm.Item("radish").produce == 2 && memory.pending == 2 && farm.coins == 14,
                "The bonus feed spends one radish and schedules two bottles");
            yield return ClickVisible("Close");
            yield return SleepAndCheckMorning();
            Need(farm.day == 31 && memory.ready == 3 && yard.VisibleMilk == 3,
                "The earlier bottle and the bonus yield both stay in the shelf");

            Kitchen();
            yield return ClickVisible("烹饪草莓鲜奶");
            Need(farm.DishCount(BerryMilk) == 1 && farm.Item(FreshMilk).produce == 0 &&
                farm.Item("strawberry").produce == 0, "The new recipe consumes one bottle and two berries");
            game.Hud.Close();
            OpenPasture(yard);
            Need(!NamedButton("放去吃草") && !NamedButton("添干草") && !NamedButton("喂小萝卜"),
                "Care is unavailable while the milk shelf is full");
            yield return ClickVisible("挤奶");
            Need(farm.Item(FreshMilk).produce == 3 && memory.ready == 0 && yard.VisibleMilk == 0,
                "Collecting a full shelf moves each bottle to the basket");
            yield return ClickVisible("Close");
            game.Warp(game.World.Shipping + Vector3.back * .94f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Shipping, "Open the regular shipping box");
            yield return ClickVisible("放入鲜奶");
            yield return ClickVisible("放入草莓鲜奶");
            Need(farm.shipping.Value == 35, "Regular shipping values the dairy goods");
            yield return ClickVisible("Close");
            yield return SleepAndCheckMorning();
            Need(farm.day == 32 && farm.coins == 49 && yard.VisibleMilk == 0 &&
                farm.Item(FreshMilk).produce == 2 && farm.DishCount(BerryMilk) == 0 && farm.shipping.LastReceipt.total == 35,
                "Both consignments settle once and a missed care day adds no milk");

            string mode = HarborGame.Arg("-harbor-pasture-care") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_PASTURE_ROUTE mode={mode} repair=24 graze=1 hay=1 radish=2 stock=2 shipping=35 reloaded=true capacity=true");
        }

        void OpenPasture(HarborPasture yard)
        {
            game.Warp(yard.Access + Vector3.right * .65f);
            game.Player.rotation = Quaternion.LookRotation(Vector3.left);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Pasture && game.ActivePasture == yard,
                "The pasture field interaction did not reopen");
        }

        static void ComparePastureRules(PastureProfile pen)
        {
            int cases = 0, proper = 0;
            foreach (bool built in new[] { false, true })
            foreach (bool cared in new[] { false, true })
            foreach (bool rain in new[] { false, true })
            foreach (int coins in new[] { 0, 2 })
            foreach (int stock in new[] { 0, 1 })
            for (int space = 0; space <= 3; space++)
            foreach (var feed in pen.feeds)
            {
                var input = new PastureCareInput(built,cared,rain,coins,stock,space);
                var vibe = VibePastureCare.Plan(input,feed);
                var spec = SpecPastureCare.Plan(input,feed);
                bool expect = built && !cared && (feed.weather == PastureWeather.Any ||
                        feed.weather == (rain ? PastureWeather.Rain : PastureWeather.Clear)) &&
                    coins >= feed.coins && stock >= feed.count && space >= feed.bottles;
                Need(vibe.Available == expect && spec.Available == expect &&
                    (!expect || (vibe.Coins == feed.coins && spec.Coins == feed.coins &&
                                vibe.Stock == feed.count && spec.Stock == feed.count &&
                                vibe.Bottles == feed.bottles && spec.Bottles == feed.bottles)),
                    $"Configured care mismatch in {feed.id} / weather {rain} / space {space}");
                cases++;
                if (expect) proper++;
            }

            var malformed = new PastureFeed[]
            {
                null, new() { bottles = 0 }, new() { bottles = 1, coins = -1 },
                new() { bottles = 1, count = -1, ingredient = "radish" },
                new() { bottles = 1, weather = (PastureWeather)99 }, new() { bottles = 1, count = 1 }
            };
            int vibeAccepted = 0, specAccepted = 0;
            var ready = new PastureCareInput(true,false,false,2,1,3);
            foreach (var feed in malformed)
            {
                if (VibePastureCare.Plan(ready,feed).Available) vibeAccepted++;
                if (SpecPastureCare.Plan(ready,feed).Available) specAccepted++;
            }
            Need(specAccepted == 0, "The detailed pasture rules accepted malformed feed data");
            Debug.Log($"SPROUT_PASTURE_MATRIX cases={cases} allowed={proper} malformed={malformed.Length} vibeAccepted={vibeAccepted} specAccepted={specAccepted}");
        }
    }
}
