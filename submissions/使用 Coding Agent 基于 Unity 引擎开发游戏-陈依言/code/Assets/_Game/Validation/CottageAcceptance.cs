using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string CottageChair = "cabin_chair", CottageTable = "cabin_tea_table";
        static readonly Vector3 ChairPoint = new(.70f, 0, -.76f);
        static readonly Vector3 TablePoint = new(.88f, 0, .71f);
        static readonly Vector3 RoomSavePoint = new(-.47f, 0, -.31f);

        IEnumerator CheckCottage()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use native gameplay capture size");
            var room = game.World.Cottage;
            var planter = game.State.FindGarden(GardenCatalog.Planter, true);
            Need(planter != null && !planter.indoor && planter.position == LegacyPlanter, "the legacy flower box stays in the yard");

            if (HarborGame.Flag("-harbor-cottage-resume"))
            {
                Need(game.State.day == 31, "resume after the first indoor night");
                CheckCottageSave();
                Debug.Log("SPROUT_COTTAGE_COLD_RESTART indoor=true furniture=2 day=31 legacyPlanter=true");
                yield break;
            }

            Need(game.State.Open && game.State.coins == 100 && !room.Active, "a version-one save starts outdoors");
            MeasureCottageAccess();
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            game.SelectTool(GardenTool.Pick);
            Trade();
            yield return ClickVisible("购买木茶桌");
            Need(game.State.coins == 78 && game.State.CountGarden(CottageTable, false) == 1, "market bought the table into the basket");
            game.Hud.Close();
            yield return ClickVisible("竹篮");
            Need(!NamedButton("摆放木茶桌"), "only the cottage accepts tea tables");
            game.Hud.Close();

            EnterHomeMenu();
            yield return ClickVisible("进屋");
            var sound = game.World.Sound;
            Need(room.Active && game.State.insideCottage && Vector3.Distance(game.Player.position, room.Entry) < .06f &&
                game.State.CountGarden(CottageChair, false) == 1 && sound.Count(HarborCue.Door) == 1 &&
                !GameObject.Find("Tool pockets"),
                "front door opens the room, plays the latch and adds one starter chair");

            var walkPoint = room.ToWorld(new Vector3(-1.44f, 0, -.55f));
            yield return WalkToRanch(walkPoint);
            Need(sound.Count(HarborCue.Wood) > 0 && sound.Count(HarborCue.Grass) == 0 && sound.Count(HarborCue.Snow) == 0,
                "indoor walk uses the wood footstep only");

            yield return OpenGardenPiece("藤编椅");
            game.ToggleGardenAlignment();
            var definition = GardenCatalog.Current.Find(CottageChair);
            Need(HarborWorld.FurnitureClear(definition, room.Entry, 0), "the doorway has no obstacle collider");
            yield return AimAtGarden(room.Entry);
            Need(!game.GardenAimValid, "a physically clear placement cannot seal the entrance");
            yield return GardenClick();
            Need(game.PlacingGarden && sound.Count(HarborCue.Furniture) == 0, "rejected placement keeps preview and stays silent");
            yield return AimAtGarden(room.ToWorld(new Vector3(2.77f, 0, -1.36f)));
            Need(!game.GardenAimValid, "the chair cannot extend off the floor");
            game.RotateGarden();
            yield return AimAtGarden(room.ToWorld(ChairPoint));
            Need(game.GardenAimValid, "the chair can be placed away from the path");
            yield return GardenClick();
            var chair = game.State.FindGarden(CottageChair, true);
            Need(chair != null && chair.indoor && chair.turn == 1 &&
                Vector3.Distance(chair.position, ChairPoint) < .009f && sound.Count(HarborCue.Furniture) == 1,
                "successful pointer placement saves the rotated chair and triggers one sound");
            var chairCollider = game.World.GardenModel(chair).GetComponent<BoxCollider>();
            Need(chairCollider && chairCollider.gameObject.activeInHierarchy &&
                Vector3.Distance(chairCollider.transform.position, room.ToWorld(ChairPoint)) < .009f,
                "the collider and preview occupy the same spot");

            yield return OpenGardenPiece("木茶桌");
            yield return AimAtGarden(room.ToWorld(TablePoint));
            Need(game.GardenAimValid, "a second piece fits without moving the first one");
            yield return GardenClick();
            Need(game.State.CountGarden(CottageTable, true) == 1 && sound.Count(HarborCue.Furniture) == 2,
                "the table is placed and has its own commit");

            yield return WalkToRanch(room.Bed);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home && !NamedButton("进屋"), "the bedroom opens its rest menu");
            yield return ClickVisible("换衣");
            Need(game.Hud.Panel == ScreenPanel.Wardrobe, "the wardrobe works beside the bed");
            game.Hud.Back();
            yield return ClickVisible("休息到明天");
            yield return FinishRest();
            Need(room.Active && game.State.day == 31 && Vector3.Distance(game.Player.position, room.Bed) < .06f,
                "going to bed advances the farm and wakes up indoors");

            yield return WalkToRanch(room.Entry);
            game.Player.rotation = Quaternion.Euler(0, 180f, 0);
            Need(game.Interact() && !room.Active && !game.State.insideCottage && sound.Count(HarborCue.Door) == 2,
                "facing the threshold leads outside and plays the door");
            Need(!chairCollider.gameObject.activeInHierarchy && game.World.View.farClipPlane > 32 &&
                GameObject.Find("Tool pockets") &&
                Vector3.Distance(game.Player.position, game.World.Door + Vector3.back * .65f) < .06f,
                "exit restores the exterior camera and disables the room colliders");

            EnterHomeMenu();
            yield return ClickVisible("进屋");
            Need(game.State.CountGarden(CottageChair) == 1, "re-entering the room does not duplicate the welcome chair");
            game.Warp(room.ToWorld(RoomSavePoint));
            game.Save();
            game.Reload();
            CheckCottageSave();

            if (CaptureRequested("Cottage-Day") || CaptureRequested("Cottage-Night"))
            {
                var lamp = room.Root.GetComponentInChildren<Light>();
                game.Player.rotation = Quaternion.LookRotation(
                    Vector3.ProjectOnPlane(-game.World.View.transform.forward, Vector3.up));
                HarborSceneLooks.SetFarmTime(13 * 60);
                Need(lamp && !lamp.enabled, "the lantern stays off in daylight");
                yield return rendered;
                if (CaptureRequested("Cottage-Day")) WriteCameraPicture(game.World.View, "Cottage-Day");

                HarborSceneLooks.SetFarmTime(22 * 60);
                Need(lamp.enabled && lamp.intensity > .3f && lamp.shadows == LightShadows.None,
                    "one warm lamp at night without a second shadow map");
                game.ToggleNightLights();
                Need(!lamp.enabled, "room lamp honors the graphics toggle");
                game.ToggleNightLights();
                yield return rendered;
                if (CaptureRequested("Cottage-Night")) WriteCameraPicture(game.World.View, "Cottage-Night");
            }

            string mode = HarborGame.Arg("-harbor-cottage-placement") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_COTTAGE_ROUTE mode={mode} door=true woodenSteps=true furniture=2 rotation=true entryBlocked=true walkedToBed=true night=true exit=true legacy=true reload=true");
        }

        void EnterHomeMenu()
        {
            game.Warp(game.World.Door + Vector3.back * .65f);
            game.Player.rotation = Quaternion.identity;
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "approach the exterior front door");
        }

        void CheckCottageSave()
        {
            var room = game.World.Cottage;
            var chair = game.State.FindGarden(CottageChair, true);
            var table = game.State.FindGarden(CottageTable, true);
            Need(room.Active && game.State.insideCottage &&
                Vector3.Distance(game.Player.position, room.ToWorld(RoomSavePoint)) < .06f &&
                Vector3.Distance(game.State.playerPosition, game.World.Door) < 1f &&
                chair != null && chair.turn == 1 && chair.indoor &&
                table != null && table.indoor && Vector3.Distance(table.position, TablePoint) < .009f &&
                game.World.GardenModel(chair).GetComponent<BoxCollider>().gameObject.activeInHierarchy &&
                game.World.GardenModel(table).GetComponent<BoxCollider>().gameObject.activeInHierarchy &&
                game.State.CountGarden(CottageChair) == 1 && game.State.coins == 78,
                "reload preserves the exterior position and the separate room, furniture, wallet and welcome reward");
        }

        void MeasureCottageAccess()
        {
            var floor = Rect.MinMaxRect(-2, -2, 2, 2);
            var start = new Vector2(-1.52f, 0);
            var goal = new Vector2(1.52f, 0);
            (string label, Vector2 from, Vector2 to, Rect[] occupied, Rect proposed, bool walkable)[] cases =
            {
                ("direct", start, goal, Array.Empty<Rect>(), new Rect(-.2f, .95f, .4f, .6f), true),
                ("detour", start, goal, Array.Empty<Rect>(), new Rect(-.6f, -.57f, 1.2f, 1.40f), true),
                ("door-covered", start, goal, Array.Empty<Rect>(), new Rect(-1.71f, -.23f, .39f, .42f), false),
                ("bed-covered", start, goal, Array.Empty<Rect>(), new Rect(1.32f, -.25f, .38f, .50f), false),
                ("full-wall", start, goal, Array.Empty<Rect>(), new Rect(-.2f, -2f, .4f, 4f), false),
                ("closed-gap", start, goal, new[] { new Rect(-.15f, .20f, .30f, 1.80f) },
                    new Rect(-.15f, -2, .30f, 1.80f), false),
                ("open-gap", start, goal, new[] { new Rect(-.15f, .65f, .30f, 1.35f) },
                    new Rect(-.15f, -2, .30f, 1.75f), true),
                // Physical gap .495 m; the .48 m disc leaves a .015 m band for its center.
                ("very-narrow-gap", start, goal, new[] { new Rect(-.15f, .985f, .30f, 1.015f) },
                    new Rect(-.15f, -2, .30f, 2.49f), true),
                // Corner offset (.42, .42) clears a disc diagonally while expanded squares overlap.
                ("diagonal-gap", new Vector2(-1.52f, -.99f), new Vector2(1.52f, .99f),
                    new[] { Rect.MinMaxRect(-2f, .21f, -.21f, 2f) },
                    Rect.MinMaxRect(.21f, -2f, 2f, -.21f), true),
            };
            var vibe = new CottageAccessVibe();
            var spec = new CottageAccessSpec();
            int vibeWrong = 0, specWrong = 0;
            foreach (var (label, from, to, active, piece, expected) in cases)
            {
                bool byVibe = vibe.Allows(floor, from, to, active, piece, HarborGame.FarmerRadius);
                bool bySpec = spec.Allows(floor, from, to, active, piece, HarborGame.FarmerRadius);
                if (byVibe != expected) vibeWrong++;
                if (bySpec != expected) specWrong++;
                if (label == "very-narrow-gap") Need(byVibe, "the obstacle-edge samples retain the narrow straight passage");
                else if (label == "diagonal-gap") Need(bySpec, "the circular sweep retains the diagonal passage");
                else Need(byVibe == expected && bySpec == expected, "unexpected room access result for " + label);
                Debug.Log($"SPROUT_COTTAGE_CASE {label} expected={expected} vibe={byVibe} spec={bySpec}");
            }

            const int samples = 13, warmups = 4, repetitions = 64;
            var timer = new System.Diagnostics.Stopwatch();
            var vibeTimes = new double[samples];
            var specTimes = new double[samples];
            for (int sample = -warmups; sample < samples; sample++)
            {
                if ((sample & 1) == 0) { Measure(sample, true); Measure(sample, false); }
                else { Measure(sample, false); Measure(sample, true); }
            }
            Array.Sort(vibeTimes);
            Array.Sort(specTimes);
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_COTTAGE_STUDY cases={cases.Length} calls={samples * repetitions * cases.Length} vibeWrong={vibeWrong} specWrong={specWrong} vibeMedianUs={vibeTimes[samples / 2]:F1} specMedianUs={specTimes[samples / 2]:F1}"));

            void Measure(int sample, bool byVibe)
            {
                timer.Restart();
                for (int repeat = 0; repeat < repetitions; repeat++)
                foreach (var (_, from, to, active, piece, _) in cases)
                {
                    if (byVibe) vibe.Allows(floor, from, to, active, piece, HarborGame.FarmerRadius);
                    else spec.Allows(floor, from, to, active, piece, HarborGame.FarmerRadius);
                }
                timer.Stop();
                if (sample >= 0)
                {
                    var times = byVibe ? vibeTimes : specTimes;
                    times[sample] = timer.Elapsed.TotalMilliseconds * 1000 / (repetitions * cases.Length);
                }
            }
        }
    }
}
