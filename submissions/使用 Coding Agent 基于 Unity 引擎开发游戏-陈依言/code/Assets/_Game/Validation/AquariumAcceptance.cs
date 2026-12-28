using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckAquarium()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use the native 1600x900 window for the display review");
            var aquarium = game.World.Aquarium;
            var farm = game.State;
            var fish = FishingCatalog.Current;
            const string reed = "reed_dace", rain = "rainfin", night = "lantern_dace";
            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            Need(module, "The fish album needs the play input module");
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = testPointer;
            var start = game.Player.position;

            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            farm.deliveryDay = 1;
            SetDay(30, 12.5f);
            var access = aquarium.Access;
            double deadline = Time.realtimeSinceStartupAsDouble + 7.0;
            while (Vector3.ProjectOnPlane(access - game.Player.position, Vector3.up).sqrMagnitude > .18f * .18f)
            {
                Need(Time.realtimeSinceStartupAsDouble < deadline, $"Could not walk to the tank from {start}; current {game.Player.position}");
                var heading = Vector3.ProjectOnPlane(access - game.Player.position, Vector3.up).normalized;
                var camera = game.World.View.transform;
                var forward = Vector3.ProjectOnPlane(camera.forward, Vector3.up).normalized;
                var right = Vector3.ProjectOnPlane(camera.right, Vector3.up).normalized;
                game.RouteInput = new Vector2(Vector3.Dot(heading,right), Vector3.Dot(heading,forward));
                yield return null;
            }
            game.RouteInput = null;
            Need(Vector3.Distance(start, game.Player.position) > 3f && game.Interact()
                && game.Hud.Panel == ScreenPanel.FishAlbum, "The album must be reachable by walking to the display");
            yield return null;
            Need(!farm.KnowsFish(reed) && !aquarium.VisibleFish(reed) && !NamedButton("donate-"+reed).interactable,
                "An empty journal offered a donation");
            game.Hud.Close();

            var clearSpot = fish.spots[0];
            CatchForExhibit(reed, clearSpot);
            CatchForExhibit(reed, clearSpot);
            Need(farm.KnowsFish(reed) && farm.Item(reed).produce == 2 && !aquarium.VisibleFish(reed),
                "Catching fish must record them before a donation, while the tank stays empty");
            game.DonateFish(reed);
            Need(farm.Item(reed).produce == 2, "A donation outside the fish album spent the basket");

            game.Warp(access + Vector3.right * 1.29f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.FishAlbum, "Cannot open the fish album after a catch");
            var coins = farm.coins;
            yield return ClickVisible("donate-"+reed);
            Need(farm.ShowsFish(reed) && farm.Item(reed).produce == 1 && aquarium.VisibleFish(reed),
                "The donation did not move exactly one fish from the basket to its tank");
            game.DonateFish(reed);
            Need(!NamedButton("donate-"+reed).interactable && farm.Item(reed).produce == 1 && farm.coins == coins,
                "A repeated donation spent a second fish or changed the wallet");
            yield return ClickVisible("Close");

            SetDay(29, 12.5f);
            CatchForExhibit(rain, clearSpot);
            Need(farm.IsRainy && farm.KnowsFish(rain) && !farm.ShowsFish(rain),
                "A rainy catch did not get its own undonated record");
            SetDay(30, 18.5f);
            game.Warp(access + Vector3.right * 1.29f);
            Need(game.Interact(), "The fish album did not reopen");
            for (int i = 0; i < 56; i++) yield return rendered;
            MeasureFishAlbum(aquarium);
            yield return Picture("FishAlbum");
            yield return ClickVisible("donate-"+rain);
            yield return ClickVisible("Close");

            CatchForExhibit(night, fish.spots[1]);
            Need(farm.KnowsFish(night) && farm.Item(night).produce == 1, "The night catch did not enter the album");
            game.Warp(access + Vector3.right * 1.29f);
            Need(game.Interact(), "The evening album did not open");
            yield return ClickVisible("donate-"+night);
            Need(farm.Item(night).produce == 0 && aquarium.VisibleFish(night), "The last fish did not reach the display");
            yield return ClickVisible("Close");
            game.Reload();
            farm = game.State;
            foreach (var species in fish.species)
                Need(farm.KnowsFish(species.id) && farm.ShowsFish(species.id) && aquarium.VisibleFish(species.id),
                    "The reloaded cabinet lost " + species.id);
            Need(farm.Item(reed).produce == 1 && farm.Item(rain).produce == 0 && farm.Item(night).produce == 0
                && farm.coins == coins && farm.FishCaughtToday == 1, "The basket, coins or day limit did not round-trip");

            var captive = aquarium.VisibleFish(reed);
            aquarium.Tick(3f);
            var point = captive.localPosition;
            aquarium.Tick(4.2f);
            Need(Vector3.Distance(captive.localPosition, point) > .058f, "Exhibited fish did not move after the load");
            CheckFishTankBounds(aquarium, fish);

            var old = FarmState.Create(farm.crops);
            old.Item(reed).produce = 1;
            old.Item(rain).produce = 1;
            Need(old.Ship(rain), "Could not prepare an earlier shipment save");
            old = JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(old));
            old.Bind(farm.crops);
            Need(old.KnowsFish(reed) && old.KnowsFish(rain) && !old.KnowsFish(night) &&
                !old.ShowsFish(reed) && !old.ShowsFish(rain) && old.Item(reed).produce == 1 &&
                old.shipping.Count(rain) == 1 && old.shipping.Value == 9,
                "Existing baskets or shipment records were not migrated safely");

            if (CaptureRequested("FishExhibit"))
            {
                game.Warp(access + Vector3.back * 3f);
                game.enabled = false;
                GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
                HarborSceneLooks.SetFarmTime(12.5f * 60f);
                var view = game.World.View;
                var focus = aquarium.ViewCenter + new Vector3(.12f,.05f,.26f);
                var angle = new Vector3(.49f,.48f,-1f).normalized;
                view.transform.SetPositionAndRotation(focus + angle*12f,Quaternion.LookRotation(-angle));
                view.orthographicSize = 1.47f;
                aquarium.Tick(2.6f);
                yield return Picture("FishExhibit");
            }
            Debug.Log($"SPROUT_EXHIBIT_LOOP shown=3 catches=4 donated=3 remaining={farm.Item(reed).produce} reload=true saveMigration=true walked=true");

            void SetDay(int day, float hour)
            {
                farm.day = day;
                farm.minutesSinceDawn = hour * 60f - FarmClock.Dawn;
                game.World.Refresh(farm);
                HarborSceneLooks.SetFarmTime(hour * 60f);
                game.Hud.Refresh();
            }
        }

        void CatchForExhibit(string fishId, FishingSpot spot)
        {
            game.Warp(spot.StandingPoint);
            int previous = game.State.Item(fishId).produce;
            for (int attempt = 0; attempt < 40; attempt++)
            {
                game.SelectTool(GardenTool.Fish);
                Need(game.Interact() && game.ActiveCast != null, "The fish album route could not cast at " + spot.id);
                if (game.ActiveCast.Fish.id == fishId) break;
                game.SelectTool(GardenTool.Pick);
            }
            Need(game.ActiveCast?.Fish.id == fishId, "No " + fishId + " at its expected time and weather");
            for (int tick = 0; tick < 560 && game.ActiveCast.Phase != FishingPhase.Bite; tick++)
                game.TickFishing(.018f);
            Need(game.ActiveCast.Phase == FishingPhase.Bite && game.Interact() &&
                game.State.Item(fishId).produce == previous + 1, "The collection route missed a bite");
            game.SelectTool(GardenTool.Pick);
        }

        void MeasureFishAlbum(HarborAquarium aquarium)
        {
            Canvas.ForceUpdateCanvases();
            var card = GameObject.Find("河湾鱼册").GetComponent<RectTransform>();
            var viewport = card.Find("Choices").GetComponent<RectTransform>();
            var corners = new Vector3[4];
            viewport.GetWorldCorners(corners);
            float bottom = RectTransformUtility.WorldToScreenPoint(null, corners[0]).y;
            float top = RectTransformUtility.WorldToScreenPoint(null, corners[1]).y;
            int actionsVisible = 0;
            float smallest = float.PositiveInfinity;
            foreach (var species in FishingCatalog.Current.species)
            {
                var button = NamedButton("donate-"+species.id);
                Need(button, "The album has a missing action for " + species.id);
                var rect = (RectTransform)button.transform;
                rect.GetWorldCorners(corners);
                float lo = RectTransformUtility.WorldToScreenPoint(null, corners[0]).y;
                float hi = RectTransformUtility.WorldToScreenPoint(null, corners[1]).y;
                smallest = Mathf.Min(smallest,hi-lo);
                if (lo >= bottom - 1f && hi <= top + 1f) actionsVisible++;
            }
            card.GetWorldCorners(corners);
            float left = RectTransformUtility.WorldToScreenPoint(null, corners[0]).x;
            float right = RectTransformUtility.WorldToScreenPoint(null, corners[3]).x;
            var leftEdge = aquarium.ViewCenter - Vector3.right * aquarium.HalfWidth - Vector3.forward * .35f;
            float cabinetGap = game.World.View.WorldToScreenPoint(leftEdge).x - right;
            bool vibe = HarborGame.Arg("-harbor-fish-album") == "vibe";
            Need(cabinetGap > 18f && smallest >= 43f && (vibe || actionsVisible == 3),
                "The drawing obscures the exhibit or hides a required action");
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_FISH_ALBUM arm={(vibe?"vibe":"spec")} width={right-left:F0} actions={actionsVisible}/3 minButton={smallest:F0} cabinetGap={cabinetGap:F1}"));
        }

        static void CheckFishTankBounds(HarborAquarium aquarium, FishingCatalog fish)
        {
            for (int i = 0; i < 48; i++)
            {
                aquarium.Tick(i * .32f);
                foreach (var species in fish.species)
                {
                    var model = aquarium.VisibleFish(species.id);
                    var mesh = model.GetComponentInChildren<MeshRenderer>();
                    var bounds = mesh.localBounds;
                    for (int corner = 0; corner < 8; corner++)
                    {
                        var edge = bounds.center + Vector3.Scale(bounds.extents,
                            new Vector3((corner & 1) == 0 ? -1 : 1, (corner & 2) == 0 ? -1 : 1, (corner & 4) == 0 ? -1 : 1));
                        var p = model.parent.InverseTransformPoint(mesh.transform.TransformPoint(edge));
                        Need(Mathf.Abs(p.x) < .474f && Mathf.Abs(p.z) < .343f && p.y > .51f
                            && p.y < 1.129f, $"The fish {species.id} reached the glass at {p}");
                    }
                }
            }
        }
    }
}
