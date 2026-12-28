using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        void ResidentSheet()
        {
            var resident = game.Talker;
            if (resident == null) { Close(); return; }
            var profile = resident.Profile;
            const float width = 428;
            var sheet = BeginSheet(ScreenPanel.Resident, profile.name, profile.portrait, width);
            var list = List(sheet, width, out var viewport, 82);
            float textWidth = width - 40;
            var speech = Top(list, "招呼", 0, 0, textWidth, 101);
            Surface(speech, Biscuit);
            TextAt(speech, game.ResidentLine, 17, 9, textWidth - 34, 83, 20, Ink);
            float y = 111;

            if (game.State.CanGiftResident(profile))
            {
                var name = game.State.ProductDefinition(profile.giftId).name;
                var row = Button(list, "送" + name, "送" + name, 0, y, textWidth, 42, game.OfferResidentGift);
                Icon((RectTransform)row.transform, profile.giftId, 48, 3, 34);
                y += 49;
            }
            if (game.State.CanReceiveResidentGift(profile))
            {
                var reward = GardenCatalog.Current.Find(profile.rewardId);
                var row = Button(list, "收下" + reward.label, "收下" + reward.label, 0, y,
                    textWidth, 42, game.TakeResidentGift, true, true);
                Icon((RectTransform)row.transform, reward.icon, 48, 3, 34);
                y += 49;
            }
            FinishSheet(sheet, viewport, list, width, y - 8);
        }
    }
}
