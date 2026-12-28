using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    internal sealed class WorkshopSite
    {
        public string id, material;
        [NonSerialized] internal string Hint;
        public Vector3 position;
        public float yaw;
    }

    [Serializable]
    internal sealed class WorkshopPlan
    {
        [Serializable] internal sealed class Ingredient { public string id; public int count; }
        public string furniture;
        public Ingredient[] needs;
        internal GardenFurniture Output => GardenCatalog.Current.Find(furniture);
    }

    internal sealed class WorkshopCatalog
    {
        [Serializable]
        sealed class Layout
        {
            public Vector3 bench;
            public FarmProduct[] materials;
            public WorkshopSite[] sites;
            public WorkshopPlan[] plans;
        }

        static WorkshopCatalog current;
        readonly Dictionary<string, FarmProduct> byId = new();
        internal static WorkshopCatalog Current => current ??= new WorkshopCatalog();
        internal Vector3 Bench { get; }
        internal FarmProduct[] Materials { get; }
        internal WorkshopSite[] Sites { get; }
        internal WorkshopPlan[] Plans { get; }

        WorkshopCatalog()
        {
            var asset = Resources.Load<TextAsset>("WorkshopCatalog");
            var data = asset ? JsonUtility.FromJson<Layout>(asset.text) : null;
            if (data?.materials == null || data.sites == null || data.plans == null)
                throw new InvalidOperationException("Incomplete WorkshopCatalog");

            Bench = data.bench;
            Materials = data.materials;
            Sites = data.sites;
            Plans = data.plans;
            foreach (var material in Materials)
            {
                if (string.IsNullOrEmpty(material.id) || string.IsNullOrEmpty(material.produceModel) ||
                    !byId.TryAdd(material.id, material))
                    throw new InvalidOperationException("Invalid workshop material " + material.id);
            }

            var ids = new HashSet<string>();
            foreach (var site in Sites)
            {
                var material = Material(site.material);
                if (string.IsNullOrEmpty(site.id) || !ids.Add(site.id) || material == null)
                    throw new InvalidOperationException("Invalid workshop site " + site.id);
                site.Hint = "E  拾取" + material.name;
            }

            ids.Clear();
            foreach (var plan in Plans)
            {
                if (plan.Output == null || !ids.Add(plan.furniture) || plan.needs == null || plan.needs.Length == 0)
                    throw new InvalidOperationException("Invalid workshop plan " + plan.furniture);

                var ingredientIds = new HashSet<string>();
                foreach (var need in plan.needs)
                {
                    if (Material(need.id) == null || !ingredientIds.Add(need.id) ||
                        need.count < 1 || need.count > FarmState.StackLimit)
                        throw new InvalidOperationException("Invalid ingredient for " + plan.furniture);
                }
            }
        }

        internal FarmProduct Material(string id) => id != null && byId.TryGetValue(id, out var product) ? product : null;
    }

    public sealed partial class FarmState
    {
        [SerializeField] int workshopFindDay;
        [SerializeField] List<string> harvestedSites;

        void BindWorkshop()
        {
            harvestedSites ??= new List<string>();
            if (workshopFindDay != day) harvestedSites.Clear();
        }

        internal bool WorkshopFindAvailable(WorkshopSite site) =>
            workshopFindDay != day || !harvestedSites.Contains(site.id);

        internal bool CollectWorkshopFind(WorkshopSite site)
        {
            if (!WorkshopFindAvailable(site)) return false;
            var stock = Item(site.material);
            if (stock == null || stock.produce >= StackLimit) return false;

            if (workshopFindDay != day)
            {
                harvestedSites.Clear();
                workshopFindDay = day;
            }
            harvestedSites.Add(site.id);
            stock.produce++;
            return true;
        }

        internal int WorkshopCapacity(WorkshopPlan plan)
        {
            var output = plan.Output;
            int count = output.limit - CountGarden(output.id);
            foreach (var need in plan.needs)
                count = Math.Min(count, Item(need.id).produce / need.count);
            return Math.Max(0, count);
        }

        internal bool CraftFurniture(WorkshopPlan plan)
        {
            if (WorkshopCapacity(plan) == 0) return false;
            foreach (var need in plan.needs)
                Item(need.id).produce -= need.count;
            GrantGarden(plan.furniture);
            return true;
        }
    }
}
