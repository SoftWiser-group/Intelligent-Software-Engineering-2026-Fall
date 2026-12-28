using System;
using System.Collections;
using Stopwatch = System.Diagnostics.Stopwatch;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string Driftwood = "driftwood", Riverstone = "riverstone", WindFish = "river_windfish";
        static readonly Vector3 WindFishSite = new(-6.44f, 0, .14f);

        IEnumerator CheckWorkshop()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "carpentry uses the standard player resolution");
            var catalog = WorkshopCatalog.Current;
            var first = catalog.Sites[0];
            if (HarborGame.Flag("-harbor-workshop-resume"))
            {
                var loaded = game.State.FindGarden(WindFish, true);
                Need(game.State.day == 29 && loaded != null && loaded.turn == 1 &&
                    game.State.CountGarden(WindFish) == 1 && game.State.Item(Driftwood).produce == 1 &&
                    !game.World.WorkshopFindModel(first).gameObject.activeSelf &&
                    game.World.GardenModel(loaded).GetComponentInChildren<WindFishMotion>(),
                    "cold launch restored the crafted fish and the renewed pickup");
                Debug.Log("SPROUT_WORKSHOP_COLD_RESTART day=29 wood=1 fish=1 collected=true");
                yield break;
            }

            Need(game.State.day == 28 && game.State.coins == 0 && game.State.Item(Driftwood).produce == 0,
                "use the workshop legacy fixture");
            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = testPointer;
            game.SelectTool(GardenTool.Pick);

            OpenWorkshop();
            var button = NamedButton("制作河湾风鱼");
            Need(button && !button.interactable, "the wood and stone cost is enforced in the workshop UI");
            game.Hud.Close();
            var plan = catalog.Plans[0];
            Need(!game.State.CraftFurniture(plan) && game.State.CountGarden(WindFish) == 0,
                "an unaffordable craft changes no inventory");
            Need(!game.State.CanBuyGarden(plan.Output), "a recipe-only ornament is unavailable for coins");

            PickWorkshopFind(first);
            Need(!game.State.CollectWorkshopFind(first), "the same spot cannot pay twice");
            game.Reload();
            Need(game.State.Item(Driftwood).produce == 1 && !game.World.WorkshopFindModel(first).gameObject.activeSelf,
                "a same-day reload preserves the empty site");
            PickWorkshopFind(catalog.Sites[1]);
            PickWorkshopFind(Array.Find(catalog.Sites, site => site.material == Riverstone));
            Need(game.State.Item(Driftwood).produce == 2 && game.State.Item(Riverstone).produce == 1,
                "collected materials are in the ordinary basket stock");

            OpenWorkshop();
            yield return ClickVisible("制作河湾风鱼");
            Need(game.State.coins == 0 && game.State.Item(Driftwood).produce == 0 &&
                game.State.Item(Riverstone).produce == 0 && game.State.CountGarden(WindFish, false) == 1,
                "one workbench click spends its complete recipe exactly once");
            Need(!NamedButton("制作河湾风鱼").interactable, "the rebuilt workshop row reflects the spent stock");
            game.Hud.Close();
            yield return PropDetailPicture("Carpenter-Table", game.World.Workbench.position, .58f, 1.21f, offscreen: true);

            game.Warp(new Vector3(-6.41f, 0, -1.07f));
            yield return OpenGardenPiece("河湾风鱼");
            game.RotateGarden();
            game.ToggleGardenAlignment();
            yield return AimAtGarden(WindFishSite);
            Need(game.GardenAimValid, "crafted furniture fits on the established lawn");
            yield return GardenClick();
            var fish = game.State.FindGarden(WindFish, true);
            Need(fish != null && fish.turn == 1 && !game.PlacingGarden &&
                Vector3.Distance(fish.position, WindFishSite) < .015f, "the crafted fish uses ordinary placement");

            var rig = game.World.GardenModel(fish).GetComponentInChildren<WindFishMotion>();
            Need(rig && rig.Hinge.parent == rig.transform, "the ornament uses a continuous hierarchy");
            var pin = rig.transform.position;
            var hinge = rig.Hinge.localPosition;
            rig.enabled = false;
            for (int frame = 0; frame < 24; frame++) rig.Step(.82f, 1f / 60);
            Need(Mathf.Abs(rig.Pose.Body) > 7 && Mathf.Abs(rig.Pose.Tail) > .2f &&
                rig.transform.position == pin && rig.Hinge.localPosition == hinge,
                "wind rotates the wooden pieces around their fixed joints");
            yield return PropDetailPicture("WindFish-Gust", fish.position + Vector3.right * .08f, .70f, 1.14f, offscreen: true);
            rig.enabled = true;

            game.Warp(game.World.Door + Vector3.back * .93f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "reach the farmhouse door");
            yield return ClickVisible("休息到明天");
            double deadline = Time.realtimeSinceStartupAsDouble + 6;
            while ((game.Resting || game.State.day == 28) && Time.realtimeSinceStartupAsDouble < deadline)
                yield return null;
            Need(game.State.day == 29 && game.State.IsRainy && game.World.WorkshopFindModel(first).gameObject.activeSelf,
                "the first workday's driftwood returns after sleep");
            Need(Mathf.Approximately(
                    WindFishMotion.Gust(2.6f, pin, Shader.GetGlobalFloat(HarborSceneLooks.BorderWind)),
                    WindFishMotion.Gust(2.6f, pin, 1) * 1.6f),
                "the moving ornament shares the rainy vegetation wind");
            PickWorkshopFind(first);
            game.Reload();
            Need(game.State.day == 29 && game.State.Item(Driftwood).produce == 1 &&
                game.State.FindGarden(WindFish, true) != null, "the finished furniture and materials survive a save");

            CompareWindFish();
            var mode = HarborGame.Arg("-harbor-windfish") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_WORKSHOP_ROUTE mode={mode} picked=true craft=true placed=true joint=true dawn=true save=true");
        }

        void OpenWorkshop()
        {
            game.Warp(game.World.Workbench.position + Vector3.back * .97f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Workshop, "use the actual workbench in the field");
        }

        void PickWorkshopFind(WorkshopSite site)
        {
            var from = site.position + Vector3.left * .72f;
            game.Warp(from);
            game.Player.rotation = Quaternion.LookRotation(Vector3.right);
            var model = game.World.WorkshopFindModel(site);
            Need(model.gameObject.activeSelf && game.Interact() && !model.gameObject.activeSelf,
                "pick up the physical find " + site.id);
        }

        delegate void WindStep(ref WindFishPose pose, float gust, float elapsed);
        const float SimStep = 1f / 60;

        static (float body, float tail, float settle) WindResponse(WindStep step, float[] gust)
        {
            WindFishPose pose = default;
            float bodyPeak = 0, tailPeak = 0;
            int lastStillMoving = 90;
            for (int i = 0; i < gust.Length; i++)
            {
                step(ref pose, gust[i], SimStep);
                bodyPeak = Mathf.Max(bodyPeak, Mathf.Abs(pose.Body));
                tailPeak = Mathf.Max(tailPeak, Mathf.Abs(pose.Tail));
                if (i >= 90 && (Mathf.Abs(pose.Body) > 1 || Mathf.Abs(pose.Tail) > 1 ||
                    Mathf.Abs(pose.BodyVelocity) > 5 || Mathf.Abs(pose.TailVelocity) > 5))
                    lastStillMoving = i + 1;
            }
            return (bodyPeak, tailPeak, (lastStillMoving - 90) * SimStep);
        }

        static double WindTime(WindStep step, float[] gust)
        {
            const int rounds = 160;
            WindFishPose pose = default;
            var clock = Stopwatch.StartNew();
            for (int round = 0; round < rounds; round++)
                foreach (float wind in gust)
                    step(ref pose, wind, SimStep);
            clock.Stop();
            return clock.Elapsed.TotalMilliseconds * 1_000_000 / (rounds * gust.Length);
        }

        static void CompareWindFish()
        {
            var gust = new float[240];
            for (int i = 0; i < 90; i++) gust[i] = .82f;
            var vibe = WindResponse(WindFishVibe.Step, gust);
            var spec = WindResponse(WindFishSpec.Step, gust);
            Need(vibe.body > 7 && spec.body > 7 && vibe.tail > .5f && spec.tail > .5f &&
                vibe.settle < 2 && spec.settle < 2 && spec.body < 30 && spec.tail < 20,
                "both versions respond to a gust and settle within their framing");
            WindTime(WindFishVibe.Step, gust);
            WindTime(WindFishSpec.Step, gust);
            var vibeTimes = new double[5];
            var specTimes = new double[5];
            for (int pair = 0; pair < vibeTimes.Length; pair++)
            {
                if ((pair & 1) == 0)
                {
                    vibeTimes[pair] = WindTime(WindFishVibe.Step, gust);
                    specTimes[pair] = WindTime(WindFishSpec.Step, gust);
                }
                else
                {
                    specTimes[pair] = WindTime(WindFishSpec.Step, gust);
                    vibeTimes[pair] = WindTime(WindFishVibe.Step, gust);
                }
            }
            Array.Sort(vibeTimes);
            Array.Sort(specTimes);
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_WIND_FISH samples={gust.Length} vibeBody={vibe.body:F2} specBody={spec.body:F2} vibeTail={vibe.tail:F2} specTail={spec.tail:F2} vibeSettle={vibe.settle:F3} specSettle={spec.settle:F3} vibeNs={vibeTimes[2]:F1} specNs={specTimes[2]:F1}"));
        }
    }
}
