using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string CharacterLinePreference = "harbor.character-lines";
        CharacterLineMode preferredCharacterLines = CharacterLineMode.Spec;

        void ConfigureCharacterLines(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-character-lines"), true, out CharacterLineMode requested)
                && Enum.IsDefined(typeof(CharacterLineMode), requested))
            {
                if (requested != CharacterLineMode.Off) preferredCharacterLines = requested;
                World.CharacterLines.Select(requested);
                return;
            }
            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(CharacterLinePreference, 1) != 0))
                World.CharacterLines.Select(preferredCharacterLines);
        }

        internal void ToggleCharacterLines()
        {
            var lines = World.CharacterLines;
            bool nowOn = lines.Mode == CharacterLineMode.Off;
            lines.Select(nowOn ? preferredCharacterLines : CharacterLineMode.Off);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(CharacterLinePreference, nowOn ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
