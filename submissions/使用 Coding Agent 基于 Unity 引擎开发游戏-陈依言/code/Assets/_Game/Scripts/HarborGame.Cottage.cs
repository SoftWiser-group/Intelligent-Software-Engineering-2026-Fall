using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class FarmState
    {
        [SerializeField] internal bool insideCottage;
        [SerializeField] internal Vector3 cottagePosition;
        [SerializeField] internal bool receivedCottageChair;
    }

    public sealed partial class HarborGame
    {
        bool useVibeCottage;
        internal bool InsideCottage => World.Cottage.Active;
        bool AtCottageExit => Near(World.Cottage.Door, .96f) && Player.forward.z < -.28f;
        bool AtCottageBed => Near(World.Cottage.Bed, .64f);
        bool AtHomeUsePosition => InsideCottage ? AtCottageBed : Near(World.Door, 1.7f);

        internal void EnterCottage()
        {
            if (InsideCottage || Hud.Panel != ScreenPanel.Home || !AtHomeUsePosition) return;

            State.playerPosition = Flat(Player.position);
            State.insideCottage = true;
            World.Cottage.SetActive(true);
            Warp(World.Cottage.Entry);
            Player.rotation = Quaternion.identity;
            Hud.Close();
            World.Sound.Play(HarborCue.Door);

            if (!State.receivedCottageChair)
            {
                if (State.CountGarden(World.Cottage.WelcomeItem) == 0)
                {
                    var chair = State.GrantGarden(World.Cottage.WelcomeItem);
                    Hud.Toast(chair.Definition.label + "放进了竹篮");
                }
                State.receivedCottageChair = true;
            }
            Hud.Refresh();
            Save();
        }

        bool InteractCottage()
        {
            if (AtCottageExit)
            {
                World.Cottage.SetActive(false);
                State.insideCottage = false;
                Warp(World.Door + Vector3.back * .65f);
                Player.rotation = Quaternion.Euler(0, 180, 0);
                World.Sound.Play(HarborCue.Door);
                Hud.Refresh();
                Save();
                return true;
            }
            if (AtCottageBed)
            {
                Hud.Open(ScreenPanel.Home);
                return true;
            }
            return PackGarden(GardenInReach());
        }

        string CottageHint()
        {
            if (AtCottageExit) return "E  出门";
            if (AtCottageBed) return "E  床边休息";
            var piece = GardenInReach();
            return piece == null ? string.Empty : "E  收回" + piece.Definition.label;
        }

        void RestoreHomePosition()
        {
            if (World.Cottage.Active != State.insideCottage && Hud?.Panel == ScreenPanel.Home) Hud.Close();
            World.Cottage.SetActive(State.insideCottage);
            Warp(State.insideCottage ? World.Cottage.SafeArrival(State.cottagePosition) : State.playerPosition);
        }
    }
}
