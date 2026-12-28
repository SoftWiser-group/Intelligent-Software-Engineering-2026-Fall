using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string ApricotSite = "south-slope", BlueSite = "east-bank", FireflySite = "reed-bank";
        const string Apricot = "apricot-wing", Blue = "river-blue", Firefly = "moss-lantern";

        IEnumerator CheckInsects()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use the native capture size");
            var insects = game.World.Insects;
            var apricot = insects.AtSite(ApricotSite);
            var blue = insects.AtSite(BlueSite);
            var firefly = insects.AtSite(FireflySite);
            Need(apricot != null && blue != null && firefly != null, "three habitats are present");
            game.SelectTool(GardenTool.Pick);

            if (HarborGame.Flag("-harbor-insect-resume"))
            {
                VerifyInsectBook();
                Need(game.State.day == 31 && !game.State.VisitedInsect(apricot.Site),
                    "the book survived the night and a new day cleared yesterday's visit");
                yield return null;
                Need(apricot.Active, "the daylight insect returned on the new morning");
                Debug.Log("SPROUT_INSECT_COLD_RESTART species=3 day=31 freshHabitat=true");
                yield break;
            }

            Need(game.State.day == 30 && game.State.InsectsSeen(Apricot) == 0, "start from the version-one summer save");
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;

            MeasureInsectFlight();
            yield return SetInsectTime(85, 13, 0);
            Need(!apricot.Active && !blue.Active && !firefly.Active, "winter hides all three listed insects");
            yield return SetInsectTime(29, 13, 0);
            Need(game.State.IsRainy && !apricot.Active && !blue.Active, "butterflies shelter on a rainy day");
            yield return SetInsectTime(30, 13, 0);
            Need(!game.State.IsRainy && apricot.Active && blue.Active && !firefly.Active, "the river glows only later");

            var initial = FlatInsectPoint(apricot.Site.position) + Vector3.left * 2.65f;
            game.Warp(initial);
            game.RouteSprint = true;
            for (int step = 0; step < 75 && !apricot.Alarmed; step++)
            {
                Vector3 direction = (FlatInsectPoint(apricot.Position) - FlatInsectPoint(game.Player.position)).normalized;
                var eye = game.World.View.transform;
                var screenForward = Vector3.ProjectOnPlane(eye.forward, Vector3.up).normalized;
                var screenRight = Vector3.ProjectOnPlane(eye.right, Vector3.up).normalized;
                game.RouteInput = new Vector2(Vector3.Dot(direction, screenRight), Vector3.Dot(direction, screenForward));
                yield return null;
            }
            game.RouteInput = null;
            game.RouteSprint = false;
            Need(apricot.Alarmed && Vector3.Distance(initial, game.Player.position) > .25f,
                "running close to the flowers flushes the butterfly");
            Need(insects.Aim(game.State, game.Player.position, game.Player.forward) != apricot,
                "a startled insect cannot be caught");
            double safe = Time.realtimeSinceStartupAsDouble + 4;
            while (apricot.Alarmed && Time.realtimeSinceStartupAsDouble < safe) yield return null;
            Need(!apricot.Alarmed && apricot.Active, "the butterfly circles back");

            yield return ObserveInsect(apricot, Vector3.back, "InsectDay");
            yield return ObserveInsect(blue, Vector3.left);
            game.Reload();
            yield return null;
            Need(!apricot.Active && !blue.Active && game.State.InsectsSeen(Apricot) == 1 &&
                game.State.InsectsSeen(Blue) == 1, "same-day reload retains the book and prevents repeat catches");

            yield return SetInsectTime(30, 23, 0);
            Need(!blue.Active && firefly.Active, "fireflies replace the day insects after dark");
            yield return SetInsectTime(30, 25, 0);
            Need(firefly.Active, "the firefly window continues after midnight");
            yield return SetInsectTime(30, 21, 30);
            yield return ObserveInsect(firefly, Vector3.left, "InsectDusk");
            VerifyInsectBook();

            yield return ClickVisible("竹篮");
            yield return ClickVisible("昆虫图鉴");
            Need(game.Hud.Panel == ScreenPanel.InsectJournal, "the bag opens the journal");
            var text = FindObjectsByType<Text>(FindObjectsSortMode.None);
            foreach (var species in InsectCatalog.Current.Species)
                Need(Array.Exists(text, label => label.text == species.label), "journal displays " + species.label);
            yield return JournalPicture();
            game.Hud.Back();
            Need(game.Hud.Panel == ScreenPanel.Bag, "back returns to the basket");
            game.Hud.Close();
            yield return SleepAndCheckMorning();
            Need(game.State.day == 31 && !game.State.VisitedInsect(apricot.Site),
                "next morning replenishes the meadow");
            VerifyInsectBook();
            string mode = HarborGame.Arg("-harbor-insect-flight") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_INSECT_ROUTE mode={mode} seasons=true rain=true dusk=true midnight=true startled=true species=3 journal=true sounds=true reload=true dawn=true");
        }

        static Vector3 FlatInsectPoint(Vector3 p) => new(p.x, 0, p.z);

        IEnumerator SetInsectTime(int day, int hour, int minute)
        {
            game.State.day = day;
            game.State.minutesSinceDawn = hour * 60 + minute - FarmClock.Dawn;
            game.World.Refresh(game.State);
            HarborSceneLooks.SetFarmTime(hour * 60 + minute);
            yield return null;
            yield return null;
        }

        IEnumerator ObserveInsect(InsectActor actor, Vector3 stance, string still = null)
        {
            var point = FlatInsectPoint(actor.Position);
            game.Warp(point + stance * 1.16f);
            game.Player.rotation = Quaternion.LookRotation(FlatInsectPoint(actor.Position - game.Player.position));
            Need(game.World.Insects.Aim(game.State, game.Player.position, game.Player.forward) == actor,
                "the player can face " + actor.Site.id);
            int swishes = game.World.Sound.Count(HarborCue.NetSwish);
            int notes = game.World.Sound.Count(HarborCue.InsectSeen);
            Need(game.TryNetInsect() && game.CatchingInsect, "the net action performs the swing at " + actor.Site.id);
            yield return null;
            yield return null;
            if (still != null && CaptureRequested(still)) InsectPortrait(still, actor);
            double deadline = Time.realtimeSinceStartupAsDouble + 3;
            while (game.CatchingInsect && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            Need(!game.CatchingInsect && game.State.VisitedInsect(actor.Site) &&
                game.World.Sound.Count(HarborCue.NetSwish) == swishes + 1 &&
                game.World.Sound.Count(HarborCue.InsectSeen) == notes + 1,
                "a completed net swing registers exactly one catch and plays its sounds at " + actor.Site.id);
        }

        void VerifyInsectBook() =>
            Need(game.State.InsectsSeen(Apricot) == 1 && game.State.InsectsSeen(Blue) == 1 &&
                game.State.InsectsSeen(Firefly) == 1, "one observation of each species is recorded");

        void InsectPortrait(string name, InsectActor actor)
        {
            var eye = game.World.View;
            var transform = eye.transform;
            var position = transform.position;
            var rotation = transform.rotation;
            float size = eye.orthographicSize;
            try
            {
                eye.orthographicSize = 1.58f;
                var view = Quaternion.LookRotation(new Vector3(-.33f, -.54f, .79f));
                var point = Vector3.Lerp(game.Player.position + Vector3.up * .90f, actor.Position, .59f);
                transform.SetPositionAndRotation(point - view * Vector3.forward * 13f, view);
                WriteCameraPicture(eye, name);
            }
            finally
            {
                eye.orthographicSize = size;
                transform.SetPositionAndRotation(position, rotation);
            }
        }

        IEnumerator JournalPicture()
        {
            const string name = "InsectJournal";
            if (!CaptureRequested(name)) yield break;
            yield return rendered;
            yield return rendered;
            var eye = game.World.View;
            var canvas = GameObject.Find("Harbor HUD")?.GetComponent<Canvas>();
            if (!canvas) yield break;
            var mode = canvas.renderMode;
            try
            {
                canvas.renderMode = RenderMode.ScreenSpaceCamera;
                canvas.worldCamera = eye;
                canvas.planeDistance = eye.nearClipPlane + .15f;
                Canvas.ForceUpdateCanvases();
                WriteCameraPicture(eye, name);
            }
            finally
            {
                canvas.renderMode = mode;
                canvas.worldCamera = null;
                Canvas.ForceUpdateCanvases();
            }
        }

        void MeasureInsectFlight()
        {
            const int phases = 8, samples = 1440, fps = 60;
            const float radius = .60f, lift = .14f;
            foreach (bool byVibe in new[]{ true, false })
            {
                float maximumSpeed = 0f, maximumBreach = 0f, minimumPause = float.PositiveInfinity;
                for (int phaseIndex = 0; phaseIndex < phases; phaseIndex++)
                {
                    float phase = 2f * Mathf.PI * phaseIndex / phases;
                    var previous = Sample(0f);
                    int pause = 0, longest = 0;
                    for (int frame = 1; frame <= samples; frame++)
                    {
                        var p = Sample(frame / (float)fps);
                        float horizontal = new Vector2(p.x, p.z).magnitude;
                        float speed = Vector3.Distance(previous, p) * fps;
                        maximumSpeed = Mathf.Max(maximumSpeed, speed);
                        maximumBreach = Mathf.Max(maximumBreach, Mathf.Max(horizontal - radius, Mathf.Abs(p.y) - lift));
                        pause = speed < .12f ? pause + 1 : 0;
                        longest = Mathf.Max(longest, pause);
                        previous = p;
                    }
                    minimumPause = Mathf.Min(minimumPause, longest / (float)fps);

                    Vector3 Sample(float t) => byVibe ? InsectFlightVibe.Offset(t, phase, radius, lift)
                        : InsectFlightSpec.Offset(t, phase, radius, lift);
                }
                Need(maximumBreach <= .0001f, "flight stays within the picking envelope");
                if (!byVibe) Need(maximumSpeed < 1.45f && minimumPause >= .65f, "spec flight gives a readable catching window");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_INSECT_FLIGHT mode={(byVibe ? "vibe" : "spec")} poses={phases * (samples + 1)} maxSpeed={maximumSpeed:F3} shortestSlowWindow={minimumPause:F3} breach={maximumBreach:F5}"));
            }
        }
    }
}
