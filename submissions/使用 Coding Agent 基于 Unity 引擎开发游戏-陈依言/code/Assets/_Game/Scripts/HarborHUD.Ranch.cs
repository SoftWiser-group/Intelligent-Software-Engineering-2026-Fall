using System;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        [Serializable]
        sealed class RanchCard
        {
            [Serializable]
            internal struct Area
            {
                public float x, y, w, h;

                internal bool Fits(RanchCard card) =>
                    x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= card.width && y + h <= card.height;
            }

            public float width, height;
            public Area title, careStatus, nestStatus, care, collect, close;
            public string ink, secondaryInk, careFill, collectFill, disabledFill, closeFill;
            [NonSerialized] public Texture2D art;

            internal static RanchCard Load()
            {
                string arm = HarborGame.Arg("-harbor-ranch-ui") == "vibe" ? "Vibe" : "Spec";
                string folder = "RanchUi/" + arm + "/";
                var data = Resources.Load<TextAsset>(folder + "Layout");
                var card = data ? JsonUtility.FromJson<RanchCard>(data.text) : null;
                if (card == null || card.width <= 0 || card.height <= 0 || !card.title.Fits(card)
                    || !card.careStatus.Fits(card) || !card.nestStatus.Fits(card) || !card.care.Fits(card)
                    || !card.collect.Fits(card) || !card.close.Fits(card))
                    throw new InvalidOperationException("Invalid chicken yard illustration layout");
                card.art = Resources.Load<Texture2D>(folder + "Card");
                if (!card.art) throw new InvalidOperationException("Missing chicken yard illustration");
                return card;
            }
        }

        RanchCard ranchCard;

        void RanchSheet()
        {
            var card = ranchCard ??= RanchCard.Load();
            var farm = game.State;
            var catalog = RanchCatalog.Current;
            Close();
            Panel = ScreenPanel.Ranch;
            exploration.gameObject.SetActive(false);
            layoutWidth = Screen.width;
            layoutHeight = Screen.height;
            float density = Mathf.Min(FieldScale, Screen.width / (card.width + 72f), Screen.height / (card.height + 64f));
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;
            scaler.scaleFactor = density;
            rootCanvas.scaleFactor = density;

            var backdrop = Fill(root, "Chicken yard backdrop");
            backdrop.gameObject.AddComponent<Image>().color = new Color(.13f, .10f, .16f, .10f);
            overlay = backdrop.gameObject;
            var page = New(backdrop, "Ranch sheet");
            page.anchorMin = page.anchorMax = page.pivot = new(0f, .5f);
            page.anchoredPosition = new(38f, 0f);
            page.sizeDelta = new(card.width, card.height);
            var art = page.gameObject.AddComponent<RawImage>();
            art.texture = card.art;
            art.raycastTarget = false;

            Color ink = RanchColor(card.ink);
            Color secondary = RanchColor(card.secondaryInk);
            RanchLabel(page, card.title, catalog.henName + "的鸡舍", 24, ink, true);
            string careStatus;
            if (farm.HenShouldRoost)
                careStatus = "回窝休息";
            else if (farm.HenCaredToday)
                careStatus = farm.IsRainy ? "雨天 · 已添谷料" : "晴天 · 在草场";
            else
                careStatus = farm.IsRainy ? (farm.CanCareForHen ? "雨天 · 待添谷料" : "雨天 · 谷料费不足") : "晴天 · 待放牧";
            RanchLabel(page, card.careStatus, careStatus, 18, secondary);

            string nest = farm.NestEggs == 0 ? "巢里还没蛋" : $"巢里有 {farm.NestEggs} 枚鸡蛋";
            if (farm.NestEggs > 0 && farm.CollectibleEggs == 0) nest = $"巢里 {farm.NestEggs} 枚 · 篮满";
            RanchLabel(page, card.nestStatus, nest, 18, secondary);
            string care = farm.HenCaredToday ? "已照料" : farm.IsRainy ? $"添谷料 · {catalog.feedPrice} 枚"
                : farm.HenShouldRoost ? "安顿小麦" : "放进草场";
            RanchButton(page, card.care, "照料小麦", care, card.careFill, game.CareForHen, farm.CanCareForHen);
            RanchButton(page, card.collect, "收鸡蛋", "收鸡蛋", card.collectFill, game.CollectEggs, farm.CollectibleEggs > 0);
            RanchButton(page, card.close, "Close", "×", card.closeFill, Close, true);
            if (takeoverHint && takeoverHint.gameObject.activeSelf) takeoverHint.SetAsLastSibling();
        }

        static Color RanchColor(string hex)
        {
            if (!ColorUtility.TryParseHtmlString("#" + hex, out Color color))
                throw new InvalidOperationException("Invalid chicken yard paint color");
            return color;
        }

        void RanchLabel(RectTransform parent, RanchCard.Area area, string label, int px, Color ink, bool bold = false) =>
            TextAt(parent, label, area.x, area.y, area.w, area.h, px, ink, bold);

        void RanchButton(RectTransform parent, RanchCard.Area area, string name, string label,
            string fill, Action action, bool enabled)
        {
            var row = Top(parent, name, area.x, area.y, area.w, area.h);
            Surface(row, Color.white);
            Bind(row, action, enabled);
            var button = row.GetComponent<Button>();
            // The painted board is the normal state. Only hover, press and disabled add a veil.
            var paint = RanchColor(fill);
            var disabled = RanchColor(ranchCard.disabledFill);
            var colors = button.colors;
            colors.normalColor = new Color(1, 1, 1, 0);
            colors.highlightedColor = new Color(1, 1, .92f, .20f);
            colors.selectedColor = colors.highlightedColor;
            colors.pressedColor = new Color(paint.r * .68f, paint.g * .68f, paint.b * .68f, .32f);
            colors.disabledColor = new Color(disabled.r, disabled.g, disabled.b, .72f);
            button.colors = colors;
            TextAt(row, label, 6, 0, area.w - 12, area.h, 18,
                RanchColor(enabled ? ranchCard.ink : ranchCard.secondaryInk), true, TextAnchor.MiddleCenter);
        }
    }
}
