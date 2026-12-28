using System;
using System.Collections.Generic;

namespace SproutHarbor
{
    public readonly struct OrderIngredientGap
    {
        public readonly Crop crop;
        public readonly int missing;

        public OrderIngredientGap(Crop crop, int missing)
        {
            this.crop = crop;
            this.missing = missing;
        }
    }

    public sealed partial class FarmState
    {
        // A dish already in the basket does not need cooking a second time.
        // If the order also asks for fresh produce, only the surplus can go into the pot.
        public IReadOnlyList<OrderIngredientGap> OrderIngredientGaps(MarketOrder order)
        {
            var forKitchen = new Dictionary<string, int>(StringComparer.Ordinal);
            var freshDelivery = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var line in order.needs)
            {
                var recipe = FindRecipe(line.id);
                if (recipe == null)
                {
                    freshDelivery[line.id] = line.count;
                    continue;
                }

                int servings = MissingForOrderLine(line);
                if (servings == 0) continue;
                foreach (var ingredient in recipe.ingredients)
                {
                    forKitchen.TryGetValue(ingredient.cropId, out int previous);
                    forKitchen[ingredient.cropId] = previous + servings * ingredient.count;
                }
            }

            var gaps = new List<OrderIngredientGap>();
            foreach (var crop in crops)
            {
                if (!forKitchen.TryGetValue(crop.id, out int required)) continue;
                freshDelivery.TryGetValue(crop.id, out int forDelivery);
                int availableForCooking = Math.Max(0, OrderStock(crop.id) - forDelivery);
                int missing = required - availableForCooking;
                if (missing > 0) gaps.Add(new OrderIngredientGap(crop, missing));
            }
            return gaps;
        }
    }
}
