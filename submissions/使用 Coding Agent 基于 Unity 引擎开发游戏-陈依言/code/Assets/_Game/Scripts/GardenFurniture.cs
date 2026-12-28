using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    internal sealed class GardenFurniture
    {
        [Serializable] internal sealed class Flower { public string model; public float height, scale, angle; }
        [Serializable] internal sealed class Lamp { public float height, range, intensity; }

        [Serializable] internal sealed class WindFish
        {
            public string bodyModel, tailModel;
            public Vector3 anchor, tailAnchor;
        }

        public string id, label, icon, model;
        public int price, limit, places;
        public Vector2 footprint;
        public float height;
        public Flower plant;
        public Lamp lamp;
        public WindFish windFish;

        internal bool Allows(bool indoors) => places == 0 ? !indoors : (places & (indoors ? 2 : 1)) != 0;

        // Leave a small gap above the grass collider and use the same shape for the
        // placement check and the walkable scene.
        internal Vector3 ColliderSize => new(footprint.x, height - .03f, footprint.y);
        internal Vector3 ColliderCenter => Vector3.up * ((height + .03f) * .5f);
    }

    [Serializable]
    internal sealed class GardenYard
    {
        public Vector2 min, max;

        internal bool Contains(Vector3 point, Vector2 half) =>
            point.x - half.x >= min.x && point.x + half.x <= max.x &&
            point.z - half.y >= min.y && point.z + half.y <= max.y;

        internal bool Overlaps(Vector3 point, Vector2 half) =>
            point.x + half.x > min.x && point.x - half.x < max.x &&
            point.z + half.y > min.y && point.z - half.y < max.y;
    }

    internal sealed class GardenCatalog
    {
        internal const string Planter = "wood_planter";

        [Serializable]
        sealed class Layout
        {
            public GardenYard[] yards, clearWays;
            public GardenFurniture[] furniture;
        }

        static GardenCatalog current;
        readonly Dictionary<string, GardenFurniture> byId = new();
        internal static GardenCatalog Current => current ??= new GardenCatalog();
        internal IReadOnlyList<GardenFurniture> All { get; }
        readonly GardenYard[] yards, clearWays;

        GardenCatalog()
        {
            var asset = Resources.Load<TextAsset>("GardenFurniture");
            if (!asset) throw new InvalidOperationException("Missing GardenFurniture");
            var layout = JsonUtility.FromJson<Layout>(asset.text);
            if (layout.yards == null || layout.yards.Length == 0 || layout.furniture == null)
                throw new InvalidOperationException("GardenFurniture requires yards and furniture");

            All = layout.furniture;
            yards = layout.yards;
            clearWays = layout.clearWays ?? Array.Empty<GardenYard>();
            foreach (var piece in All)
            {
                if (string.IsNullOrEmpty(piece.id) || string.IsNullOrEmpty(piece.model) ||
                    piece.footprint.x <= 0 || piece.footprint.y <= 0 || piece.height <= .03f ||
                    piece.limit < 1 || piece.price < 0 || !byId.TryAdd(piece.id, piece))
                    throw new InvalidOperationException("Invalid garden furniture " + piece.id);
            }
            if (!byId.ContainsKey(Planter)) throw new InvalidOperationException("Missing delivery planter");
        }

        internal bool Allows(Vector3 point, Vector2 half)
        {
            foreach (var path in clearWays)
                if (path.Overlaps(point, half)) return false;
            foreach (var yard in yards)
                if (yard.Contains(point, half)) return true;
            return false;
        }

        internal GardenFurniture Find(string id) => id != null && byId.TryGetValue(id, out var definition) ? definition : null;
    }

    [Serializable]
    internal sealed class GardenItem
    {
        public string id;
        public bool placed, indoor;
        public Vector3 position;
        public int turn;

        internal GardenFurniture Definition => GardenCatalog.Current.Find(id);
        internal Quaternion Rotation => Quaternion.Euler(0, turn * 90, 0);
    }

    public sealed partial class FarmState
    {
        [SerializeField] List<GardenItem> garden;
        // Version-one saves had one delivery flower box.
        [SerializeField] bool hasFlowerBox, boxPlaced;
        [SerializeField] Vector3 boxPosition;
        [SerializeField] int boxTurn;

        internal IReadOnlyList<GardenItem> Garden => garden;

        void BindGarden()
        {
            garden ??= new List<GardenItem>();
            garden.RemoveAll(item => item == null || string.IsNullOrEmpty(item.id));
            if ((hasFlowerBox || boxPlaced) && CountGarden(GardenCatalog.Planter) == 0)
            {
                var old = GrantGarden(GardenCatalog.Planter);
                if (boxPlaced) PlaceGarden(old, boxPosition, boxTurn);
            }
            hasFlowerBox = boxPlaced = false;
            boxPosition = default;
            boxTurn = 0;
            foreach (var item in garden)
            {
                item.placed &= item.Definition?.Allows(item.indoor) == true &&
                    float.IsFinite(item.position.x) && float.IsFinite(item.position.z);
                item.position.y = 0;
                item.turn &= 3;
            }
        }

        internal int CountGarden(string id, bool? placed = null)
        {
            int count = 0;
            foreach (var item in garden)
                if (item.id == id && (!placed.HasValue || item.placed == placed.Value)) count++;
            return count;
        }

        internal GardenItem FindGarden(string id, bool placed) =>
            garden.Find(item => item.id == id && item.placed == placed);

        internal bool CanBuyGarden(GardenFurniture definition) =>
            Open && definition.price > 0 && coins >= definition.price && CountGarden(definition.id) < definition.limit;

        internal bool BuyGarden(GardenFurniture definition)
        {
            if (!CanBuyGarden(definition)) return false;
            GrantGarden(definition.id);
            coins -= definition.price;
            return true;
        }

        internal GardenItem GrantGarden(string id)
        {
            var item = new GardenItem { id = id };
            garden.Add(item);
            return item;
        }

        internal bool PlaceGarden(GardenItem item, Vector3 at, int turn, bool indoor = false)
        {
            if (item == null || item.placed || !garden.Contains(item) || item.Definition?.Allows(indoor) != true)
                return false;
            item.indoor = indoor;
            item.position = new Vector3(at.x, 0, at.z);
            item.turn = turn & 3;
            item.placed = true;
            return true;
        }

        internal bool PackGarden(GardenItem item)
        {
            if (item == null || !item.placed || !garden.Contains(item)) return false;
            item.placed = false;
            return true;
        }
    }
}
