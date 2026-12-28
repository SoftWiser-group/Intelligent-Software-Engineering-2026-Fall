using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string NightLightsPreference = "harbor.night-lights";
        const HarborPracticalMode DefaultNightLights = HarborPracticalMode.Vibe;
        internal bool NightLightsEnabled => World.PracticalLights.Mode != HarborPracticalMode.Off;
        bool dayNightRuns;
        float nextLightUpdate;

        void ConfigureDayNight(bool fixedLighting)
        {
            World.PracticalLights.Mode = Arg("-harbor-practicals") switch
            {
                "off" => HarborPracticalMode.Off,
                "vibe" => HarborPracticalMode.Vibe,
                "spec" => HarborPracticalMode.Spec,
                _ => isolatedRun || PlayerPrefs.GetInt(NightLightsPreference, 1) != 0
                    ? DefaultNightLights : HarborPracticalMode.Off
            };
            dayNightRuns = !fixedLighting;
            ApplyFarmTime();
        }

        internal void ToggleNightLights()
        {
            World.PracticalLights.Mode = NightLightsEnabled ? HarborPracticalMode.Off : DefaultNightLights;
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(NightLightsPreference, NightLightsEnabled ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }

        void ApplyFarmTime()
        {
            if (dayNightRuns)
            {
                HarborSceneLooks.SetFarmTime(FarmClock.Dawn + State.minutesSinceDawn);
                nextLightUpdate = State.minutesSinceDawn + .5f;
            }
            Hud.RefreshClock();
        }

        // Called only while the player is in the field. Menus and the sleep transition pause the clock.
        bool AdvanceFarmClock(float seconds)
        {
            if (!dayNightRuns) return false;
            State.minutesSinceDawn = Mathf.Min(FarmClock.DayLength,
                State.minutesSinceDawn + seconds * FarmClock.MinutesPerSecond);
            if (State.minutesSinceDawn >= nextLightUpdate) ApplyFarmTime();
            Hud.RefreshClock();

            if (State.minutesSinceDawn < FarmClock.DayLength || State.day == int.MaxValue ||
                Working || ChargingWater || Placing) return false;

            restTransition = StartCoroutine(RestOvernight());
            return true;
        }
    }
}
