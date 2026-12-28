using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    public sealed class OrchardTree
    {
        public string id, cropId;
        public float x, z, size;
    }

    [Serializable]
    public sealed class OrchardCatalog
    {
        public const int FruitSockets = 3;
        public OrchardTree[] trees;

        public static OrchardTree[] Load()
        {
            var asset = Resources.Load<TextAsset>("OrchardCatalog");
            if (!asset) throw new InvalidOperationException("找不到果园配置");
            var catalog = JsonUtility.FromJson<OrchardCatalog>(asset.text);
            if (catalog?.trees == null) throw new InvalidOperationException("果园配置缺少 trees");
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (var tree in catalog.trees)
            {
                if (tree == null || string.IsNullOrWhiteSpace(tree.id) || !ids.Add(tree.id)
                    || string.IsNullOrWhiteSpace(tree.cropId) || !float.IsFinite(tree.x)
                    || !float.IsFinite(tree.z) || !float.IsFinite(tree.size) || tree.size <= 0)
                    throw new InvalidOperationException("果树配置需要唯一编号、作物、坐标和大小");
            }
            return catalog.trees;
        }
    }

    [Serializable]
    public sealed class TreeStock
    {
        public string id;
        public int remaining, readyDay;
        [NonSerialized] public Crop fruit;
    }

    public sealed partial class FarmState
    {
        public TreeStock[] orchard;
        [NonSerialized] public OrchardTree[] trees;
        [NonSerialized] Dictionary<string, TreeStock> treeStocks;

        void BindOrchard()
        {
            trees = OrchardCatalog.Load();
            var saved = orchard ?? Array.Empty<TreeStock>();
            orchard = new TreeStock[trees.Length];
            treeStocks = new Dictionary<string, TreeStock>(StringComparer.Ordinal);
            for (int i = 0; i < trees.Length; i++)
            {
                var tree = trees[i];
                var fruit = Definition(tree.cropId);
                if (fruit == null || fruit.treeYield < 1 || fruit.treeYield > OrchardCatalog.FruitSockets || fruit.regrowNights < 1)
                    throw new InvalidOperationException("果树缺少有效的产量和再生天数：" + tree.id);

                // Stable IDs preserve partial harvests when trees are added or reordered.
                var entry = Array.Find(saved, s => s != null && s.id == tree.id)
                    ?? new TreeStock { id = tree.id, remaining = fruit.treeYield };
                entry.fruit = fruit;
                entry.remaining = Mathf.Clamp(entry.remaining, 0, fruit.treeYield);
                if (entry.remaining > 0) entry.readyDay = 0;
                orchard[i] = entry;
                treeStocks.Add(tree.id, entry);
            }
            RipenOrchard();
        }

        void RipenOrchard()
        {
            foreach (var entry in orchard)
            {
                if (entry.remaining != 0 || day < entry.readyDay) continue;
                entry.remaining = entry.fruit.treeYield;
                entry.readyDay = 0;
            }
        }

        public int Remaining(string id) =>
            id != null && treeStocks.TryGetValue(id, out var entry) ? entry.remaining : 0;

        public int NightsUntilRipe(string id) =>
            id != null && treeStocks.TryGetValue(id, out var entry) && entry.readyDay > day
                ? entry.readyDay - day : 0;

        public bool Harvest(string id, out int taken, out string message)
        {
            taken = 0;
            if (id == null || !treeStocks.TryGetValue(id, out var entry))
            {
                message = "请选择果树";
                return false;
            }
            if (entry.remaining == 0)
            {
                message = $"还需 {NightsUntilRipe(id)} 晚成熟";
                return false;
            }
            var bag = Item(entry.fruit.id);
            int count = Mathf.Min(entry.remaining, StackLimit - bag.produce);
            if (count <= 0)
            {
                message = "竹篮里的" + entry.fruit.name + "已满";
                return false;
            }
            if (count == entry.remaining && day > int.MaxValue - entry.fruit.regrowNights)
            {
                message = "农历已无法记录下一次成熟日";
                return false;
            }
            taken = count;
            bag.produce += count;
            entry.remaining -= count;
            if (entry.remaining == 0) entry.readyDay = day + entry.fruit.regrowNights;
            message = $"摘下{entry.fruit.name} ×{count}";
            return true;
        }
    }
}
