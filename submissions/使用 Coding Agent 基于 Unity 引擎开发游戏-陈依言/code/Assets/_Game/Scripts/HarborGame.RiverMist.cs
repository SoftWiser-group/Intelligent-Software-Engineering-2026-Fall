using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string RiverMistPreference = "harbor.river-mist";
        const RiverMistMode DefaultRiverMist = RiverMistMode.Spec;
        RiverMistMode preferredRiverMist = RiverMistMode.Spec;

        void ConfigureRiverMist(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-river-mist"), true, out RiverMistMode requested) &&
                Enum.IsDefined(typeof(RiverMistMode), requested))
            {
                if (requested != RiverMistMode.Off) preferredRiverMist = requested;
                World.RiverMist.Mode = requested;
                return;
            }

            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(RiverMistPreference, 1) != 0))
                World.RiverMist.Mode = DefaultRiverMist;
        }

        internal void ToggleRiverMist()
        {
            var mist = World.RiverMist;
            mist.Mode = mist.Mode == RiverMistMode.Off ? preferredRiverMist : RiverMistMode.Off;
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(RiverMistPreference, mist.Mode == RiverMistMode.Off ? 0 : 1);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
