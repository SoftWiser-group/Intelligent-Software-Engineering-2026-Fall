using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace SproutHarbor
{
    [DefaultExecutionOrder(1000)]
    public sealed class HarborVideoDemo : MonoBehaviour
    {
        const int Fps = 30;
        const int JpgQuality = 82;

        static readonly string[] AllClips = { "render", "daynight", "weather", "seasons" };
        static readonly string[] LookIds =
        {
            "storybook", "endfield", "genshin", "wuthering", "planet-vibe", "planet-spec"
        };

        HarborGame game;
        Camera eye;
        HarborStudyPointer pointer;
        WaitForEndOfFrame rendered;
        Canvas hudCanvas;
        string rootDir;
        bool overrideCamera;
        Vector3 camSubject, camAngle;
        float camSize;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void StartIfRequested()
        {
            if (!HarborGame.Flag("-harbor-video-demo")) return;
            var game = FindFirstObjectByType<HarborGame>();
            if (!game || game.World == null)
            {
                Debug.LogError("SPROUT_VIDEO_DEMO_FAILED missing HarborGame");
                Application.Quit(2);
                return;
            }
            game.gameObject.AddComponent<HarborVideoDemo>();
        }

        void LateUpdate()
        {
            if (!overrideCamera || !eye) return;
            Vector3 dir = camAngle.normalized;
            eye.transform.SetPositionAndRotation(camSubject + dir * 20f, Quaternion.LookRotation(-dir));
            eye.orthographicSize = camSize;
        }

        IEnumerator Start()
        {
            Application.runInBackground = true;
            Application.targetFrameRate = -1;
            QualitySettings.vSyncCount = 0;
            Time.captureFramerate = Fps;

            game = GetComponent<HarborGame>();
            eye = game.World.View;
            rendered = new WaitForEndOfFrame();
            pointer = gameObject.AddComponent<HarborStudyPointer>();
            game.SetShowcaseControl(pointer);

            // Relabel look button cleanly and collapse redundant tutorial/prompt clutter when UI is visible.
            var hudObj = GameObject.Find("Harbor HUD");
            if (hudObj)
            {
                hudCanvas = hudObj.GetComponent<Canvas>();
                foreach (var hideName in new[] { "早市便笺", "Controls", "Action prompt", "Market note" })
                {
                    var node = hudObj.transform.Find("Field HUD/" + hideName);
                    if (node) node.localScale = Vector3.zero;
                }
                var lookNode = hudObj.transform.Find("Field HUD/画风");
                if (lookNode)
                {
                    var label = lookNode.GetComponentInChildren<UnityEngine.UI.Text>(true);
                    if (label) label.text = "渲染";
                }
            }

            rootDir = HarborGame.Arg("-harbor-video-dir") ?? HarborGame.Arg("-harbor-video-demo");
            if (string.IsNullOrEmpty(rootDir) || rootDir.StartsWith("-", StringComparison.Ordinal))
                rootDir = Path.Combine(Application.temporaryCachePath, "harbor-video-demo");
            Directory.CreateDirectory(rootDir);

            string requested = HarborGame.Arg("-harbor-video-clips");
            var clips = string.IsNullOrWhiteSpace(requested)
                ? new HashSet<string>(AllClips, StringComparer.OrdinalIgnoreCase)
                : new HashSet<string>(requested.Split(','), StringComparer.OrdinalIgnoreCase);

            var routine = RunClips(clips);
            while (true)
            {
                bool more;
                try { more = routine.MoveNext(); }
                catch (Exception ex)
                {
                    Debug.LogException(ex);
                    Cleanup();
                    Application.Quit(2);
                    yield break;
                }
                if (!more) break;
                yield return routine.Current;
            }

            Cleanup();
            Debug.Log($"SPROUT_VIDEO_DEMO_DONE dir={rootDir}");
            Application.Quit(0);
        }

        void Cleanup()
        {
            Time.captureFramerate = 0;
            overrideCamera = false;
            if (game)
            {
                game.ShowcaseDestination = null;
                game.RouteSprint = false;
                game.SetShowcaseControl(null);
            }
        }

        void SetHudVisible(bool visible)
        {
            if (hudCanvas) hudCanvas.enabled = visible;
        }

        IEnumerator RunClips(HashSet<string> clips)
        {
            if (clips.Contains("render")) yield return RecordRenderClip();
            if (clips.Contains("daynight")) yield return RecordDayNightClip();
            if (clips.Contains("weather")) yield return RecordWeatherClip();
            if (clips.Contains("seasons")) yield return RecordSeasonsClip();
        }

        void SetEnvironment(int day, float hour, string lookId, bool stylized = true)
        {
            HarborLighting.Apply(stylized);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.State.day = day;
            bool raining = FarmCalendar.On(day).Rain;
            if (game.State.plots != null)
            {
                for (int i = 0; i < game.State.plots.Length; i++)
                {
                    var p = game.State.plots[i];
                    if (p != null && p.tilled) p.wet = raining || i == 6;
                }
            }
            game.State.minutesSinceDawn = Mathf.Clamp(hour * 60f - FarmClock.Dawn, 0f, FarmClock.DayLength - 120f);
            game.World.Refresh(game.State, beganNewDay: true);
            game.SelectSceneLook(lookId, remember: false);
            HarborSceneLooks.SetFarmTime(FarmClock.Dawn + game.State.minutesSinceDawn);
            game.Hud.Refresh();
        }

        void SetTimeHour(float hour)
        {
            game.State.minutesSinceDawn = Mathf.Clamp(hour * 60f - FarmClock.Dawn, 0f, FarmClock.DayLength - 90f);
            HarborSceneLooks.SetFarmTime(FarmClock.Dawn + game.State.minutesSinceDawn);
            game.Hud.RefreshClock();
        }

        void Frame(Vector3 subject, Vector3 angle, float size)
        {
            overrideCamera = true;
            camSubject = subject;
            camAngle = angle;
            camSize = size;
            LateUpdate();
        }

        void WalkTo(Vector3 target, bool sprint = false)
        {
            game.RouteSprint = sprint;
            game.ShowcaseDestination = target;
        }

        void StopWalk(Vector3 faceTarget)
        {
            game.ShowcaseDestination = null;
            game.RouteSprint = false;
            Vector3 look = new(faceTarget.x - game.Player.position.x, 0f, faceTarget.z - game.Player.position.z);
            if (look.sqrMagnitude > 0.001f)
                game.Player.rotation = Quaternion.LookRotation(look);
        }

        void CaptureFrame(string clipDir, int frameIndex)
        {
            var tex = ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                byte[] jpg = tex.EncodeToJPG(JpgQuality);
                File.WriteAllBytes(Path.Combine(clipDir, $"{frameIndex:D5}.jpg"), jpg);
            }
            finally
            {
                Destroy(tex);
            }
        }

        string PrepareClipDir(string name)
        {
            string dir = Path.Combine(rootDir, name);
            if (Directory.Exists(dir)) Directory.Delete(dir, true);
            Directory.CreateDirectory(dir);
            return dir;
        }

        IEnumerator RecordRenderClip()
        {
            string dir = PrepareClipDir("render");
            int idx = 0;

            SetHudVisible(false);
            game.World.Foreground.Enabled = true;
            game.World.Orchard.SetMode(HarborOrchard.DefaultMode);
            game.Warp(new Vector3(-2.65f, 0f, -1.05f));
            SetEnvironment(28, 9.5f, "storybook", stylized: true);

            Vector3 angleA = new(6.4f, 12.5f, -15f);
            Vector3 angleB = new(8.2f, 11.4f, -13.5f);

            // 1. Opening panoramic pan across farm, cottage and orchard (3.0s = 90f)
            WalkTo(new Vector3(-0.35f, 0f, -1.55f));
            for (int i = 0; i < 90; i++)
            {
                float u = Mathf.SmoothStep(0f, 1f, i / 89f);
                Frame(Vector3.Lerp(new Vector3(-2.2f, 0.72f, 0.9f), new Vector3(-0.55f, 0.70f, -0.45f), u),
                    Vector3.Lerp(angleA, angleB, u), Mathf.Lerp(5.85f, 4.35f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // 2. Natural base vs stylized lighting closeup (3.6s = 108f)
            StopWalk(new Vector3(0.4f, 0f, -1.2f));
            HarborLighting.Apply(false);
            for (int i = 0; i < 54; i++)
            {
                float u = Mathf.SmoothStep(0f, 1f, i / 53f);
                Frame(new Vector3(-0.6f, 0.68f, -0.55f), Vector3.Lerp(angleB, angleA, u * 0.5f), Mathf.Lerp(4.35f, 4.10f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }
            HarborLighting.Apply(true);
            for (int i = 0; i < 54; i++)
            {
                float u = Mathf.SmoothStep(0f, 1f, i / 53f);
                Frame(Vector3.Lerp(new Vector3(-0.6f, 0.68f, -0.55f), new Vector3(0.5f, 0.68f, -0.25f), u), angleA, Mathf.Lerp(4.10f, 4.65f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // 3. Cycle all 6 lighting presets while walking along the river shore (13.0s = 390f)
            Vector3[] waypoints =
            {
                new(1.55f, 0f, -0.35f),
                new(3.10f, 0f, 0.75f),
                new(1.90f, 0f, 1.35f),
                new(0.25f, 0f, 0.55f),
                new(-1.35f, 0f, -0.30f),
                new(-0.30f, 0f, -1.20f)
            };
            Vector3 panStart = new(0.55f, 0.72f, 0.10f);
            Vector3 panEnd = new(2.15f, 0.68f, 0.85f);
            for (int s = 0; s < LookIds.Length; s++)
            {
                game.SelectSceneLook(LookIds[s], remember: false);
                WalkTo(waypoints[s]);
                for (int f = 0; f < 65; f++)
                {
                    float g = (s * 65 + f) / 389f;
                    float swing = Mathf.Sin(g * Mathf.PI);
                    Frame(Vector3.Lerp(panStart, panEnd, swing),
                        Vector3.Lerp(angleA, new Vector3(5.2f, 11.8f, -14.8f), swing),
                        Mathf.Lerp(4.75f, 5.25f, swing));
                    yield return rendered;
                    CaptureFrame(dir, idx++);
                }
            }
            Debug.Log($"SPROUT_VIDEO_CLIP_DONE name=render frames={idx}");
        }

        IEnumerator RecordDayNightClip()
        {
            string dir = PrepareClipDir("daynight");
            int idx = 0;

            SetHudVisible(true);
            game.World.Foreground.Enabled = false;
            game.Warp(new Vector3(-2.45f, 0f, -0.60f));
            game.SelectTool(GardenTool.Pick);
            SetEnvironment(28, 7.2f, "storybook", stylized: true);

            // Dawn -> Morning radish harvest -> Afternoon walk -> Dusk/Night riverside fishing & lantern courtyard (22.0s = 660f)
            bool reeled = false;
            for (int i = 0; i < 660; i++)
            {
                float t = i / 659f;
                float hour;
                if (t < 0.28f)
                    hour = Mathf.Lerp(7.2f, 12.8f, t / 0.28f);
                else if (t < 0.60f)
                    hour = Mathf.Lerp(12.8f, 18.8f, (t - 0.28f) / 0.32f);
                else
                    hour = Mathf.Lerp(18.8f, 22.3f, (t - 0.60f) / 0.40f);
                SetTimeHour(hour);

                // Morning gameplay: pull ripe radishes on the field while morning shadows move
                if (i == 18)
                {
                    StopWalk(HarborWorld.Center(4));
                    game.BeginWork(4);
                }
                else if (i == 52)
                {
                    WalkTo(new Vector3(-0.56f, 0f, -1.25f));
                }
                else if (i == 82)
                {
                    StopWalk(HarborWorld.Center(5));
                    game.BeginWork(5);
                }
                // Walk east across the harbor toward riverside fishing spot as sunset arrives
                else if (i == 120)
                {
                    WalkTo(new Vector3(4.20f, 0f, -0.20f), sprint: true);
                }
                else if (i == 240)
                {
                    WalkTo(new Vector3(7.02f, 0f, -0.85f), sprint: true);
                }
                else if (i == 330)
                {
                    game.Warp(new Vector3(7.02f, 0f, -0.85f));
                    StopWalk(new Vector3(10.60f, 0f, -0.18f));
                    game.SelectTool(GardenTool.Fish);
                    game.Interact();
                }

                // Reel in cleanly if a bite arrives at dusk/night, or wait a bit past 450 then return framing toward glowing village
                if (!reeled && game.ActiveCast != null && game.ActiveCast.Phase == FishingPhase.Bite)
                {
                    game.Interact();
                    reeled = true;
                }

                // Camera choreography: cottage+fields at dawn -> track across stall & sunset fishing -> wide glowing night harbor
                Vector3 subj, ang;
                float size;
                if (i < 240)
                {
                    float u = Mathf.SmoothStep(0f, 1f, i / 239f);
                    subj = Vector3.Lerp(new Vector3(-2.35f, 0.85f, 1.35f), new Vector3(1.60f, 0.80f, 0.80f), u);
                    ang = new Vector3(0.60f, 0.88f, -1.36f);
                    size = Mathf.Lerp(4.25f, 4.95f, u);
                }
                else if (i < 490)
                {
                    float u = Mathf.SmoothStep(0f, 1f, (i - 240) / 249f);
                    subj = Vector3.Lerp(new Vector3(1.60f, 0.80f, 0.80f), new Vector3(7.50f, 0.60f, -0.20f), u);
                    ang = Vector3.Lerp(new Vector3(0.60f, 0.88f, -1.36f), new Vector3(0.45f, 0.78f, -1.35f), u);
                    size = Mathf.Lerp(4.95f, 3.85f, u);
                }
                else
                {
                    float u = Mathf.SmoothStep(0f, 1f, (i - 490) / 169f);
                    subj = Vector3.Lerp(new Vector3(7.50f, 0.60f, -0.20f), new Vector3(-0.95f, 0.88f, 1.55f), u);
                    ang = Vector3.Lerp(new Vector3(0.45f, 0.78f, -1.35f), new Vector3(0.62f, 0.88f, -1.38f), u);
                    size = Mathf.Lerp(3.85f, 5.15f, u);
                }
                Frame(subj, ang, size);
                yield return rendered;
                CaptureFrame(dir, idx++);
            }
            game.World.Foreground.Enabled = true;
            Debug.Log($"SPROUT_VIDEO_CLIP_DONE name=daynight frames={idx}");
        }

        IEnumerator RecordWeatherClip()
        {
            string dir = PrepareClipDir("weather");
            int idx = 0;

            SetHudVisible(true);
            game.World.Foreground.Enabled = false;
            game.State.Item("radish").seeds = Mathf.Max(game.State.Item("radish").seeds, 4);
            game.Warp(new Vector3(-1.68f, 0f, 1.32f));
            SetEnvironment(28, 10.5f, "storybook", stylized: true);

            Vector3 ang = new(0.60f, 0.88f, -1.35f);
            // 1. Clear morning farming: hoe cell 8 -> sow seed cell 8 -> water cell 0 (7.5s = 225f)
            game.SelectTool(GardenTool.Hoe);
            game.BeginWork(8);
            for (int i = 0; i < 225; i++)
            {
                if (i == 34)
                {
                    game.SelectTool(GardenTool.Seed);
                    game.BeginWork(8);
                }
                else if (i == 72)
                {
                    WalkTo(new Vector3(-2.35f, 0f, -1.68f), sprint: true);
                }
                else if (i == 160)
                {
                    StopWalk(HarborWorld.Center(0));
                    game.SelectTool(GardenTool.Water);
                    game.BeginWork(0);
                }

                float u = Mathf.SmoothStep(0f, 1f, i / 224f);
                Frame(Vector3.Lerp(new Vector3(-1.65f, 0.72f, 0.70f), new Vector3(-1.85f, 0.72f, -0.60f), u),
                    ang, Mathf.Lerp(3.75f, 4.05f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // 2. Sudden Summer Rain: rain streaks, wet darkened furrows, rainwear & puddle ripples while walking (10.5s = 315f)
            SetEnvironment(29, 13.5f, "wuthering", stylized: true);
            for (int i = 0; i < 315; i++)
            {
                if (i == 15) WalkTo(new Vector3(-2.45f, 0f, -1.55f));
                else if (i == 115) WalkTo(new Vector3(0.10f, 0f, -1.05f));
                else if (i == 220) WalkTo(new Vector3(-2.75f, 0f, 0.30f));

                float u = Mathf.SmoothStep(0f, 1f, i / 314f);
                Vector3 subj = Vector3.Lerp(new Vector3(-1.85f, 0.72f, -0.60f), new Vector3(-1.35f, 0.76f, 0.45f), u);
                Frame(subj, ang, Mathf.Lerp(4.05f, 4.50f, Mathf.Sin(u * Mathf.PI)));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // 3. Night Rain glow by cottage windows (4.0s = 120f)
            StopWalk(new Vector3(-3.5f, 0f, 2.5f));
            SetTimeHour(21.6f);
            game.SelectSceneLook("storybook", remember: false);
            for (int i = 0; i < 120; i++)
            {
                float u = Mathf.SmoothStep(0f, 1f, i / 119f);
                Frame(Vector3.Lerp(new Vector3(-2.85f, 0.90f, 1.85f), new Vector3(-3.35f, 0.92f, 2.30f), u),
                    new Vector3(0.66f, 0.91f, -1.4f), Mathf.Lerp(4.20f, 3.15f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }
            game.World.Foreground.Enabled = true;
            Debug.Log($"SPROUT_VIDEO_CLIP_DONE name=weather frames={idx}");
        }

        IEnumerator RecordSeasonsClip()
        {
            string dir = PrepareClipDir("seasons");
            int idx = 0;

            SetHudVisible(true);
            game.World.Foreground.Enabled = true;
            game.State.deliveryDay = 1;
            Vector3 wideAngle = new(0.46f, 0.72f, -1f);

            // Spring (Day 15, clear) + radish harvest (5.0s = 150f)
            game.Warp(new Vector3(-2.35f, 0f, -0.56f));
            SetEnvironment(15, 10.0f, "storybook", stylized: true);
            game.SelectTool(GardenTool.Pick);
            game.BeginWork(4);
            for (int i = 0; i < 150; i++)
            {
                if (i == 35) WalkTo(new Vector3(0.65f, 0f, -0.35f));
                float u = i / 149f;
                Frame(Vector3.Lerp(new Vector3(-2.0f, 0.72f, 0.1f), new Vector3(-0.6f, 0.72f, 0.1f), u), wideAngle, 5.45f);
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // Summer (Day 34, clear) + pumpkin harvest (5.0s = 150f)
            game.Warp(new Vector3(-1.35f, 0f, 0.56f));
            SetEnvironment(34, 11.5f, "storybook", stylized: true);
            game.SelectTool(GardenTool.Pick);
            game.BeginWork(9);
            for (int i = 0; i < 150; i++)
            {
                if (i == 35) WalkTo(new Vector3(1.25f, 0f, 1.05f));
                float u = i / 149f;
                Frame(Vector3.Lerp(new Vector3(-0.6f, 0.72f, 0.1f), new Vector3(0.55f, 0.72f, 0.45f), u), wideAngle, 5.55f);
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // Autumn (Day 67, golden hour) + harvest orange mandarins and walk cleanly around the trunk (6.0s = 180f)
            var tree = game.World.FruitTreeTransform("south-bank");
            Vector3 treeStand = tree.position + new Vector3(-0.84f, 0f, 0.60f);
            game.Warp(treeStand);
            SetEnvironment(67, 16.3f, "storybook", stylized: true);
            StopWalk(tree.position);
            game.Interact();
            for (int i = 0; i < 180; i++)
            {
                if (i == 55) WalkTo(new Vector3(0.35f, 0f, -7.15f));
                else if (i == 95) WalkTo(new Vector3(0.20f, 0f, -4.40f));
                float u = Mathf.SmoothStep(0f, 1f, i / 179f);
                Vector3 close = new(tree.position.x - 0.3f, 0.95f, tree.position.z + 0.3f);
                Vector3 wide = new(-1.20f, 0.75f, -3.20f);
                Frame(Vector3.Lerp(close, wide, u), wideAngle, Mathf.Lerp(3.15f, 5.50f, u));
                yield return rendered;
                CaptureFrame(dir, idx++);
            }

            // Winter (Day 87 = FirstDayOfWinter + 2, thick roof snow & long curved footprint trail!) (8.0s = 240f)
            game.Warp(new Vector3(-1.29f, 0f, -6.76f));
            SetEnvironment(FarmCalendar.FirstDayOfWinter + 2, 10.5f, "storybook", stylized: true);
            WalkTo(new Vector3(-1.20f, 0f, -4.05f));
            for (int i = 0; i < 240; i++)
            {
                if (i == 88) WalkTo(new Vector3(-2.95f, 0f, -2.35f));
                else if (i == 165) WalkTo(new Vector3(-4.20f, 0f, 0.25f));
                float u = Mathf.SmoothStep(0f, 1f, i / 239f);
                Vector3 subj = Vector3.Lerp(new Vector3(-1.25f, 0.45f, -5.6f), new Vector3(-2.20f, 0.70f, -1.2f), u);
                float size = Mathf.Lerp(3.35f, 5.65f, u);
                Frame(subj, wideAngle, size);
                yield return rendered;
                CaptureFrame(dir, idx++);
            }
            Debug.Log($"SPROUT_VIDEO_CLIP_DONE name=seasons frames={idx}");
        }
    }
}
