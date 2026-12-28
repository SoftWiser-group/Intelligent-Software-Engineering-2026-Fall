using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string GroundContactPreference = "harbor.ground-contact";
        GroundContactMode preferredGroundContact = GroundContactMode.Spec;

        void ConfigureGroundContact(bool baseline)
        {
            bool relief = Arg("-harbor-relief") switch
            {
                "original" => false,
                "on" => true,
                _ => !baseline
            };
            HarborSceneLooks.SetRelief(relief);
            if (Enum.TryParse(Arg("-harbor-ground-contact"), true, out GroundContactMode mode)
                && Enum.IsDefined(typeof(GroundContactMode), mode))
            {
                if (mode != GroundContactMode.Original) preferredGroundContact = mode;
                World.GroundContact.Select(mode);
                return;
            }
            if (!baseline && (isolatedRun || PlayerPrefs.GetInt(GroundContactPreference, 1) != 0))
                World.GroundContact.Select(preferredGroundContact);
        }

        internal void ToggleGroundContact()
        {
            var contact = World.GroundContact;
            bool on = contact.Mode == GroundContactMode.Original;
            contact.Select(on ? preferredGroundContact : GroundContactMode.Original);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(GroundContactPreference, on ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
