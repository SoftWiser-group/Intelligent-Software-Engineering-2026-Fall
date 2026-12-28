using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        IEnumerator RunFishingStudy()
        {
            PrepareStudy();
            var catalog = FishingCatalog.Current;
            var shore = catalog.spots[0];
            var ordinary = catalog.species[0];
            var reed = ordinary.id;
            ValidateFishingCadences(catalog);
            var rainFish = Array.Find(catalog.species, fish => fish.rainOnly);
            var nightFish = Array.Find(catalog.species, fish => fish.fromHour > fish.untilHour);
            CheckFishingConditions(rainFish, nightFish);

            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
            game.World.MeadowGrass.Select(MeadowGrassMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            Weather(false);
            ShowFishingTime(12.5f);
            game.World.SetZoom(3.4f);

            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            Require(module, "Fishing needs the regular pointer input module.");
            var cursor = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = cursor;
            game.SetShowcaseControl(cursor);
            game.enabled = true;
            Time.timeScale = 1f;
            game.Warp(shore.StandingPoint);
            yield return null;

            var belt = GameObject.Find("Tool pockets");
            var button = belt.transform.Find("钓竿").GetComponent<RectTransform>();
            yield return FishingClick(cursor, RectCenter(button));
            Require(game.Tool == GardenTool.Fish && game.ActiveCast == null, "Rod pocket missed or cast through the toolbar.");
            yield return new WaitForSecondsRealtime(.65f);
            Time.timeScale = 0;
            var water = shore.FloatPoint(game.World.Bank.WaterHeight);
            var waterScreen = (Vector2)eye.WorldToScreenPoint(water);
            Require(eye.pixelRect.Contains(waterScreen), "The playable camera loses the float.");
            Require((Vector2)eye.WorldToScreenPoint(shore.StandingPoint) != waterScreen, "The cast point overlaps the shore.");

            foreach (var method in new[] { FishingMode.Spec, FishingMode.Vibe })
            {
                game.FishingMethod = method;
                int before = game.State.FishCaughtToday;
                int stock = game.State.Item(reed).produce;
                string title = method.ToString().ToLowerInvariant();

                yield return FishingClick(cursor, waterScreen);
                var cast = game.ActiveCast;
                Require(cast != null && cast.Phase == FishingPhase.Casting, "The water click did not cast.");
                game.TickFishing(FishingCast.CastSeconds + cast.Cadence.Nibbles[0] + .055f);
                Require(cast.Phase == FishingPhase.Waiting && game.FishingView.ShowingFloat, "A nibble became a real bite.");
                if (method == FishingMode.Spec)
                {
                    yield return null;
                    yield return new WaitForEndOfFrame();
                    FishingStill("light-tap");
                }
                Require(game.Interact() && game.ActiveCast == null && game.State.FishCaughtToday == before,
                    "An early reel paid out or stayed active.");

                Require(game.Interact() && game.ActiveCast != null, "The interact action cannot recast.");
                cast = game.ActiveCast;
                game.TickFishing(FishingCast.CastSeconds + cast.Cadence.BiteAt + cast.Cadence.ReelWindow + .02f);
                Require(game.ActiveCast == null && game.State.Item(reed).produce == stock, "A missed bite changed inventory.");

                yield return FishingClick(cursor, waterScreen);
                cast = game.ActiveCast;
                Require(cast != null, "The fishing spot stopped accepting casts.");
                game.TickFishing(.41f);
                if (method == FishingMode.Spec)
                {
                    yield return new WaitForEndOfFrame();
                    FishingStill("cast");
                }
                game.TickFishing(FishingCast.CastSeconds + cast.Cadence.BiteAt + .25f - .41f);
                Require(cast.Phase == FishingPhase.Bite && game.FishingView.FloatPosition.y < water.y - .19f,
                    "The real bite did not submerge the float.");
                yield return new WaitForEndOfFrame();
                FishingStill(title + "-bite");

                yield return FishingClick(cursor, waterScreen);
                Require(game.ActiveCast == cast && cast.Phase == FishingPhase.Reeling, "Timed pointer press did not reel.");
                Require(game.Interact() && game.State.FishCaughtToday == before + 1 && game.State.Item(reed).produce == stock + 1,
                    "An accepted reel did not pay exactly one fish.");
                game.TickFishing(.71f);
                Require(game.FishingView.ShowingCatch && !game.FishingView.ShowingFloat, "No fish is visible in the recovery pose.");
                if (method == FishingMode.Spec)
                {
                    yield return new WaitForEndOfFrame();
                    FishingStill("catch");
                }
                game.TickFishing(.8f);
                Require(game.ActiveCast == null && !game.FishingView.ShowingCatch, "The recovery pose never cleared.");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_FISH_INPUT mode={method} bite={cast.Cadence.BiteAt:F3} window={cast.Cadence.ReelWindow:F3} mouse=true interact=true early=true late=true landed={game.State.FishCaughtToday}"));
            }

            game.Reload();
            Require(game.State.Item(reed).produce == 2 && game.State.FishCaughtToday == 2, "Catch stock or the river limit was lost on reload.");
            game.Warp(catalog.spots[1].StandingPoint);
            var outerFloat = eye.WorldToScreenPoint(catalog.spots[1].FloatPoint(game.World.Bank.WaterHeight));
            Require(eye.pixelRect.Contains(outerFloat), "The second cast leaves the close-up camera.");
            Require(game.Interact() && game.ActiveCast?.Spot == catalog.spots[1], "The second shore spot is unreachable.");
            game.SelectTool(GardenTool.Hoe);
            Require(game.ActiveCast == null && !game.FishingView.ShowingFloat, "Switching tools left a fishing line.");
            game.SelectTool(GardenTool.Fish);
            Require(game.Interact() && game.ActiveCast != null, "The empty hands did not re-equip the rod.");
            game.ShowcaseDestination = game.Player.position + Vector3.back * 1.1f;
            yield return null;
            yield return null;
            game.ShowcaseDestination = null;
            Require(game.ActiveCast == null, "Walking away left a fishing attempt active.");

            while (!game.State.RiverResting)
                Require(game.State.LandFish(ordinary), "The daily catch limit did not advance.");
            game.Save();
            game.Reload();
            Require(game.State.RiverResting && game.Interact() && game.ActiveCast == null,
                "Reload allowed fishing after the daily limit.");

            game.Warp(game.World.Shipping + Vector3.back * .77f);
            Require(game.Interact() && game.Hud.Panel == ScreenPanel.Shipping, "Cannot open the normal shipment box with a rod.");
            int beforeCoins = game.State.coins;
            var boxButton = GameObject.Find("放入" + ordinary.name);
            Require(boxButton, "The catch did not appear in the normal shipping menu.");
            yield return FishingClick(cursor, RectCenter(boxButton.GetComponent<RectTransform>()));
            Require(game.State.shipping.Count(reed) == 1 && game.State.Item(reed).produce == catalog.dailyLimit - 1,
                "The fish did not enter shipment through the real button.");
            game.Hud.Close();
            game.Reload();
            Require(game.State.shipping.Count(reed) == 1, "Pending fish shipment did not survive reload.");
            game.Warp(game.World.Door + Vector3.back * .61f);
            Require(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "Cannot open the bedtime menu.");
            int day = game.State.day;
            game.Rest();
            float deadline = Time.realtimeSinceStartup + 4f;
            while (game.Resting && Time.realtimeSinceStartup < deadline) yield return null;
            Require(!game.Resting && game.State.day == day + 1 && game.State.FishCaughtToday == 0 &&
                !game.State.RiverResting && game.State.coins == beforeCoins + ordinary.sell &&
                game.State.shipping.LastReceipt.total == ordinary.sell, "Overnight fishing sale or daily reset failed.");

            var oldFarm = JsonUtility.FromJson<FarmState>("{\"version\":1,\"day\":12}");
            oldFarm.Bind(game.State.crops);
            Require(oldFarm.Item(reed).produce == 0 && oldFarm.FishCaughtToday == 0 && !oldFarm.RiverResting,
                "Old saves must begin with a fresh river and an empty fish slot.");
            Debug.Log($"SPROUT_FISH_SAVE stock={game.State.Item(reed).produce} payout={ordinary.sell} reset=true legacy=true twoSpots=true");

            game.FishingMethod = FishingMode.Spec;
            game.State.Item(reed).produce = FarmState.StackLimit;
            foreach (var (rain, hour, species, still) in new[]
                     { (true, 10.5f, rainFish, "rain-bite"), (false, 22f, nightFish, "night-bite") })
            {
                Weather(rain);
                ShowFishingTime(hour);
                game.Warp(shore.StandingPoint);
                Require(game.Interact() && game.ActiveCast?.Fish == species, "The catch pool ignored rain or the clock.");
                var catchInWeather = game.ActiveCast;
                game.TickFishing(FishingCast.CastSeconds + catchInWeather.Cadence.BiteAt + .22f);
                yield return null;
                yield return new WaitForEndOfFrame();
                FishingStill(still);
                Require(game.Interact() && game.State.Item(species.id).produce == 1,
                    "The weather-specific catch did not enter the bag.");
                game.TickFishing(FishingCast.ReelSeconds + .1f);
                Debug.Log($"SPROUT_FISH_WATER weather={(rain ? "rain" : "night")} fish={species.id} hour={hour} landed=true");
            }
        }

        void ShowFishingTime(float hour)
        {
            game.State.minutesSinceDawn = hour * 60 - FarmClock.Dawn;
            game.Hud.Refresh();
            HarborSceneLooks.SetFarmTime(hour * 60);
        }

        IEnumerator FishingClick(HarborStudyPointer pointer, Vector2 pixel)
        {
            pointer.position = pixel;
            pointer.Click();
            yield return null;
            yield return null;
            yield return null;
        }

        static Vector2 RectCenter(RectTransform rect)
        {
            Canvas.ForceUpdateCanvases();
            return RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
        }

        void FishingStill(string name)
        {
            var image = ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                Require(image.width == 1600 && image.height == 900, "Use the native window for fishing stills.");
                File.WriteAllBytes(Path.Combine(path, name + ".jpg"), image.EncodeToJPG(92));
            }
            finally
            {
                Destroy(image);
            }
        }

        static void CheckFishingConditions(FishingSpecies rain, FishingSpecies night)
        {
            Require(rain != null && rain.Available(true, 720) && !rain.Available(false, 720), "Rain fish are leaking into clear days.");
            Require(night != null && !night.Available(false, 720) && night.Available(false, 22 * 60) &&
                night.Available(false, 25 * 60) && !night.Available(false, 26 * 60), "Evening fish cross the wrong clock boundary.");
        }

        void ValidateFishingCadences(FishingCatalog catalog)
        {
            var csv = new StringBuilder("mode,fish,weather,seed,bite,window,taps,last_tap_gap\n");
            foreach (var fish in catalog.species)
            foreach (var mode in new[] { FishingMode.Spec, FishingMode.Vibe })
            {
                for (int i = 0; i < 128; i++)
                {
                    int seed = unchecked(267613 ^ i * 83492791);
                    bool rain = fish.rainOnly;
                    var cadence = mode == FishingMode.Spec
                        ? SpecFishingCadence.Create(seed, rain, fish.difficulty)
                        : VibeFishingCadence.Create(seed, rain, fish.difficulty);
                    var repeat = mode == FishingMode.Spec
                        ? SpecFishingCadence.Create(seed, rain, fish.difficulty)
                        : VibeFishingCadence.Create(seed, rain, fish.difficulty);
                    int taps = cadence.Nibbles.Length;
                    float separation = cadence.BiteAt - cadence.Nibbles[^1];
                    Require(taps is >= 1 and <= 3 && cadence.BiteAt == repeat.BiteAt &&
                        cadence.ReelWindow == repeat.ReelWindow && separation >= .15f, "Cadence cannot replay or has overlapping cues.");
                    for (int n = 0; n < taps; n++)
                    {
                        Require(cadence.Nibbles[n] == repeat.Nibbles[n], "Same seed changed a nibble.");
                        if (mode == FishingMode.Spec && n > 0)
                            Require(cadence.Nibbles[n] - cadence.Nibbles[n - 1] >= .3199f, "Spec tap spacing.");
                    }
                    if (mode == FishingMode.Spec)
                        Require(cadence.Nibbles[0] >= .60f && separation >= .4399f &&
                            cadence.BiteAt is >= 1.8f and <= 3.9f && cadence.ReelWindow is >= .92f and <= 1.36f,
                            "Spec violated the timing envelope.");
                    csv.AppendLine(string.Format(CultureInfo.InvariantCulture,
                        "{0},{1},{2},{3},{4:F4},{5:F4},{6},{7:F4}", mode, fish.id, rain ? "rain" : "clear",
                        seed, cadence.BiteAt, cadence.ReelWindow, taps, separation));
                }
            }
            File.WriteAllText(Path.Combine(path, "cadence.csv"), csv.ToString());
        }
    }
}
