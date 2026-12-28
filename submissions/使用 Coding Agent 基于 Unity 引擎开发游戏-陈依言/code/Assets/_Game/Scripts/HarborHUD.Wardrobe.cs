using System;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        [Serializable]
        sealed class WardrobeLayoutBook
        {
            public WardrobeLayout vibe, spec;
        }

        [Serializable]
        sealed class WardrobeLayout
        {
            public int columns;
            public float width, gap, cardHeight;
            public SheetRegion art, label, state;
            public string paper, card, selected, ink, muted;
            public float TileWidth => (width - 40 - (columns - 1) * gap) / columns;

            internal static WardrobeLayout Load()
            {
                var asset = Resources.Load<TextAsset>("WardrobeLayouts");
                var book = asset ? JsonUtility.FromJson<WardrobeLayoutBook>(asset.text) : null;
                var layout = HarborGame.Arg("-harbor-wardrobe-layout") == "vibe" ? book?.vibe : book?.spec;
                if (layout == null || layout.columns < 1 || layout.gap < 0f ||
                    !layout.art.Fits(layout.TileWidth, layout.cardHeight) ||
                    !layout.label.Fits(layout.TileWidth, layout.cardHeight) ||
                    !layout.state.Fits(layout.TileWidth, layout.cardHeight) ||
                    layout.art.x + layout.art.w + 12f > layout.label.x ||
                    layout.label.x + layout.label.w + 12f > layout.state.x)
                    throw new InvalidOperationException("Invalid wardrobe card layout");
                return layout;
            }
        }

        WardrobeLayout wardrobeLayout;

        void WardrobeSheet()
        {
            var layout = wardrobeLayout ??= WardrobeLayout.Load();
            var sheet = BeginSheet(ScreenPanel.Wardrobe, "换衣", "workwear", layout.width);
            sheet.GetComponent<Image>().color = Hex(layout.paper);
            overlay.GetComponent<Image>().color = new Color(.14f, .15f, .20f, .12f);
            Button(sheet, "转身", "转身", layout.width - 132, 24, 64, 34, game.TurnWardrobe);

            var list = List(sheet, layout.width, out var viewport, 83);
            var farm = game.State;
            var outfits = FarmerOutfitCatalog.Current.Outfits;
            var selected = farm.OutfitSelection;

            void Add(int index, string id, string name, string icon)
            {
                var tile = Top(list, "outfit-" + id,
                    index % layout.columns * (layout.TileWidth + layout.gap),
                    index / layout.columns * (layout.cardHeight + layout.gap), layout.TileWidth, layout.cardHeight);
                bool active = selected == id;
                Surface(tile, Hex(active ? layout.selected : layout.card));
                Bind(tile, () => game.ChooseOutfit(id));

                var art = layout.art;
                var image = Icon(tile, icon, art.x, art.y, art.w);
                image.rectTransform.sizeDelta = new Vector2(art.w, art.h);
                var label = layout.label;
                var text = TextAt(tile, name, label.x, label.y, label.w, label.h, 20, Hex(layout.ink), true);
                text.resizeTextForBestFit = true;
                text.resizeTextMinSize = 14;
                text.resizeTextMaxSize = 20;
                if (!active) return;

                var state = layout.state;
                var chip = Top(tile, "已选状态", state.x, state.y, state.w, state.h);
                var fill = Surface(chip, Color.Lerp(Hex(layout.paper), Hex(layout.muted), .18f));
                fill.raycastTarget = false;
                TextAt(chip, "已选", 0, 0, state.w, state.h, 15, Hex(layout.ink), true, TextAnchor.MiddleCenter);
            }

            Add(0, FarmerOutfitCatalog.Weather, "随天气", farm.IsRainy ? "rain" : "sun");
            for (int i = 0; i < outfits.Count; i++)
            {
                var outfit = outfits[i];
                Add(i + 1, outfit.id, outfit.label, outfit.icon);
            }

            int rows = (outfits.Count + layout.columns) / layout.columns;
            FinishSheet(sheet, viewport, list, layout.width,
                rows * (layout.cardHeight + layout.gap) - layout.gap, "回小屋", ScreenPanel.Home);
        }
    }
}
