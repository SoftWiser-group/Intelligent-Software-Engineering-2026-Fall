using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    public sealed class FarmerOutfit
    {
        public string id, label, icon, model, head;
    }

    [Serializable]
    public sealed class FarmerOutfitCatalog
    {
        internal const string Weather = "weather";

        [SerializeField] string dry, wet;
        [SerializeField] FarmerOutfit[] outfits;
        Dictionary<string, FarmerOutfit> byId;
        static FarmerOutfitCatalog current;

        public static FarmerOutfitCatalog Current => current ??= Load();
        public IReadOnlyList<FarmerOutfit> Outfits => outfits;

        static FarmerOutfitCatalog Load()
        {
            var asset = Resources.Load<TextAsset>("FarmerOutfits");
            var catalog = asset ? JsonUtility.FromJson<FarmerOutfitCatalog>(asset.text) : null;
            if (catalog?.outfits == null)
                throw new InvalidOperationException("Missing farmer outfits");

            catalog.byId = new Dictionary<string, FarmerOutfit>(StringComparer.Ordinal);
            foreach (var outfit in catalog.outfits)
            {
                if (outfit == null || string.IsNullOrWhiteSpace(outfit.id) || outfit.id == Weather ||
                    string.IsNullOrWhiteSpace(outfit.label) || string.IsNullOrWhiteSpace(outfit.icon) ||
                    !catalog.byId.TryAdd(outfit.id, outfit))
                    throw new InvalidOperationException("Invalid or repeated farmer outfit");
            }

            if (!catalog.HasOutfit(catalog.dry) || !catalog.HasOutfit(catalog.wet))
                throw new InvalidOperationException("The clothes for clear and rainy days must exist");
            return catalog;
        }

        bool HasOutfit(string id) => !string.IsNullOrEmpty(id) && byId.ContainsKey(id);
        internal bool Accepts(string selection) => selection == Weather || HasOutfit(selection);

        internal FarmerOutfit Resolve(string selection, bool raining) =>
            byId[HasOutfit(selection) ? selection : raining ? wet : dry];
    }
}
