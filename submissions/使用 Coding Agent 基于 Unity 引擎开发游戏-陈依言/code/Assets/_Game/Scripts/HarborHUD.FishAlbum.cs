using System;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        [Serializable]
        sealed class FishAlbumLayout
        {
            public int columns;
            public float width, gap, cardHeight;
            public SheetRegion art, name, memo, action;
            public string paper, card, ink, muted, actionColor;
            internal float TileWidth => (width - 40 - (columns - 1) * gap) / columns;

            internal static FishAlbumLayout Load()
            {
                string variant = HarborGame.Arg("-harbor-fish-album") == "vibe" ? "Vibe" : "Spec";
                var layout = Resources.Load<TextAsset>("FishAlbum/" + variant);
                var data = layout ? JsonUtility.FromJson<FishAlbumLayout>(layout.text) : null;
                if (data == null || data.columns < 1 || data.gap < 0f || data.TileWidth <= 0f ||
                    !data.art.Fits(data.TileWidth, data.cardHeight) || !data.name.Fits(data.TileWidth, data.cardHeight) ||
                    !data.memo.Fits(data.TileWidth, data.cardHeight) || !data.action.Fits(data.TileWidth, data.cardHeight))
                    throw new InvalidOperationException("Invalid river fish album layout " + variant);
                return data;
            }
        }

        FishAlbumLayout fishAlbum;

        void FishAlbumSheet()
        {
            var layout = fishAlbum ??= FishAlbumLayout.Load();
            var farm = game.State;
            var species = FishingCatalog.Current.species;
            var ink = Hex(layout.ink);
            var note = Hex(layout.muted);
            var sheet = BeginSheet(ScreenPanel.FishAlbum, "河湾鱼册", "rod", layout.width);
            sheet.GetComponent<Image>().color = Hex(layout.paper);
            overlay.GetComponent<Image>().color = new Color(.14f, .15f, .20f, .13f);

            int shown = 0;
            foreach (var fish in species)
                if (farm.ShowsFish(fish.id)) shown++;
            TextAt(sheet, $"{shown}/{species.Length}", layout.width - 147, 19, 67, 48, 20, note, true, TextAnchor.MiddleRight);

            var list = List(sheet, layout.width, out var viewport, 83);
            float tileWidth = layout.TileWidth;
            for (int i = 0; i < species.Length; i++)
            {
                var fish = species[i];
                bool known = farm.KnowsFish(fish.id);
                bool displayed = farm.ShowsFish(fish.id);
                bool canDonate = farm.CanDonateFish(fish.id);
                var tile = Top(list, "album-" + fish.id,
                    i % layout.columns * (tileWidth + layout.gap),
                    i / layout.columns * (layout.cardHeight + layout.gap),
                    tileWidth, layout.cardHeight);
                Surface(tile, Hex(layout.card));
                var image = Icon(tile, fish.id, layout.art.x, layout.art.y, layout.art.w, "rod");
                image.rectTransform.sizeDelta = new Vector2(layout.art.w, layout.art.h);
                if (!known) image.color = new Color(.19f, .26f, .29f, .31f);

                AlbumText(tile, layout.name, known ? fish.name : "未发现", ink, 22, true);
                AlbumText(tile, layout.memo, Habitat(fish), note, 17, false);

                var action = layout.action;
                var caption = displayed ? "已入展" : known && !canDonate ? "缺一尾" : "捐一尾";
                var button = Button(tile, "donate-" + fish.id, caption, action.x, action.y, action.w, action.h,
                    () => game.DonateFish(fish.id), canDonate, fill: Hex(layout.actionColor));
                if (canDonate) button.GetComponentInChildren<Text>().color = Hex("fff6e5");
            }

            int rows = (species.Length + layout.columns - 1) / layout.columns;
            FinishSheet(sheet, viewport, list, layout.width, rows * (layout.cardHeight + layout.gap) - layout.gap);
        }

        void AlbumText(RectTransform tile, SheetRegion area, string text, Color color, int size, bool bold)
        {
            var label = TextAt(tile,text,area.x,area.y,area.w,area.h,size,color,bold);
            label.resizeTextForBestFit = true;
            label.resizeTextMinSize = 12;
            label.resizeTextMaxSize = size;
        }

        static string Habitat(FishingSpecies fish)
        {
            bool allDay = fish.fromHour == fish.untilHour;
            if (allDay) return fish.rainOnly ? "雨天" : "全天";
            string hours = $"{fish.fromHour:00}:00–{fish.untilHour:00}:00";
            return fish.rainOnly ? "雨天 · " + hours : hours;
        }
    }
}
