namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        internal ResidentActor Talker { get; private set; }
        internal string ResidentLine { get; private set; }

        void OpenResident(ResidentActor resident)
        {
            Talker = resident;
            var profile = resident.Profile;
            bool first = State.ResidentHistory(profile) == null;
            ResidentLine = first ? profile.firstLine : resident.Stop.line;
            if (State.VisitResident(profile)) Save();
            resident.Wave();
            Hud.Open(ScreenPanel.Resident);
        }

        internal void OfferResidentGift()
        {
            if (Hud.Panel != ScreenPanel.Resident || Talker == null || !State.GiftResident(Talker.Profile)) return;
            ResidentLine = Talker.Profile.giftLine;
            Talker.Wave();
            Save();
            Hud.Open(ScreenPanel.Resident);
        }

        internal void TakeResidentGift()
        {
            if (Hud.Panel != ScreenPanel.Resident || Talker == null || !State.ReceiveResidentGift(Talker.Profile)) return;
            var reward = GardenCatalog.Current.Find(Talker.Profile.rewardId);
            ResidentLine = Talker.Profile.rewardLine;
            Talker.Wave();
            Save();
            Hud.Open(ScreenPanel.Resident);
            Hud.Toast("收到" + reward.label);
        }
    }
}
