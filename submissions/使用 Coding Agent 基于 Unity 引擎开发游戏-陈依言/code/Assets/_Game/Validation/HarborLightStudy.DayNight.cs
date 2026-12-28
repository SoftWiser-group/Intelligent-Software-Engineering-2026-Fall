using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly int NightAmount = Shader.PropertyToID("_HarborNight");

        IEnumerator RunDayNightStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.Foreground.Enabled = false;
            game.Warp(new Vector3(-3.28f, 0, .42f));
            FrameSubject(new Vector3(-3.27f, .93f, 2.60f), new Vector3(.66f, .91f, -1.4f), 2.85f);

            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            canvas.enabled = false;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var measurements = new StringBuilder("view,clock_hour,night_weight,sun_intensity,shadow_strength,mean_y\n");
            try
            {
                Weather(false);
                Color32[] midday = null;
                foreach (var sample in new[] { ("morning", 7f), ("noon", 12.5f), ("dusk", 18.7f), ("night", 22f) })
                {
                    HarborSceneLooks.SetFarmTime(sample.Item2 * 60f);
                    yield return null;
                    var pixels = ReadFrame(target, reader, sample.Item1);
                    LogDayNight(measurements, sample.Item1, sample.Item2, pixels);
                    if (sample.Item1 == "noon") midday = pixels;
                    if (sample.Item1 != "night") continue;

                    int darker = 0;
                    for (int i = 0; i < pixels.Length; i++)
                        if (Luma(midday[i]) - Luma(pixels[i]) >= 1000) darker++;
                    Require(darker > pixels.Length / 3, $"The night pass did not dim the farm: {darker}");

                    Shader.SetGlobalFloat(NightAmount, 0);
                    var noWindows = ReadFrame(target, reader);
                    Shader.SetGlobalFloat(NightAmount, 1);
                    int litWindows = 0;
                    for (int i = 0; i < pixels.Length; i++)
                        if (Luma(pixels[i]) - Luma(noWindows[i]) >= 1000) litWindows++;
                    Require(litWindows > 220, $"The cottage has no visible lit panes: {litWindows}");
                    Debug.Log($"SPROUT_NIGHT_WINDOWS brighter_pixels={litWindows} night_darker_pixels={darker}");
                }

                Weather(true);
                game.SelectSceneLook("wuthering", false);
                Require(Shader.GetGlobalFloat(NightAmount) == 1f && game.World.RainVisible,
                    "Changing weather or the scene look reset the time of day");
                yield return null;
                var rain = ReadFrame(target, reader, "night-rain");
                LogDayNight(measurements, "night-rain", 22f, rain);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
                canvas.enabled = true;
            }
            File.WriteAllText(Path.Combine(path, "day-night-frames.csv"), measurements.ToString());

            game.SelectSceneLook("storybook", false);
            Weather(false);
            var legacy = JsonUtility.FromJson<FarmState>("{\"version\":1,\"day\":12}");
            legacy.Bind(game.State.crops);
            Require(legacy.day == 12 && FarmClock.DisplayMinute(legacy.minutesSinceDawn) == FarmClock.Dawn,
                "A farm saved before the clock should start at dawn on its saved date");
            int originalDay = game.State.day;
            game.State.minutesSinceDawn = 22f * 60f - FarmClock.Dawn + 37;
            game.Save();
            game.State.minutesSinceDawn = 0;
            game.Reload();
            var clock = GameObject.Find("Farm clock").GetComponent<Text>();
            Require(clock.text == "22:30" && game.State.day == originalDay &&
                Mathf.Approximately(game.State.minutesSinceDawn, 937) && Shader.GetGlobalFloat(NightAmount) == 1,
                "The saved evening time did not survive a reload");

            game.RouteInput = Vector2.zero;
            Time.timeScale = 1f;
            game.enabled = true;
            game.Hud.Open(ScreenPanel.Bag);
            float pausedMinute = game.State.minutesSinceDawn;
            yield return new WaitForSecondsRealtime(.26f);
            Require(game.State.minutesSinceDawn == pausedMinute, "The farm clock advanced in the basket menu");
            game.Hud.Close();

            game.State.minutesSinceDawn = 24 * 60 - FarmClock.Dawn - .18f;
            yield return new WaitForSecondsRealtime(.36f);
            Require(game.State.minutesSinceDawn >= 24 * 60 - FarmClock.Dawn && game.State.day == originalDay &&
                clock.text == "00:00", "Midnight must keep the current farm date until sleeping");

            var plot = game.State.plots[0];
            plot.tilled = true;
            plot.wet = true;
            plot.sprinkler = false;
            plot.crop = game.State.fieldCrops[0].id;
            plot.nights = 0;
            game.State.minutesSinceDawn = FarmClock.DayLength - .18f;
            yield return new WaitForSecondsRealtime(.24f);
            Require(game.Resting, "The farm did not start the bedtime transition");
            for (int frame = 0; game.Resting && frame < 180; frame++) yield return null;
            Require(!game.Resting && game.State.day == originalDay + 1 && plot.nights == 1 &&
                game.State.minutesSinceDawn < 1f && clock.text == "07:00" &&
                Shader.GetGlobalFloat(NightAmount) == 0f, "Bedtime did not settle one night and restore morning");
            game.Reload();
            Require(game.State.day == originalDay + 1 && game.State.plots[0].nights == 1 &&
                game.State.minutesSinceDawn >= 0f && game.State.minutesSinceDawn < 1f,
                "Morning did not persist as one overnight transaction");
            Debug.Log($"SPROUT_DAY_CLOCK reload=22:30 paused=true midnight_same_day=true new_day={game.State.day} crop_nights=1 clock={clock.text}");
        }

        void LogDayNight(StringBuilder measurements, string name, float hour, Color32[] pixels)
        {
            long total = 0;
            foreach (var pixel in pixels) total += Luma(pixel);
            measurements.AppendLine(FormattableString.Invariant(
                $"{name},{hour:F2},{Shader.GetGlobalFloat(NightAmount):F3},{sun.intensity:F3},{sun.shadowStrength:F3},{total / (100.0 * pixels.Length):F3}"));
        }
    }
}
