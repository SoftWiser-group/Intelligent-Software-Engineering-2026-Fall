using System;
using UnityEngine;

namespace SproutHarbor
{
    internal enum CharacterFinishMode { Original, Vibe, Spec }

    public sealed partial class HarborGame
    {
        const string CharacterFinishPreference = "harbor.character-finish";
        CharacterFinishMode preferredCharacterFinish = CharacterFinishMode.Spec;
        internal CharacterFinishMode CharacterFinish { get; private set; }

        void ConfigureCharacterFinish(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-character-finish"), true, out CharacterFinishMode requested)
                && Enum.IsDefined(typeof(CharacterFinishMode), requested))
            {
                if (requested != CharacterFinishMode.Original) preferredCharacterFinish = requested;
                SetCharacterFinish(requested);
                return;
            }

            var mode = !baseline && (isolatedRun || PlayerPrefs.GetInt(CharacterFinishPreference, 1) != 0)
                ? preferredCharacterFinish : CharacterFinishMode.Original;
            SetCharacterFinish(mode);
        }

        internal void SetCharacterFinish(CharacterFinishMode mode)
        {
            CharacterFinish = mode;
            HarborSceneLooks.SetCharacterFinish(mode);
        }

        internal void ToggleCharacterFinish()
        {
            bool on = CharacterFinish == CharacterFinishMode.Original;
            SetCharacterFinish(on ? preferredCharacterFinish : CharacterFinishMode.Original);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(CharacterFinishPreference, on ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
