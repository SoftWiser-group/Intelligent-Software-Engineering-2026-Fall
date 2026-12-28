using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string NightGlowPreference = "harbor.night-glow";

        static HarborGlowMode DefaultNightGlow =>
            Application.isMobilePlatform ? HarborGlowMode.Vibe : HarborGlowMode.Spec;

        void ConfigureNightGlow(bool baseline)
        {
            World.NightGlow.Select(Arg("-harbor-glow") switch
            {
                "off" => HarborGlowMode.Off,
                "vibe" => HarborGlowMode.Vibe,
                "spec" => HarborGlowMode.Spec,
                _ => !baseline && (isolatedRun || PlayerPrefs.GetInt(NightGlowPreference, 1) != 0)
                    ? DefaultNightGlow : HarborGlowMode.Off
            });
        }

        internal void ToggleNightGlow()
        {
            var glow = World.NightGlow;
            bool enable = glow.Mode == HarborGlowMode.Off;
            glow.Select(enable ? DefaultNightGlow : HarborGlowMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(NightGlowPreference, enable ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
