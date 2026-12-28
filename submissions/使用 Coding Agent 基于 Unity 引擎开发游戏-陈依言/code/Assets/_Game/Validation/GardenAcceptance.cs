using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string Bench = "garden_bench", Lantern = "garden_lantern";
        static readonly Vector3 LegacyPlanter = new(-5.92f, 0, -.28f);
        static readonly Vector3 FrontBench = new(-7.02f, 0, -.27f);
        static readonly Vector3 SouthBench = new(1.29f, 0, -5.05f);
        static readonly Vector3 FrontLantern = new(-6.50f, 0, .37f);

        IEnumerator CheckGarden()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use the native gameplay capture size");
            var box = game.State.FindGarden(GardenCatalog.Planter, true);
            Need(box != null && box.position == LegacyPlanter && box.turn == 1 &&
                game.World.GardenPlant(box)?.Visible.name == FarmCalendar.On(game.State.day).FlowerPhase, "legacy planter pose and flowers");

            if (HarborGame.Flag("-harbor-garden-resume"))
            {
                CheckSavedGarden();
                Debug.Log("SPROUT_GARDEN_COLD_RESTART coins=55 recoveredBench=1 placed=3 legacyPlanter=true");
                yield break;
            }

            Need(game.State.Open && game.State.coins == 100 && game.State.Garden.Count == 1, "use a version-one fixture save");
            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = testPointer;
            game.SelectTool(GardenTool.Pick);
            game.Warp(game.World.Shop + Vector3.back * .52f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Market, "approach the market to buy furniture");
            yield return ClickVisible("购买木长椅");
            yield return ClickVisible("购买木长椅");
            yield return ClickVisible("购买庭院灯");
            Need(game.State.coins == 55 && game.State.CountGarden(Bench, false) == 2 &&
                game.State.CountGarden(Lantern, false) == 1, "furniture paid for and packed");
            game.Hud.Close();

            game.World.SetZoom(3.8f);
            game.Warp(new Vector3(.30f, 0, -4.1f));
            yield return OpenGardenPiece("木长椅");
            game.RotateGarden();
            Need(game.World.CanPlaceGarden(GardenCatalog.Current.Find(Bench), SouthBench, 1), "south lawn fixture is clear");
            yield return AimAtGarden(SouthBench);
            Need(game.GardenAimValid, "south lawn pose at " + testPointer.position);
            var guided = game.GardenAimPoint;
            yield return GardenClick();
            var south = game.State.FindGarden(Bench, true);
            Need(!game.PlacingGarden && south != null && south.turn == 1 && south.position == guided &&
                Vector3.Distance(guided, SouthBench) <= .32f, "selected preview becomes the rotated collider");
            var southCollider = game.World.GardenModel(south).GetComponent<BoxCollider>();
            Need(southCollider && southCollider.enabled, "placed piece blocks walking");

            game.Warp(new Vector3(-6.45f, 0, -1.12f));
            yield return OpenGardenPiece("木长椅");
            yield return AimAtGarden(LegacyPlanter);
            Need(!game.GardenAimValid, "no placing on top of the seasonal planter");
            yield return GardenClick();
            Need(game.PlacingGarden && game.State.CountGarden(Bench, false) == 1, "rejected click keeps the bench in the bag");
            game.CancelPlace();
            Need(!game.PlacingGarden && game.State.CountGarden(Bench, false) == 1, "cancel leaves the furniture packed");

            yield return OpenGardenPiece("木长椅");
            game.ToggleGardenAlignment();
            yield return AimAtGarden(FrontBench);
            Need(game.GardenAimValid && Vector3.Distance(game.GardenAimPoint, FrontBench) < .002f, "free aim uses the pointer");
            var exact = game.GardenAimPoint;
            yield return GardenClick();
            Need(!game.PlacingGarden && game.State.CountGarden(Bench, true) == 2 &&
                game.State.Garden[2].position == game.GardenAimPoint && Vector3.Distance(game.GardenAimPoint, exact) < .006f,
                "place two benches with one set of rules");

            MeasureGardenAim();

            yield return OpenGardenPiece("庭院灯");
            game.ToggleGardenAlignment();
            var doorstep = new Vector3(-5.05f, 0, -.12f);
            Need(!game.World.CanPlaceGarden(GardenCatalog.Current.Find(Lantern), doorstep, 0), "reserved cottage path");
            yield return AimAtGarden(doorstep);
            Need(!game.GardenAimValid, "the cottage path stays clear despite having no obstacle collider");
            yield return AimAtGarden(FrontLantern);
            Need(game.GardenAimValid, "lamp fits beside the bench");
            yield return GardenClick();
            var lampItem = game.State.FindGarden(Lantern, true);
            Need(lampItem != null, "lamp placed from the basket");
            var lamp = game.World.GardenModel(lampItem).GetComponentInChildren<Light>();
            Need(lamp && lamp.shadows == LightShadows.None, "lamp uses a bounded light without its own shadow map");

            HarborSceneLooks.SetFarmTime(13 * 60);
            Need(!lamp.enabled, "daytime lamps off");
            yield return PropDetailPicture("Courtyard-Day", new Vector3(-6.42f, 0, -.10f), .51f, 1.30f, offscreen: true);
            HarborSceneLooks.SetFarmTime(22 * 60);
            Need(lamp.enabled && lamp.intensity > .15f, "lamp lights its surroundings after dark");
            game.ToggleNightLights();
            Need(!lamp.enabled, "lamp honors the night light option");
            game.ToggleNightLights();
            Need(lamp.enabled, "restoring night lights restores the lamp");
            yield return PropDetailPicture("Courtyard-Night", new Vector3(-6.42f, 0, -.10f), .51f, 1.30f, offscreen: true);

            var stand = south.position + Vector3.back * 1.14f;
            game.Warp(stand);
            game.Player.rotation = Quaternion.LookRotation(south.position - stand);
            Need(game.Interact() && !south.placed && !southCollider.gameObject.activeInHierarchy, "facing the bench packs the correct copy");
            game.Reload();
            CheckSavedGarden();
            string aim = HarborGame.Arg("-harbor-garden-aim") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_GARDEN_ROUTE aim={aim} rotated=true blocked=true cancelled=true free=true packed=true pathClear=true dayNight=true restart=true");
        }

        void CheckSavedGarden()
        {
            var bench = game.State.FindGarden(Bench, true);
            var box = game.State.FindGarden(GardenCatalog.Planter, true);
            var lamp = game.State.FindGarden(Lantern, true);
            Need(game.State.coins == 55 && game.State.Garden.Count == 4 &&
                game.State.CountGarden(Bench, false) == 1 &&
                bench != null && Vector3.Distance(bench.position, FrontBench) < .006f &&
                game.World.GardenModel(bench).GetComponent<BoxCollider>().enabled &&
                box != null && box.position == LegacyPlanter && box.turn == 1 &&
                lamp != null && game.World.GardenModel(lamp).GetComponentInChildren<Light>(),
                "reload preserves paid furniture, separate positions, the legacy flower box, and its lights");
        }

        IEnumerator OpenGardenPiece(string label)
        {
            yield return ClickVisible("竹篮");
            yield return ClickVisible("摆放" + label);
            Need(game.PlacingGarden && game.Hud.Panel == ScreenPanel.None, "preview opened for " + label);
        }

        IEnumerator AimAtGarden(Vector3 point)
        {
            // Keep the camera and the world target in sync while the regular Update
            // reads the pointer and builds the displayed placement pose.
            for (int i = 0; i < 3; i++)
            {
                testPointer.position = game.World.View.WorldToScreenPoint(point);
                yield return null;
            }
        }

        IEnumerator GardenClick()
        {
            testPointer.Click();
            for (int i = 0; i < 4; i++) yield return null;
        }

        void MeasureGardenAim()
        {
            var lamp = GardenCatalog.Current.Find(Lantern);
            int checks = 0, samples = 0, vibePass = 0, specPass = 0;
            int vibeChecks = 0, specChecks = 0, vibeMax = 0, specMax = 0;
            double vibeOffset = 0, specOffset = 0;
            bool IsAvailable(Vector3 point)
            {
                checks++;
                return game.World.CanPlaceGarden(lamp, point, 0);
            }

            Predicate<Vector3> available = IsAvailable;
            for (int z = 0; z < 11; z++)
            for (int x = 0; x < 23; x++)
            {
                var pointer = new Vector3(-7.88f + x * .21f, 0, -.93f + z * .18f);
                checks = 0;
                if (GardenAimVibe.TryAim(pointer, available, out var vibe))
                {
                    vibePass++;
                    vibeOffset += Vector3.Distance(vibe, pointer);
                }
                vibeChecks += checks;
                vibeMax = Mathf.Max(vibeMax, checks);
                checks = 0;
                if (GardenAimSpec.TryAim(pointer, available, out var spec))
                {
                    specPass++;
                    specOffset += Vector3.Distance(spec, pointer);
                }
                specChecks += checks;
                specMax = Mathf.Max(specMax, checks);
                samples++;
            }

            Need(vibePass > 0 && specPass > 0 && specMax <= 5, "aim study had placeable points and bounded checks");
            Need(!GardenAimSpec.TryAim(new Vector3(.14f, 2, -.14f), _ => false, out var baseline) &&
                baseline == new Vector3(.28f, 0, -.28f), "specified half-step and ground height");
            Need(GardenAimSpec.TryAim(Vector3.zero, p => p != Vector3.zero, out var tie) &&
                tie == new Vector3(-.28f, 0, 0), "specified nearest tie goes left");

            Debug.Log(FormattableString.Invariant(
                $"SPROUT_GARDEN_AIM points={samples} vibePlaced={vibePass} specPlaced={specPass} vibeQueries={vibeChecks} specQueries={specChecks} vibeMax={vibeMax} specMax={specMax} vibeOffsetM={vibeOffset/vibePass:F3} specOffsetM={specOffset/specPass:F3}"));
        }
    }
}
