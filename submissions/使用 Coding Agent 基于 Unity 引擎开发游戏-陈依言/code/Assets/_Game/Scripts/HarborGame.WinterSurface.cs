using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string WinterSurfacePreference = "harbor.winter-surface";

        void ConfigureWinterSurface(bool baseline)
        {
            World.WinterSurface.Select(Arg("-harbor-snow") switch
            {
                "vibe" => WinterSurfaceMode.Vibe,
                "spec" => WinterSurfaceMode.Spec,
                "off" => WinterSurfaceMode.Off,
                _ => !baseline && (isolatedRun || PlayerPrefs.GetInt(WinterSurfacePreference, 1) != 0)
                    ? WinterSurfaceMode.Spec : WinterSurfaceMode.Off
            });
        }

        internal void ToggleWinterSurface()
        {
            bool enabled = World.WinterSurface.Mode == WinterSurfaceMode.Off;
            World.WinterSurface.Select(enabled ? WinterSurfaceMode.Spec : WinterSurfaceMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(WinterSurfacePreference, enabled ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
