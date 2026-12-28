using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string MeadowGrassPreference = "harbor.meadow-grass";
        MeadowGrassMode preferredMeadowGrass = MeadowGrassMode.Layered;

        void ConfigureMeadowGrass(bool baseline)
        {
            var grass = World.MeadowGrass;
            if (Enum.TryParse(Arg("-harbor-meadow-grass"), true, out MeadowGrassMode requested) &&
                Enum.IsDefined(typeof(MeadowGrassMode), requested))
            {
                if (requested != MeadowGrassMode.Off) preferredMeadowGrass = requested;
                grass.Select(requested);
                return;
            }

            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(MeadowGrassPreference, 1) != 0))
                grass.Select(preferredMeadowGrass);
        }

        internal void ToggleMeadowGrass()
        {
            var grass = World.MeadowGrass;
            grass.Select(grass.Mode == MeadowGrassMode.Off ? preferredMeadowGrass : MeadowGrassMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(MeadowGrassPreference, grass.Mode == MeadowGrassMode.Off ? 0 : 1);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
