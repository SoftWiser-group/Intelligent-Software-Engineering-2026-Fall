using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        internal void ShowGardenPlacement(bool active)
        {
            bool showTools = !active && !game.InsideCottage;
            belt.gameObject.SetActive(showTools);
            actionPrompt.anchoredPosition = new Vector2(0, showTools ? 106 : 18);
        }

        int GardenOffers(RectTransform list, int row, float width)
        {
            if (!game.State.Open) return row;
            foreach (var furniture in GardenCatalog.Current.All)
            {
                if (furniture.price <= 0) continue;
                OfferRow(list, "购买" + furniture.label, furniture.label, furniture.icon, null,
                    furniture.price, game.State.CanBuyGarden(furniture), () => game.BuyGarden(furniture), width, row++ * 47);
            }
            return row;
        }

        int GardenRows(RectTransform list, int row, float width)
        {
            foreach (var furniture in GardenCatalog.Current.All)
            {
                int owned = game.State.CountGarden(furniture.id);
                if (owned == 0) continue;

                int placed = game.State.CountGarden(furniture.id, true);
                int packed = owned - placed;
                var entry = Top(list, furniture.id, 0, row++ * 47, width, 42);
                Surface(entry, Biscuit);
                Icon(entry, furniture.icon, 7, 3, 36);
                TextAt(entry, furniture.label, 52, 0, 104, 42, 18, Ink, true);
                TextAt(entry, packed > 0 ? $"× {packed}" : "已摆放", 155, 0, 104, 42, 17, Subtle);

                bool canPlace = packed > 0 && furniture.Allows(game.InsideCottage);
                if (canPlace)
                    Button(entry, "摆放" + furniture.label, "摆放", width - 85, 2, 83, 38,
                        () => game.BeginGardenPlacement(furniture));

                if (placed == 1)
                    Button(entry, "收回" + furniture.label, "收回", width - (canPlace ? 174 : 85), 2, 83, 38,
                        () => game.RecallGardenFromBag(furniture));
            }
            return row;
        }
    }
}
