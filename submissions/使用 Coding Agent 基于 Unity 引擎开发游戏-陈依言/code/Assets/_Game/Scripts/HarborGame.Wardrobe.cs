using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        internal const float WardrobeZoom = 1.78f;
        internal Vector3 WardrobeCenter => Player.position + Vector3.up * .84f;
        Quaternion wardrobeFacing;

        internal void OpenWardrobe()
        {
            if (Hud.Panel != ScreenPanel.Home || !AtHomeUsePosition) return;

            wardrobeFacing = Player.rotation = Quaternion.LookRotation(Flat(-World.View.transform.forward));
            rig.ResetGait();
            rig.Tick(GardenTool.Pick, 0, -1f, 0);
            Hud.Open(ScreenPanel.Wardrobe);
        }

        internal void TurnWardrobe()
        {
            if (Hud.Panel != ScreenPanel.Wardrobe) return;
            wardrobeFacing = Quaternion.AngleAxis(90f, Vector3.up) * wardrobeFacing;
        }

        void TickWardrobe(float dt)
        {
            Player.rotation = Quaternion.RotateTowards(Player.rotation, wardrobeFacing, 400f * dt);
        }

        internal void ChooseOutfit(string selection)
        {
            if (Hud.Panel != ScreenPanel.Wardrobe || !AtHomeUsePosition ||
                !State.TryChooseOutfit(selection)) return;
            rig.RefreshAttire();
            Save();
            Hud.Open(ScreenPanel.Wardrobe);
        }
    }
}
