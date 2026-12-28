namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        bool AtChickenYard => Hud.Panel == ScreenPanel.Ranch && World.ChickenYard.CanReach(Flat(Player.position));

        internal void CareForHen()
        {
            if (!AtChickenYard || !State.CareForHen()) return;
            FinishRanchAction();
        }

        internal void CollectEggs()
        {
            if (!AtChickenYard) return;
            int collected = State.TakeEggs();
            if (collected == 0) return;
            FinishRanchAction();
            Hud.Toast($"鸡蛋  +{collected}");
        }

        void FinishRanchAction()
        {
            World.ChickenYard.Refresh(State);
            Save();
            Hud.Refresh();
            Hud.Open(ScreenPanel.Ranch);
        }
    }
}
