using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string ShelterLightPreference = "harbor.shelter-light";
        const ShelterLightMode DefaultShelterLight = ShelterLightMode.Spec;
        ShelterLightMode preferredShelterLight = ShelterLightMode.Spec;

        void ConfigureShelterLight(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-shelter-light"), true, out ShelterLightMode requested)
                && Enum.IsDefined(typeof(ShelterLightMode), requested))
            {
                if (requested != ShelterLightMode.Off) preferredShelterLight = requested;
                World.ShelterLight.Select(requested);
                return;
            }

            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(ShelterLightPreference, 1) != 0))
                World.ShelterLight.Select(DefaultShelterLight);
        }

        internal void ToggleShelterLight()
        {
            var lighting = World.ShelterLight;
            lighting.Select(lighting.Mode == ShelterLightMode.Off ? preferredShelterLight : ShelterLightMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(ShelterLightPreference, lighting.Mode == ShelterLightMode.Off ? 0 : 1);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
