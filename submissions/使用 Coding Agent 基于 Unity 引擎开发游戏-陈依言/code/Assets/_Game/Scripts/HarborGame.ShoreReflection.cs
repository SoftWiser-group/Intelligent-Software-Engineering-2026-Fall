using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string ShoreReflectionPreference = "harbor.shore-reflection";
        ShoreReflectionMode preferredShoreReflection = ShoreReflectionMode.Spec;

        void ConfigureShoreReflection(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-shore-reflection"), true, out ShoreReflectionMode requested) &&
                Enum.IsDefined(typeof(ShoreReflectionMode), requested))
            {
                if (requested != ShoreReflectionMode.Off) preferredShoreReflection = requested;
                World.ShoreReflection.Select(requested);
                return;
            }
            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(ShoreReflectionPreference, 1) != 0))
                World.ShoreReflection.Select(preferredShoreReflection);
        }

        internal void ToggleShoreReflection()
        {
            var reflection = World.ShoreReflection;
            reflection.Select(reflection.Mode == ShoreReflectionMode.Off ? preferredShoreReflection : ShoreReflectionMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(ShoreReflectionPreference, reflection.Mode == ShoreReflectionMode.Off ? 0 : 1);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
