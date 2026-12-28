namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        bool CollectWorkshopFind(WorkshopSite site)
        {
            if (!State.CollectWorkshopFind(site))
            {
                Hud.Toast("竹篮装不下了");
                return false;
            }

            World.RefreshWorkshopFinds(State);
            Save();
            Hud.Harvested(WorkshopCatalog.Current.Material(site.material), 1);
            return true;
        }

        internal void CraftFurniture(WorkshopPlan plan)
        {
            if (Hud.Panel != ScreenPanel.Workshop || !State.CraftFurniture(plan)) return;
            Save();
            Hud.Open(ScreenPanel.Workshop);
            Hud.Toast(plan.Output.label + "放进了竹篮");
        }
    }
}
