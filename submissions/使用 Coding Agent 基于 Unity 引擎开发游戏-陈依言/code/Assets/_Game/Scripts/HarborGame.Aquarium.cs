namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        internal void DonateFish(string id)
        {
            if (Hud.Panel != ScreenPanel.FishAlbum || !World.Aquarium.CanReach(Player.position)
                || !State.DonateFish(id)) return;
            Save();
            World.Aquarium.Refresh(State);
            Hud.Refresh();
            Hud.Open(ScreenPanel.FishAlbum);
        }
    }
}
