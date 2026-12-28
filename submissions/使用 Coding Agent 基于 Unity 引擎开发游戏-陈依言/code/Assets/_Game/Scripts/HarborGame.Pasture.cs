namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        readonly bool vibePasture = Arg("-harbor-pasture-care") == "vibe";
        internal HarborPasture ActivePasture { get; private set; }

        HarborPasture ReachPasture() => World.PastureInReach(Player.position, Player.forward);

        bool AtPasture =>
            Hud.Panel == ScreenPanel.Pasture && ActivePasture != null && ActivePasture.CanReach(Player.position, Player.forward);

        internal PastureCarePlan PastureCare(PastureFeed feed) =>
            ActivePasture == null ? default : State.PlanPastureCare(ActivePasture.Profile, feed, vibePasture);

        internal void BuildActivePasture()
        {
            if (!AtPasture || !State.RepairPasture(ActivePasture.Profile)) return;
            RefreshPasture();
            Hud.Toast(ActivePasture.Profile.name + "到新牧棚了");
        }

        internal void FeedActivePasture(PastureFeed feed)
        {
            if (!AtPasture || !State.CareForPasture(ActivePasture.Profile, feed, vibePasture)) return;
            RefreshPasture();
        }

        internal void MilkActivePasture()
        {
            if (!AtPasture) return;
            int count = State.CollectPastureMilk(ActivePasture.Profile);
            if (count <= 0) return;
            ActivePasture.ShowMilking();
            RefreshPasture();
            Hud.Toast($"{ActivePasture.Profile.product.name}  +{count}");
        }

        void RefreshPasture()
        {
            ActivePasture.Refresh(State);
            Save();
            Hud.Refresh();
            Hud.Open(ScreenPanel.Pasture);
        }
    }
}
