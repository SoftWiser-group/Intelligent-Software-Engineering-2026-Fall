using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal enum PastureWeather { Any, Clear, Rain }

    [Serializable]
    internal sealed class PastureFeed
    {
        public string id, label, ingredient;
        public PastureWeather weather;
        public int coins, count, bottles;
        public bool pasture;
    }

    internal readonly struct PastureCareInput
    {
        internal readonly bool Built, Cared, Rainy;
        internal readonly int Coins, Stock, Space;

        internal PastureCareInput(bool built, bool cared, bool rainy, int coins, int stock, int space)
        {
            Built = built;
            Cared = cared;
            Rainy = rainy;
            Coins = coins;
            Stock = stock;
            Space = space;
        }
    }

    internal readonly struct PastureCarePlan
    {
        internal readonly int Coins, Stock, Bottles;
        internal bool Available => Bottles > 0;

        internal PastureCarePlan(int coins, int stock, int bottles)
        {
            Coins = coins;
            Stock = stock;
            Bottles = bottles;
        }
    }

    [Serializable]
    public sealed class PastureProfile
    {
        public string id, name, animal, plotModel, barnModel;
        public Vector3 position, access, shelter, waiting, milkShelf;
        public Vector3[] grass;
        public int repairCoins, milkCapacity, shelterMinute;
        [SerializeField] internal WorkshopPlan.Ingredient[] repairs;
        public FarmProduct product;
        [SerializeField] internal PastureFeed[] feeds;
    }

    public sealed class PastureCatalog
    {
        [Serializable]
        sealed class Data { public PastureProfile[] pens; }

        static PastureCatalog current;
        public static PastureCatalog Current => current ??= new PastureCatalog();
        public PastureProfile[] Pens { get; }

        PastureCatalog()
        {
            var asset = Resources.Load<TextAsset>("PastureCatalog");
            var data = asset ? JsonUtility.FromJson<Data>(asset.text) : null;
            if (data?.pens == null || data.pens.Length == 0)
                throw new InvalidOperationException("Missing pasture catalog");
            Pens = data.pens;

            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var pasture in Pens)
            {
                if (pasture == null || string.IsNullOrWhiteSpace(pasture.id) || !ids.Add(pasture.id) ||
                    string.IsNullOrWhiteSpace(pasture.name) || string.IsNullOrEmpty(pasture.animal) ||
                    string.IsNullOrEmpty(pasture.plotModel) || string.IsNullOrEmpty(pasture.barnModel) ||
                    pasture.repairCoins < 1 || pasture.milkCapacity < 1 || pasture.milkCapacity > FarmState.StackLimit ||
                    pasture.grass == null || pasture.grass.Length < 2 || pasture.shelterMinute <= FarmClock.Dawn ||
                    pasture.shelterMinute >= 24 * 60 || pasture.product == null || pasture.product.sell < 1 ||
                    string.IsNullOrEmpty(pasture.product.id) || string.IsNullOrEmpty(pasture.product.name) ||
                    string.IsNullOrEmpty(pasture.product.produceModel) ||
                    !ValidRepair(pasture.repairs) || !ValidFeed(pasture.feeds, pasture.milkCapacity))
                    throw new InvalidOperationException("Invalid pasture " + pasture?.id);
            }
        }

        static bool ValidRepair(WorkshopPlan.Ingredient[] repairs)
        {
            if (repairs == null || repairs.Length == 0) return false;
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in repairs)
                if (item == null || WorkshopCatalog.Current.Material(item.id) == null || !ids.Add(item.id) ||
                    item.count < 1 || item.count > FarmState.StackLimit) return false;
            return true;
        }

        static bool ValidFeed(PastureFeed[] feeds, int capacity)
        {
            if (feeds == null || feeds.Length == 0) return false;
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var feed in feeds)
                if (feed == null || string.IsNullOrWhiteSpace(feed.id) || !ids.Add(feed.id) ||
                    string.IsNullOrWhiteSpace(feed.label) || feed.coins < 0 || feed.count < 0 ||
                    feed.bottles < 1 || feed.bottles > capacity ||
                    !Enum.IsDefined(typeof(PastureWeather), feed.weather) ||
                    (feed.count > 0 && string.IsNullOrWhiteSpace(feed.ingredient))) return false;
            return true;
        }
    }

    [Serializable]
    internal sealed class PastureMemory
    {
        public string id, feed;
        public bool built;
        public int lastCare, pending, ready;
    }

    public sealed partial class FarmState
    {
        [SerializeField] List<PastureMemory> pastures;

        void BindPastures()
        {
            pastures ??= new List<PastureMemory>();
            var ids = new HashSet<string>(StringComparer.Ordinal);
            pastures.RemoveAll(memory => memory == null || string.IsNullOrWhiteSpace(memory.id) || !ids.Add(memory.id));

            foreach (var pen in PastureCatalog.Current.Pens)
            {
                foreach (var feed in pen.feeds)
                    if (feed.count > 0 && ProductDefinition(feed.ingredient) == null)
                        throw new InvalidOperationException("Unknown feed ingredient " + feed.ingredient);

                var memory = Pasture(pen);
                if (memory == null)
                {
                    pastures.Add(new PastureMemory { id = pen.id });
                    continue;
                }
                memory.ready = memory.built ? Mathf.Clamp(memory.ready, 0, pen.milkCapacity) : 0;
                var plan = Array.Find(pen.feeds, feed => feed.id == memory.feed);
                bool validDay = memory.built && memory.lastCare == day && plan != null;
                if (!validDay)
                {
                    memory.lastCare = memory.pending = 0;
                    memory.feed = null;
                }
                else memory.pending = Mathf.Clamp(memory.pending, 0, Mathf.Min(plan.bottles, pen.milkCapacity - memory.ready));
            }
        }

        internal PastureMemory Pasture(PastureProfile pen)
        {
            foreach (var memory in pastures)
                if (memory.id == pen.id) return memory;
            return null;
        }

        internal bool CanRepairPasture(PastureProfile pen)
        {
            if (!Open || Pasture(pen).built || coins < pen.repairCoins) return false;
            foreach (var need in pen.repairs)
                if (Item(need.id).produce < need.count) return false;
            return true;
        }

        internal bool RepairPasture(PastureProfile pen)
        {
            if (!CanRepairPasture(pen)) return false;
            foreach (var need in pen.repairs) Item(need.id).produce -= need.count;
            coins -= pen.repairCoins;
            Pasture(pen).built = true;
            return true;
        }

        internal PastureCarePlan PlanPastureCare(PastureProfile pen, PastureFeed feed, bool vibe)
        {
            if (day == int.MaxValue || Array.IndexOf(pen.feeds, feed) < 0) return default;
            var memory = Pasture(pen);
            int stock = Item(feed.ingredient)?.produce ?? 0;
            var input = new PastureCareInput(memory.built, memory.lastCare == day, IsRainy, coins,
                stock, pen.milkCapacity - memory.ready);
            return vibe ? VibePastureCare.Plan(input, feed) : SpecPastureCare.Plan(input, feed);
        }

        internal bool CareForPasture(PastureProfile pen, PastureFeed feed, bool vibe)
        {
            var plan = PlanPastureCare(pen, feed, vibe);
            if (!plan.Available) return false;
            coins -= plan.Coins;
            if (plan.Stock > 0) Item(feed.ingredient).produce -= plan.Stock;
            var memory = Pasture(pen);
            memory.feed = feed.id;
            memory.lastCare = day;
            memory.pending = plan.Bottles;
            return true;
        }

        void SettlePastureNight()
        {
            foreach (var pen in PastureCatalog.Current.Pens)
            {
                var memory = Pasture(pen);
                if (memory.built && memory.lastCare == day)
                    memory.ready = Mathf.Min(pen.milkCapacity, memory.ready + memory.pending);
                memory.pending = 0;
            }
        }

        internal int PastureMilkAvailable(PastureProfile pen) => CollectibleRanchYield(pen.product, Pasture(pen).ready);

        internal int CollectPastureMilk(PastureProfile pen)
        {
            var memory = Pasture(pen);
            return memory.built ? CollectRanchYield(pen.product, ref memory.ready) : 0;
        }
    }
}
