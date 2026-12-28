using System;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    public class FarmProduct
    {
        public string id, name, produceModel;
        public int sell;

        internal static FarmProduct[] All(Crop[] crops)
        {
            var egg = RanchCatalog.Current.egg;
            var fish = FishingCatalog.Current.species;
            var materials = WorkshopCatalog.Current.Materials;
            var pens = PastureCatalog.Current.Pens;
            var products = new FarmProduct[crops.Length + 1 + fish.Length + materials.Length + pens.Length];
            Array.Copy(crops, products, crops.Length);
            products[crops.Length] = egg;
            Array.Copy(fish, 0, products, crops.Length + 1, fish.Length);
            Array.Copy(materials, 0, products, crops.Length + 1 + fish.Length, materials.Length);
            for (int i = 0; i < pens.Length; i++) products[products.Length - pens.Length + i] = pens[i].product;

            var ids = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach (var product in products)
                if (!ids.Add(product.id))
                    throw new InvalidOperationException("Duplicate farm product " + product.id);
            return products;
        }
    }

    [Serializable]
    internal sealed class RanchCatalog
    {
        public string henName;
        public int feedPrice, nestCapacity, roostMinute;
        public Vector3[] foragePoints;
        public FarmProduct egg;

        static RanchCatalog current;

        internal static RanchCatalog Current
        {
            get
            {
                if (current != null) return current;
                var asset = Resources.Load<TextAsset>("RanchCatalog");
                var data = asset ? JsonUtility.FromJson<RanchCatalog>(asset.text) : null;
                if (data == null || string.IsNullOrWhiteSpace(data.henName) || data.feedPrice < 1
                    || data.roostMinute <= FarmClock.Dawn || data.roostMinute >= 24 * 60
                    || data.foragePoints == null || data.foragePoints.Length < 2
                    || Array.Exists(data.foragePoints, p => !float.IsFinite(p.x) || !float.IsFinite(p.z)
                        || p.x < .68f || p.x > 1.18f || p.z < -.70f || p.z > .46f)
                    || data.nestCapacity < 1 || data.nestCapacity > 3 || data.egg == null
                    || string.IsNullOrWhiteSpace(data.egg.id) || string.IsNullOrWhiteSpace(data.egg.name)
                    || string.IsNullOrWhiteSpace(data.egg.produceModel) || data.egg.sell <= 0)
                    throw new InvalidOperationException("Invalid chicken care catalog");
                return current = data;
            }
        }
    }

    public sealed partial class FarmState
    {
        [SerializeField] int henCaredDay;
        [SerializeField] int nestEggs;

        internal bool HenCaredToday => henCaredDay == day;
        internal bool HenShouldRoost => FarmClock.Dawn + FarmClock.Clamp(minutesSinceDawn) >= RanchCatalog.Current.roostMinute;
        internal int NestEggs => nestEggs;
        internal bool CanCareForHen => day < int.MaxValue && !HenCaredToday
            && (!IsRainy || coins >= RanchCatalog.Current.feedPrice);
        internal int CollectibleEggs => CollectibleRanchYield(RanchCatalog.Current.egg, nestEggs);

        void BindRanch()
        {
            if (henCaredDay < 0 || henCaredDay > day) henCaredDay = 0;
            nestEggs = Mathf.Clamp(nestEggs, 0, RanchCatalog.Current.nestCapacity);
        }

        void SettleRanchNight()
        {
            if (HenCaredToday && nestEggs < RanchCatalog.Current.nestCapacity)
                nestEggs++;
        }

        internal bool CareForHen()
        {
            if (!CanCareForHen) return false;
            if (IsRainy) coins -= RanchCatalog.Current.feedPrice;
            henCaredDay = day;
            return true;
        }

        internal int TakeEggs() => CollectRanchYield(RanchCatalog.Current.egg, ref nestEggs);

        int CollectibleRanchYield(FarmProduct product, int ready) => Mathf.Min(ready, StackLimit - Item(product.id).produce);

        int CollectRanchYield(FarmProduct product, ref int ready)
        {
            int collected = CollectibleRanchYield(product, ready);
            Item(product.id).produce += collected;
            ready -= collected;
            return collected;
        }
    }
}
