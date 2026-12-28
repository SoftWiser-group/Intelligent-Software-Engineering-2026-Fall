using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string WindowLightPreference = "harbor.cottage-window";
        WindowLightMode preferredWindowLight = WindowLightMode.Spec;

        void ConfigureWindowLight(bool baseline)
        {
            var window = World.Cottage.WindowLight;
            window.Mode = Arg("-harbor-window-light") switch
            {
                "off" => WindowLightMode.Off,
                "vibe" => WindowLightMode.Vibe,
                "spec" => WindowLightMode.Spec,
                _ => !baseline && (isolatedRun || PlayerPrefs.GetInt(WindowLightPreference, 1) != 0)
                    ? WindowLightMode.Spec : WindowLightMode.Off
            };
            if (window.Mode != WindowLightMode.Off) preferredWindowLight = window.Mode;
        }

        internal void ToggleWindowLight()
        {
            var window = World.Cottage.WindowLight;
            bool enable = window.Mode == WindowLightMode.Off;
            window.Mode = enable ? preferredWindowLight : WindowLightMode.Off;
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(WindowLightPreference, enable ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
