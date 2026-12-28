using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace SproutHarbor
{
    public enum GardenTool { Hoe, Seed, Water, Pick, Fish }
    [Serializable]
    public sealed class CropStage
    {
        public int afterWetNights;
        public string label, model;
    }

    [Serializable] public sealed class Crop : FarmProduct
    {
        public string ripe, plantMaterial, seedMarker;
        public int nights, buy, treeYield, regrowNights;
        public CropStage[] stages, regrowStages;
        // Height of a pullable root's leaf base above the soil, in model space.
        public float rootGripHeight;
        public bool HasSeeds => treeYield == 0;
        public bool unlocksAtMarket;
        public bool RepeatHarvest => HasSeeds && regrowNights > 0;
        public int NightsToHarvest(Plot plot) => plot.plantRegrowing ? regrowNights : nights;
        public bool IsRipe(Plot plot) => HasSeeds && plot.nights >= NightsToHarvest(plot);

        // No stage before germination: the field displays its existing seed mound.
        public CropStage StageFor(Plot plot)
        {
            if (IsRipe(plot)) return null;
            var stagesForCycle = plot.plantRegrowing ? regrowStages : stages;
            if (stagesForCycle == null) return null;
            for (int i = stagesForCycle.Length - 1; i >= 0; i--)
            {
                if (plot.nights >= stagesForCycle[i].afterWetNights) return stagesForCycle[i];
            }
            return null;
        }

        public string PlantModel(Plot plot) => IsRipe(plot) ? ripe : StageFor(plot)?.model;
    }

    [Serializable] public sealed class CropCatalog { public Crop[] crops; }

    [Serializable] public sealed class Plot
    {
        public bool tilled, wet, plantRegrowing, sprinkler;
        public string crop = "";
        public int nights;
    }
    [Serializable] public sealed class Stock { public string id; public int seeds, produce; }
    [Serializable] public sealed partial class FarmState
    {
        public const int Side = 4, StackLimit = 99;
        public int version = 1, day = 1, coins, deliveryDay;
        public float minutesSinceDawn;
        public Plot[] plots;
        public Stock[] stock;
        public ShippingBox shipping = new ShippingBox();
        public Vector3 playerPosition = new(-1.15f, 0, -3.0f);
        [SerializeField] string outfitSelection;
        internal string OutfitSelection => outfitSelection;

        internal bool TryChooseOutfit(string id)
        {
            if (outfitSelection == id || !FarmerOutfitCatalog.Current.Accepts(id)) return false;
            outfitSelection = id;
            return true;
        }

        [NonSerialized] public Crop[] crops, fieldCrops;
        [NonSerialized] public FarmProduct[] products;
        public bool Open => deliveryDay > 0 && day > deliveryDay;
        public bool IsRainy => FarmCalendar.On(day).Rain;
        public bool RainTomorrow => FarmCalendar.Tomorrow(day).Rain;
        public static FarmState Create(Crop[] crops)
        {
            var farm = new FarmState();
            farm.Bind(crops);
            farm.Item(farm.fieldCrops[0].id).seeds = 6;
            return farm;
        }
        public void Bind(Crop[] definitions)
        {
            crops = definitions;
            fieldCrops = Array.FindAll(crops, c => c.HasSeeds);
            products = FarmProduct.All(crops);
            day = Mathf.Max(1, day);
            minutesSinceDawn = FarmClock.Clamp(minutesSinceDawn);
            coins = Mathf.Max(0, coins);
            shipping ??= new ShippingBox();
            if (!FarmerOutfitCatalog.Current.Accepts(outfitSelection))
                outfitSelection = FarmerOutfitCatalog.Weather;
            BindGarden();
            BindWorkshop();
            BindResidents();
            BindRanch();
            BindPastures();
            BindFishing();
            BindInsectJournal();
            if (plots == null || plots.Length != Side * Side) Array.Resize(ref plots, Side * Side);
            bool raining = IsRainy;
            int displacedSprinklers = 0;
            for (int i = 0; i < plots.Length; i++)
            {
                var plot = plots[i] ??= new Plot();
                if (raining && plot.tilled) plot.wet = true;
                var crop = Definition(plot.crop);
                if (crop == null || !crop.HasSeeds)
                {
                    plot.crop = "";
                    plot.nights = 0;
                    plot.plantRegrowing = false;
                }
                else
                {
                    // Keep planted crops if a modified save puts two occupants in one bed.
                    if (plot.sprinkler) { plot.sprinkler = false; displacedSprinklers++; }
                    plot.plantRegrowing &= crop.RepeatHarvest;
                    plot.nights = Mathf.Clamp(plot.nights, 0, crop.NightsToHarvest(plot));
                }
            }
            RestoreSprinklerStock(displacedSprinklers);
            stock ??= Array.Empty<Stock>();
            foreach (var product in products)
            {
                var bag = Item(product.id);
                if (bag == null)
                {
                    Array.Resize(ref stock, stock.Length + 1);
                    bag = stock[^1] = new Stock { id = product.id };
                }
                bag.seeds = product is Crop crop && crop.HasSeeds ? Mathf.Clamp(bag.seeds, 0, StackLimit) : 0;
                bag.produce = Mathf.Clamp(bag.produce, 0, StackLimit);
            }
            BindFishJournal();
            BindKitchen();
            foreach (var recipe in recipes)
            {
                if (ProductDefinition(recipe.id) != null)
                    throw new InvalidOperationException("Fresh produce and cooked dishes share the shipping ID " + recipe.id);
            }
            BindOrchard();
            BindMarketOrders();
        }
        public Crop Definition(string id)
        {
            foreach(var crop in crops)if(crop.id==id)return crop;
            return null;
        }
        public FarmProduct ProductDefinition(string id)
        {
            foreach (var product in products)
                if (product.id == id) return product;
            return null;
        }

        public Stock Item(string id)
        {
            foreach(var item in stock)if(item!=null&&item.id==id)return item;
            return null;
        }
        public IEnumerable<string> ShippingGoods()
        {
            foreach (var product in products) yield return product.id;
            foreach (var recipe in recipes) yield return recipe.id;
        }

        public string ShippingName(string id) => OrderItemName(id) ?? id;
        public int ShippingStock(string id) => OrderStock(id);
        public int ShippingPrice(string id) => ProductDefinition(id)?.sell ?? FindRecipe(id)?.sell ?? 0;
        public bool CanShip(string id) => shipping.CanDeposit(id, ShippingPrice(id), ShippingStock(id));
        public bool CanWithdraw(string id) => (Item(id) != null || Dish(id) != null) &&
            ShippingStock(id) < StackLimit && shipping.Count(id) > 0;

        public bool Ship(string id) => TransferShipment(id, true);
        public bool Withdraw(string id) => TransferShipment(id, false);

        bool TransferShipment(string id, bool deposit)
        {
            var fresh = Item(id);
            var prepared = fresh == null ? Dish(id) : null;
            if (fresh == null && prepared == null) return false;
            ref int count = ref (fresh != null ? ref fresh.produce : ref prepared.count);
            if (deposit) return shipping.Deposit(id, ShippingPrice(id), ref count);
            return shipping.Withdraw(id, ref count);
        }

        public const int RowCanPrice = 24;
        [SerializeField] bool rowCan;
        public bool HasRowCan => rowCan;
        public bool CanBuyRowCan => Open && !rowCan && coins >= RowCanPrice;

        public bool BuyRowCan()
        {
            if (!CanBuyRowCan) return false;
            coins -= RowCanPrice;
            rowCan = true;
            return true;
        }

        internal string WateringBlockReason(Plot plot)
        {
            if (plot.sprinkler) return "这里装着喷灌器";
            if (!plot.tilled) return "先翻松这块土";
            if (plot.wet) return IsRainy ? "雨水已经浇透了菜畦" : "泥土还是湿的";
            return null;
        }

        internal int RowWateringMask(int anchor, Vector2Int direction, bool charged)
        {
            if ((uint)anchor >= plots.Length) return 0;
            int x = anchor % Side, z = anchor / Side, mask = 0;
            int length = charged ? 3 : 1;
            for (int i = 0; i < length && (uint)x < Side && (uint)z < Side; i++)
            {
                int cell = z * Side + x;
                if (WateringBlockReason(plots[cell]) == null) mask |= 1 << cell;
                x += direction.x;
                z += direction.y;
            }
            return mask;
        }

        public bool Ripe(Plot plot) => Definition(plot.crop) is Crop crop && crop.IsRipe(plot);

        public bool ClearPlant(int index, Crop expected)
        {
            if ((uint)index >= (uint)plots.Length || expected == null || !expected.RepeatHarvest) return false;
            var plot = plots[index];
            if (Definition(plot.crop) != expected) return false;
            plots[index] = new Plot { tilled = plot.tilled, wet = plot.wet };
            return true;
        }

        internal string HarvestBlockReason(Plot plot, Crop crop)
        {
            if(crop==null)return "这里还没有作物";
            if(!crop.IsRipe(plot))return "等它再长一长";
            if(Item(crop.id).produce>=StackLimit)return "篮子满了，先去卖些菜";
            return null;
        }

        public bool Tend(int index, GardenTool tool, Crop seed, out string message)
        {
            message = "";
            if (index < 0 || index >= plots.Length) { message = "请选择一格菜田"; return false; }
            var plot = plots[index];
            if (plot.sprinkler) { message = "这里装着喷灌器"; return false; }
            switch (tool)
            {
                case GardenTool.Hoe:
                    if (plot.tilled) { message = "土已经翻好了，可以播种"; return false; }
                    plot.tilled = true;
                    plot.wet = IsRainy;
                    message = plot.wet ? "土翻好了，雨水已经浇透" : "土翻好了";
                    break;
                case GardenTool.Seed:
                    if (!plot.tilled) { message = "先用锄头松土"; return false; }
                    if (!string.IsNullOrEmpty(plot.crop)) { message = "这一格已经种下作物"; return false; }
                    seed = Definition(seed?.id);
                    if (!SeedAvailable(seed)) { message = "请选择可播种的种子"; return false; }
                    var bag = Item(seed.id);
                    if (bag.seeds <= 0) { message = "种子用完了，去找阿芦"; return false; }
                    bag.seeds--; plot.crop = seed.id; plot.nights = 0; plot.plantRegrowing = false; message = "种下了" + seed.name; break;
                case GardenTool.Water:
                    string reason = WateringBlockReason(plot);
                    if (reason != null) { message = reason; return false; }
                    plot.wet = true; message = "土壤湿润了"; break;
                case GardenTool.Pick:
                    var planted = Definition(plot.crop);
                    string blocked=HarvestBlockReason(plot,planted);
                    if(blocked!=null){message=blocked;return false;}
                    message = "收获" + planted.name + " ×1";
                    Item(planted.id).produce++;
                    plot.plantRegrowing = planted.RepeatHarvest;
                    plot.nights = 0;
                    if (!plot.plantRegrowing) plot.crop = "";
                    break;
                default:
                    return false;
            }
            return true;
        }
        bool CanGrowTonight(Plot plot) => Definition(plot.crop) is Crop crop && plot.nights < crop.NightsToHarvest(plot);

        internal int DryGrowingBeds()
        {
            int count = 0;
            foreach (var plot in plots)
                if (plot.tilled && !plot.wet && CanGrowTonight(plot)) count++;
            return count;
        }

        public int Sleep()
        {
            if (day == int.MaxValue) return 0;
            bool rainAtDawn = RainTomorrow;
            int morningWater = rainAtDawn ? -1 : SprinklerCoverage();
            for (int cell = 0; cell < plots.Length; cell++)
            {
                var plot = plots[cell];
                if (plot.wet && CanGrowTonight(plot)) plot.nights++;
                plot.wet = plot.tilled && (morningWater & (1 << cell)) != 0;
            }
            SettleRanchNight();
            SettlePastureNight();
            day++;
            minutesSinceDawn = 0;
            PruneTrackedOrder();
            RipenOrchard();
            return shipping.Settle(day,ref coins);
        }
        public bool Deliver()
        {
            var goods = Item("radish");
            if (deliveryDay > 0 || goods.produce < 3 || coins > int.MaxValue - 10 || day == int.MaxValue) return false;
            goods.produce -= 3; coins += 10; GrantGarden(GardenCatalog.Planter); deliveryDay = day; return true;
        }
        public bool SeedAvailable(Crop c) => c != null && c.HasSeeds && (!c.unlocksAtMarket || Open);

        public int MaxSeedPurchase(Crop c)
        {
            c = Definition(c?.id);
            if (!SeedAvailable(c) || c.buy <= 0) return 0;
            return Math.Min(coins / c.buy, StackLimit - Item(c.id).seeds);
        }

        public bool CanBuy(Crop c) => MaxSeedPurchase(c) > 0;
        public bool Buy(Crop c) => Buy(c,1);

        public bool Buy(Crop c,int count)
        {
            c = Definition(c?.id);
            if (count < 1 || count > MaxSeedPurchase(c)) return false;
            coins -= count*c.buy;
            Item(c.id).seeds += count;
            return true;
        }

        public bool CanSell(FarmProduct c)
        {
            c = ProductDefinition(c?.id);
            return c != null && c.sell > 0 && Item(c.id).produce > 0 && coins <= int.MaxValue - c.sell;
        }

        public int Sell(FarmProduct c)
        {
            c = ProductDefinition(c?.id);
            if (!CanSell(c)) return 0;
            Item(c.id).produce--;
            coins += c.sell;
            return c.sell;
        }

        public bool NeedsSeedSupply => coins < fieldCrops[0].buy
            && !Array.Exists(fieldCrops, c => SeedAvailable(c) && Item(c.id).seeds > 0)
            && !Array.Exists(plots, p => Definition(p.crop) is Crop c && c.HasSeeds)
            && !Array.Exists(products, CanSell)
            && !Array.Exists(recipes, CanSellDish);

        public bool Supply()
        {
            if (!NeedsSeedSupply) return false;
            Item(fieldCrops[0].id).seeds += 3; return true;
        }
    }
    internal sealed class FarmSave
    {
        readonly string path;
        string sessionSnapshot;
        public FarmSave(string path) { this.path = path; }
        public FarmState Read(Crop[] crops)
        {
            if(path==null)
            {
                if(sessionSnapshot==null)return FarmState.Create(crops);
                var snapshot=JsonUtility.FromJson<FarmState>(sessionSnapshot);
                snapshot.Bind(crops);
                return snapshot;
            }
            foreach (var file in new[] { path, path + ".bak" })
            {
                if (!File.Exists(file)) continue;
                try
                {
                    var f = JsonUtility.FromJson<FarmState>(File.ReadAllText(file));
                    if (f == null || f.version != 1) continue;
                    f.Bind(crops); return f;
                }
                catch (Exception e) { Debug.LogWarning("读取农场进度失败 " + e.Message); }
            }
            return FarmState.Create(crops);
        }
        public void Write(FarmState farm)
        {
            if(path==null){sessionSnapshot=JsonUtility.ToJson(farm);return;}
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string temp = path + ".tmp";
            File.WriteAllText(temp, JsonUtility.ToJson(farm), new UTF8Encoding(false));
            if (File.Exists(path)) File.Replace(temp, path, path + ".bak");
            else File.Move(temp, path);
        }
    }
}
