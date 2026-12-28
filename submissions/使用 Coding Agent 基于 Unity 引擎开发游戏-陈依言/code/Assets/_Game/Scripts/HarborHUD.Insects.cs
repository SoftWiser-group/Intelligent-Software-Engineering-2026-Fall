using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        void InsectJournalSheet()
        {
            const float width = 496f, cardHeight = 79f, gap = 7f;
            var sheet = BeginSheet(ScreenPanel.InsectJournal, "昆虫图鉴", "insect_apricot", width);
            var list = List(sheet, width, out var viewport, 84f);
            int row = 0;
            foreach (var species in InsectCatalog.Current.Species)
            {
                int seen = game.State.InsectsSeen(species.id);
                var card = Top(list, "insect-" + species.id, 0, row++ * (cardHeight + gap), width - 40, cardHeight);
                Surface(card, Hex("f1e5d2"));
                Dot(card, "Illustration paper", 11, 9, 60, Hex("e5d3ba"));
                var icon = Icon(card, species.icon, 15, 13, 52);
                if (seen == 0) icon.color = new Color(.31f, .22f, .23f, .45f);
                TextAt(card, seen > 0 ? species.label : "未记录", 86, 8, 180, 31, 22, Ink, true);
                string weather = species.dryOnly ? " · 晴天" : "";
                string hours = $"{species.fromMinute / 60:00}:{species.fromMinute % 60:00}–{species.untilMinute / 60:00}:{species.untilMinute % 60:00}";
                string seasons = "";
                for (int i = 0; i < FarmCalendar.SeasonNames.Length; i++)
                    if ((species.seasonMask & (1 << i)) != 0) seasons += FarmCalendar.SeasonNames[i];
                TextAt(card, species.habitat + " · " + hours + weather + " · " + seasons, 86, 43, 360, 25, 17, Subtle);
                if (seen > 0)
                    TextAt(card, $"{seen} 次", 313, 8, 124, 33, 19, Clay, false, TextAnchor.MiddleRight);
            }
            FinishSheet(sheet, viewport, list, width, row * (cardHeight + gap) - gap);
        }
    }
}
