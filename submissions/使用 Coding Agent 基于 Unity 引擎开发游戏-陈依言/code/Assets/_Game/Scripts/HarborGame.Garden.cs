using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string GardenSnapPreference = "harbor.garden-snap";
        GardenItem gardenItem;
        Transform gardenGhost;
        MeshRenderer gardenFrame;
        Predicate<Vector3> canPlaceGarden;
        int gardenTurn;
        bool gardenSnap, useVibeAim;
        internal bool PlacingGarden => gardenGhost;
        internal bool GardenAimValid { get; private set; }
        internal Vector3 GardenAimPoint { get; private set; }

        void ConfigureGarden()
        {
            gardenSnap = isolatedRun || PlayerPrefs.GetInt(GardenSnapPreference, 1) != 0;
            useVibeAim = Arg("-harbor-garden-aim") == "vibe";
            useVibeCottage = Arg("-harbor-cottage-placement") == "vibe";
        }

        internal void BuyGarden(GardenFurniture definition)
        {
            if (Hud.Panel != ScreenPanel.Market || !State.BuyGarden(definition)) return;
            Save();
            Hud.Refresh();
            Hud.Open(ScreenPanel.Market);
            Hud.Toast(definition.label + "放进了竹篮");
        }

        internal void BeginGardenPlacement(GardenFurniture definition)
        {
            if (Resting || Working || Placing || Hud.Panel != ScreenPanel.Bag ||
                !definition.Allows(InsideCottage)) return;
            var item = State.FindGarden(definition.id, false);
            if (item == null) return;
            Hud.Close();
            gardenItem = item;
            gardenTurn = item.turn;
            (gardenGhost, gardenFrame) = World.CreateGardenPreview(definition, Player.position, State.day);
            canPlaceGarden = InsideCottage
                ? point => World.Cottage.CanPlace(definition, point, gardenTurn, useVibeCottage)
                : point => World.CanPlaceGarden(definition, point, gardenTurn);
            gardenGhost.gameObject.SetActive(false);
            Hud.ShowGardenPlacement(true);
            if (!InsideCottage) Hud.Toast("在屋旁或南边草坪摆放");
        }

        internal void ToggleGardenAlignment()
        {
            if (!PlacingGarden) return;
            gardenSnap = !gardenSnap;
            if (isolatedRun) return;
            PlayerPrefs.SetInt(GardenSnapPreference, gardenSnap ? 1 : 0);
            PlayerPrefs.Save();
        }

        internal void RotateGarden()
        {
            if (PlacingGarden) gardenTurn = (gardenTurn + 1) & 3;
        }

        internal bool AimGarden(Vector3 point, bool visible = true)
        {
            if (!PlacingGarden) return false;
            gardenGhost.gameObject.SetActive(visible);
            GardenAimValid = false;
            if (!visible) return false;
            point = Flat(point);
            var aim = point;
            GardenAimValid = !gardenSnap ? canPlaceGarden(point) :
                useVibeAim ? GardenAimVibe.TryAim(point, canPlaceGarden, out aim) :
                GardenAimSpec.TryAim(point, canPlaceGarden, out aim);
            GardenAimPoint = aim;
            gardenGhost.SetPositionAndRotation(aim, Quaternion.Euler(0, gardenTurn * 90, 0));
            gardenFrame.sharedMaterial = World.Tint(GardenAimValid ? "d8e7d6" : "e47c64");
            return GardenAimValid;
        }

        string GardenPlacementHint() => gardenSnap
            ? "左键 摆放  ·  R 旋转  ·  G 自由  ·  Esc 取消"
            : "左键 摆放  ·  R 旋转  ·  G 对齐  ·  Esc 取消";

        internal bool PlaceGarden(Vector3 point) => AimGarden(point) && CommitGardenPlacement();

        bool CommitGardenPlacement()
        {
            if (!GardenAimValid || !canPlaceGarden(GardenAimPoint)) return false;
            var position = InsideCottage ? World.Cottage.ToLocal(GardenAimPoint) : GardenAimPoint;
            if (!State.PlaceGarden(gardenItem, position, gardenTurn, InsideCottage)) return false;
            var label = gardenItem.Definition.label;
            EndGardenPlacement();
            World.RefreshGarden(State);
            Save();
            Hud.Refresh();
            World.Sound.Play(HarborCue.Furniture);
            Hud.Toast(label + "放好了");
            return true;
        }

        void EndGardenPlacement()
        {
            if (!gardenGhost) return;
            gardenGhost.gameObject.SetActive(false);
            Destroy(gardenGhost.gameObject);
            gardenGhost = null;
            gardenFrame = null;
            gardenItem = null;
            canPlaceGarden = null;
            GardenAimValid = false;
            Hud.ShowGardenPlacement(false);
        }

        GardenItem GardenInReach()
        {
            GardenItem nearest = null;
            float closest = 1.60f * 1.60f;
            var furniture = State.Garden;
            for (int i = 0; i < furniture.Count; i++)
            {
                var item = furniture[i];
                if (!item.placed || item.indoor != InsideCottage || item.Definition == null) continue;
                var position = item.indoor ? World.Cottage.ToWorld(item.position) : item.position;
                var delta = Flat(position - Player.position);
                float distance = delta.sqrMagnitude;
                if (distance >= closest || Vector3.Dot(Player.forward, delta) < .6f * Mathf.Sqrt(distance)) continue;
                nearest = item;
                closest = distance;
            }
            return nearest;
        }

        internal void RecallGardenFromBag(GardenFurniture definition)
        {
            if (Hud.Panel != ScreenPanel.Bag || State.CountGarden(definition.id, true) != 1) return;
            PackGarden(State.FindGarden(definition.id, true));
        }

        bool PackGarden(GardenItem item)
        {
            if (!State.PackGarden(item)) return false;
            World.RefreshGarden(State);
            Save();
            Hud.Refresh();
            if (Hud.Panel == ScreenPanel.Bag) Hud.Open(ScreenPanel.Bag);
            Hud.Toast(item.Definition.label + "收回了竹篮");
            return true;
        }
    }
}
