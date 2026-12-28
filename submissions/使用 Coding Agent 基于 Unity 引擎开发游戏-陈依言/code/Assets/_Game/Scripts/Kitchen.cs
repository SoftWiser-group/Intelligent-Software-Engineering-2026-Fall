using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    public sealed class Recipe
    {
        public string id, name, servingModel;
        internal const string DefaultServingModel = "SoupBowl";
        public string PlatedModel => string.IsNullOrEmpty(servingModel) ? DefaultServingModel : servingModel;
        public int sell;
        public bool unlocksAtMarket;
        public Ingredient[] ingredients;
    }

    [Serializable]
    public sealed class Ingredient
    {
        public string cropId;
        public int count;
    }

    [Serializable]
    public sealed class RecipeCatalog
    {
        public Recipe[] recipes;

        public static Recipe[] Load(FarmProduct[] products)
        {
            var asset = Resources.Load<TextAsset>("RecipeCatalog");
            if (!asset) throw new InvalidOperationException("找不到河湾食谱");
            var catalog = JsonUtility.FromJson<RecipeCatalog>(asset.text);
            if (catalog?.recipes == null) throw new InvalidOperationException("河湾食谱缺少 recipes");
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var recipe in catalog.recipes)
            {
                if (recipe == null || string.IsNullOrWhiteSpace(recipe.id) || !ids.Add(recipe.id)
                    || string.IsNullOrWhiteSpace(recipe.name) || recipe.sell <= 0
                    || recipe.ingredients == null || recipe.ingredients.Length == 0)
                    throw new InvalidOperationException("河湾食谱缺少有效的菜名、售价或食材");

                var ingredients = new HashSet<string>(StringComparer.Ordinal);
                foreach (var item in recipe.ingredients)
                {
                    if (item == null || !ingredients.Add(item.cropId) || item.count < 1
                        || item.count > FarmState.StackLimit || !Array.Exists(products, product => product.id == item.cropId))
                        throw new InvalidOperationException("食谱含有无效或重复的食材：" + recipe.id);
                }
            }
            return catalog.recipes;
        }
    }

    [Serializable]
    public sealed class DishStock
    {
        public string id;
        public int count;
    }

    public sealed partial class FarmState
    {
        public DishStock[] dishes;
        [NonSerialized] public Recipe[] recipes;

        void BindKitchen()
        {
            recipes = RecipeCatalog.Load(products);
            dishes ??= Array.Empty<DishStock>();
            foreach (var recipe in recipes)
            {
                var serving = Dish(recipe.id);
                if (serving == null)
                {
                    Array.Resize(ref dishes, dishes.Length + 1);
                    serving = dishes[^1] = new DishStock { id = recipe.id };
                }
                serving.count = Mathf.Clamp(serving.count, 0, StackLimit);
            }
        }

        DishStock Dish(string id) => Array.Find(dishes, s => s != null && s.id == id);
        public int DishCount(string id) => Dish(id)?.count ?? 0;

        internal Recipe FindRecipe(string id) => Array.Find(recipes, r => r.id == id);

        public bool RecipeUnlocked(Recipe recipe) => recipe != null && (!recipe.unlocksAtMarket || Open);

        public int MaxCookable(Recipe recipe) => MaxCookable(recipe, out _);

        public int MaxCookable(Recipe recipe, out string message) =>
            CookingCapacity(FindRecipe(recipe?.id), out message);

        public bool CanCook(Recipe recipe, out string message) => MaxCookable(recipe, out message) > 0;

        int CookingCapacity(Recipe recipe, out string message)
        {
            if (!RecipeUnlocked(recipe))
            {
                message = recipe == null ? "请先选择食谱" : "早市开张后解锁";
                return 0;
            }

            int capacity = StackLimit - DishCount(recipe.id);
            if (capacity <= 0)
            {
                message = "成品已满";
                return 0;
            }
            foreach (var ingredient in recipe.ingredients)
            {
                int servings = Item(ingredient.cropId).produce / ingredient.count;
                if (servings == 0)
                {
                    message = "缺少" + ProductDefinition(ingredient.cropId).name;
                    return 0;
                }
                capacity = Math.Min(capacity, servings);
            }
            message = "";
            return capacity;
        }

        public bool Cook(Recipe recipe, out string message) => Cook(recipe, 1, out message);

        public bool Cook(Recipe recipe, int servings, out string message)
        {
            if (servings <= 0)
            {
                message = "请先选择份数";
                return false;
            }
            recipe = FindRecipe(recipe?.id);
            int capacity = CookingCapacity(recipe, out message);
            if (capacity == 0) return false;
            if (servings > capacity)
            {
                message = $"现在可做 {capacity} 份";
                return false;
            }

            foreach (var ingredient in recipe.ingredients)
                Item(ingredient.cropId).produce -= ingredient.count * servings;
            Dish(recipe.id).count += servings;
            message = servings == 1 ? recipe.name + "做好了" : $"做好了{recipe.name} ×{servings}";
            return true;
        }

        public bool CanSellDish(Recipe recipe) => HasDishToSell(FindRecipe(recipe?.id));

        bool HasDishToSell(Recipe recipe)
        {
            return Open && recipe != null
                && DishCount(recipe.id) > 0 && coins <= int.MaxValue - recipe.sell;
        }

        public bool SellDish(Recipe recipe, out string message)
        {
            recipe = FindRecipe(recipe?.id);
            if (!HasDishToSell(recipe))
            {
                message = !Open ? "早市开张后再来卖菜" : "这道菜暂时无法出售";
                return false;
            }
            Dish(recipe.id).count--;
            coins += recipe.sell;
            message = $"卖出{recipe.name}，收入 {recipe.sell} 枚";
            return true;
        }
    }
}
