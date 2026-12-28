using System;
using UnityEngine;

namespace SproutHarbor
{
    internal enum MarketSliceStage { GatherRadishes, PickPumpkin, CookSoup, Deliver, Restock, PrepareBeds, Replant, Water, Enjoy, Dawn, CheckTomorrow, FreePlay }

    public sealed partial class HarborGame
    {
        [Serializable] sealed class SliceBed
        {
            public int cell, wetNights;
            public bool wet;
            public string crop;
        }

        [Serializable] sealed class MarketSliceLayout
        {
            public int day, deliveryDay, startingCoins, ripePumpkin;
            public int[] ripeRadishes, tilled;
            public string look, order;
            public Vector3 spawn;
            public float zoom;
            public SliceBed[] growing;
        }

        MarketSliceLayout sliceLayout;
        int sliceSownCells;
        internal bool IsMarketSlice { get; private set; }
        internal bool SlicePaid { get; private set; }

        FarmState CreateMarketSlice(Crop[] crops)
        {
            sliceLayout=JsonUtility.FromJson<MarketSliceLayout>(Resources.Load<TextAsset>("MarketSlice").text);
            var farm=new FarmState { day=sliceLayout.day, deliveryDay=sliceLayout.deliveryDay,
                coins=sliceLayout.startingCoins+FarmState.RowCanPrice, playerPosition=sliceLayout.spawn };
            farm.Bind(crops);
            var planter = farm.GrantGarden(GardenCatalog.Planter);
            farm.PlaceGarden(planter, new Vector3(-5.92f, 0, -.28f), 1);
            if(farm.TodayOrder?.id!=sliceLayout.order || !farm.BuyRowCan())
                throw new InvalidOperationException("The playable market morning must open on the soup order with the upgraded can.");
            void Plant(int cell,string id,int nights,bool wet=false)
            {
                var crop=farm.Definition(id);
                if((uint)cell>=farm.plots.Length || crop==null || !crop.HasSeeds || !string.IsNullOrEmpty(farm.plots[cell].crop))
                    throw new InvalidOperationException("Invalid planted bed in the market slice.");
                var bed=farm.plots[cell];
                bed.tilled=true;bed.crop=id;bed.nights=nights;bed.wet=wet;
            }
            foreach(int cell in sliceLayout.tilled)farm.plots[cell].tilled=true;
            foreach(int cell in sliceLayout.ripeRadishes)Plant(cell,"radish",farm.Definition("radish").nights);
            Plant(sliceLayout.ripePumpkin,"pumpkin",farm.Definition("pumpkin").nights);
            foreach(var bed in sliceLayout.growing)Plant(bed.cell,bed.crop,bed.wetNights,bed.wet);
            farm.SetOrderTracked(true);
            return farm;
        }

        internal MarketSliceStage SliceStage
        {
            get
            {
                if(!IsMarketSlice)return MarketSliceStage.FreePlay;
                if(State.day!=sliceLayout.day)
                    return State.day==sliceLayout.day+1 && SlicePaid && SliceSownPlots().planted>0
                        ? MarketSliceStage.Dawn : MarketSliceStage.FreePlay;
                if(!SlicePaid)
                {
                    bool needsSoup=State.DishCount("radish_soup")==0;
                    if(needsSoup && State.Item("radish").produce<2)
                        return SliceHasRipe("radish") ? MarketSliceStage.GatherRadishes : MarketSliceStage.CheckTomorrow;
                    if(State.Item("pumpkin").produce==0)
                        return SliceHasRipe("pumpkin") ? MarketSliceStage.PickPumpkin : MarketSliceStage.CheckTomorrow;
                    return needsSoup ? MarketSliceStage.CookSoup : MarketSliceStage.Deliver;
                }
                return NextSlicePlantingStep();
            }
        }

        void RecordSliceSowing(int cells)
        {
            if(IsMarketSlice && State.day==sliceLayout.day)sliceSownCells|=cells;
        }

        internal (int planted,int grown,int dry) SliceSownPlots()
        {
            int planted=0,grown=0,dry=0;
            for(int cell=0;cell<State.plots.Length;cell++)
            {
                var plot=State.plots[cell];
                if((sliceSownCells & (1<<cell))==0 || string.IsNullOrEmpty(plot.crop))continue;
                planted++;
                if(plot.nights>0)grown++;
                if(!plot.wet)dry++;
            }
            return (planted,grown,dry);
        }

        internal bool HasSeed(Crop crop) => State.SeedAvailable(crop) && State.Item(crop.id).seeds>0;

        MarketSliceStage NextSlicePlantingStep()
        {
            // Two beds are enough to demonstrate a row pour. The farmer can sow
            // different crops in them, sow more, or take one seed through to dawn.
            const int plannedBeds=2;
            var (planted,_,dry)=SliceSownPlots();
            bool prepared=false,bare=false,hasSeeds=false,canBuy=false;
            foreach(var plot in State.plots)
            {
                if(!string.IsNullOrEmpty(plot.crop) || plot.sprinkler)continue;
                if(plot.tilled)prepared=true;else bare=true;
            }
            foreach(var crop in State.fieldCrops)
            {
                hasSeeds|=HasSeed(crop);
                canBuy|=State.CanBuy(crop);
            }
            if(planted<plannedBeds && hasSeeds && prepared)return MarketSliceStage.Replant;
            if(dry>0)return MarketSliceStage.Water;
            if(planted>0)return MarketSliceStage.Enjoy;
            if(hasSeeds && bare)return MarketSliceStage.PrepareBeds;
            return canBuy && (prepared || bare) ? MarketSliceStage.Restock : MarketSliceStage.Enjoy;
        }

        bool SliceHasRipe(string id)
        {
            foreach(var plot in State.plots)
                if(plot.crop==id && State.Ripe(plot))return true;
            return false;
        }
    }
}
