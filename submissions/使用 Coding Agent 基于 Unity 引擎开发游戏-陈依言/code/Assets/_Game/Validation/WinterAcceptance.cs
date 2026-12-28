using System;
using System.Collections;
using System.Diagnostics;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using Debug = UnityEngine.Debug;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckWinter()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use a 1600x900 player window for winter");
            var world = game.World;
            var winter = world.WinterSurface;
            Need(game.State.day == FarmCalendar.FirstDayOfWinter - 1 &&
                winter.Mode == WinterSurfaceMode.Spec && !winter.Covered && !winter.RoofVisible,
                "Start from an old autumn save in the default detailed graphics");
            yield return SleepAndCheckMorning();
            Need(game.State.day == FarmCalendar.FirstDayOfWinter && winter.Covered && winter.RoofVisible,
                "Sleeping into winter should put a snow layer on the farm");

            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            game.Warp(new Vector3(-1.29f, 0, -6.76f));
            yield return WalkToRanch(new Vector3(-1.20f, 0, -4.07f));
            Need(winter.Steps >= 3 && winter.LastStep.z > -5.1f, "Moving boots did not stamp the snow texture");
            int steps = winter.Steps;

            game.SelectSceneLook("wuthering", remember: false);
            game.OpenLookMenu();
            yield return ClickVisible("冬季积雪");
            Need(winter.Mode == WinterSurfaceMode.Off && !winter.RoofVisible, "The snow control did not remove the cover");
            yield return ClickVisible("恢复精细画质");
            Need(winter.Mode == WinterSurfaceMode.Spec && winter.RoofVisible &&
                HarborSceneLooks.Current.id == "wuthering" && winter.Steps == steps,
                "Restore detailed quality should restore snow and keep the current look");
            game.SelectSceneLook("storybook", remember: false);
            game.Hud.Close();
            CompareWinterFrames();
            yield return SleepAndCheckMorning();
            Need(game.State.day == FarmCalendar.FirstDayOfWinter + 1 && winter.Steps == 0 && winter.RoofVisible,
                "Old tracks should clear at dawn while winter continues");
            Debug.Log($"SPROUT_WINTER_ROUTE day={game.State.day} steps={steps} roof=true switch=true dawnCleared=true");
        }

        void CompareWinterFrames()
        {
            var winter = game.World.WinterSurface;
            var eye = game.World.View;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            Vector3 cameraPosition = eye.transform.position;
            Quaternion cameraRotation = eye.transform.rotation;
            float size = eye.orthographicSize;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var request = new RenderPipeline.StandardRequest { destination = target };
            Need(RenderPipeline.SupportsRenderRequest(eye, request), "The camera cannot capture winter");
            var originalTarget = RenderTexture.active;
            bool oldCanvas = canvas.enabled;
            bool oldGame = game.enabled;
            game.enabled = canvas.enabled = false;

            double Render(string photo = null)
            {
                long start = Stopwatch.GetTimestamp();
                RenderPipeline.SubmitRenderRequest(eye, request);
                RenderTexture.active = target;
                reader.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                double elapsed = (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;
                if (photo != null && CaptureRequested(photo)) SavePlayerPicture(photo, reader, true);
                return elapsed;
            }

            void Frame(Vector3 focus, Vector3 angle, float zoom)
            {
                Vector3 direction = angle.normalized;
                eye.transform.SetPositionAndRotation(focus + direction * 20f, Quaternion.LookRotation(-direction));
                eye.orthographicSize = zoom;
            }

            try
            {
                Frame(new Vector3(-1.95f, .72f, -.33f), new Vector3(.46f, .72f, -1f), 5.72f);
                winter.Select(WinterSurfaceMode.Off);
                Render("Winter-Off");
                var bare = reader.GetPixels32();
                winter.Select(WinterSurfaceMode.Vibe);
                Render("Winter-Vibe");
                var vibe = reader.GetPixels32();
                winter.Select(WinterSurfaceMode.Spec);
                Render("Winter-Spec");
                var spec = reader.GetPixels32();
                int vibePainted = WinterDelta(bare, vibe);
                int specPainted = WinterDelta(bare, spec);
                int different = WinterDelta(vibe, spec);
                Need(vibePainted > 10000 && specPainted > 10000 && different > 3000, "Both treatments should visibly cover winter surfaces");

                if (HarborGame.Flag("-harbor-winter-timing"))
                {
                    for (int round = 0; round < 4; round++)
                    for (int order = 0; order < 3; order++)
                    {
                        var mode = (WinterSurfaceMode)(round % 2 == 0 ? order : 2 - order);
                        winter.Select(mode);
                        Render();
                        var samples = new[] { Render(), Render(), Render(), Render(), Render() };
                        Array.Sort(samples);
                        Debug.Log(FormattableString.Invariant(
                            $"SPROUT_WINTER_TIMING round={round + 1} mode={mode} renderReadbackMs={samples[2]:F3}"));
                    }
                }

                winter.Select(WinterSurfaceMode.Spec);
                Frame(new Vector3(-1.20f, .25f, -5.30f), new Vector3(.44f, .84f, -1f), 1.65f);
                int shaderState = Shader.PropertyToID("_HarborWinterParams");
                Vector4 enabled = Shader.GetGlobalVector(shaderState);
                Shader.SetGlobalVector(shaderState, new Vector4(enabled.x, enabled.y, 0, enabled.w));
                Render();
                var untracked = reader.GetPixels32();
                Shader.SetGlobalVector(shaderState, enabled);
                Render("Winter-Tracks");
                int tracks = WinterDelta(untracked, reader.GetPixels32());
                Need(tracks > 90, "The footprints should visibly darken snow at the walking site");
                Debug.Log($"SPROUT_WINTER_PIXELS vibe={vibePainted} spec={specPainted} differences={different} tracks={tracks}");
            }
            finally
            {
                winter.Select(WinterSurfaceMode.Spec);
                eye.transform.SetPositionAndRotation(cameraPosition, cameraRotation);
                eye.orthographicSize = size;
                canvas.enabled = oldCanvas;
                game.enabled = oldGame;
                RenderTexture.active = originalTarget;
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
        }

        static int WinterDelta(Color32[] a, Color32[] b)
        {
            int total = 0;
            for (int i = 0; i < a.Length; i++)
            {
                if (Math.Abs(a[i].r - b[i].r) >= 12 || Math.Abs(a[i].g - b[i].g) >= 12 ||
                    Math.Abs(a[i].b - b[i].b) >= 12) total++;
            }
            return total;
        }
    }
}
