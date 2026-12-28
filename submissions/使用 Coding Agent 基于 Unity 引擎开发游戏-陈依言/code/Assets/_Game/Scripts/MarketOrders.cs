using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable] public sealed class OrderLine { public string id; public int count; }
    [Serializable] public sealed class MarketOrder { public string id, title; public int reward; public OrderLine[] needs; }
    [Serializable] sealed class MarketOrderCatalog { public MarketOrder[] orders; }

    public sealed partial class FarmState
    {
        public int lastMarketOrderDay;
        [SerializeField] int lastOrderPayment;
        [SerializeField] MarketOrder lastDeliveredOrder;
        [SerializeField] int trackedOrderDay;
        [SerializeField] string trackedOrderId;
        [NonSerialized] MarketOrder[] marketOrders;

        void BindMarketOrders()
        {
            var asset=Resources.Load<TextAsset>("MarketOrders");
            marketOrders=asset?JsonUtility.FromJson<MarketOrderCatalog>(asset.text)?.orders:null;
            if(marketOrders==null || marketOrders.Length==0)throw new InvalidOperationException("Missing market orders");
            var ids=new HashSet<string>(StringComparer.Ordinal);
            foreach(var order in marketOrders)
            {
                if(order==null || string.IsNullOrWhiteSpace(order.id) || !ids.Add(order.id)
                    || string.IsNullOrWhiteSpace(order.title) || order.reward<=0 || order.needs==null || order.needs.Length==0)
                    throw new InvalidOperationException("Invalid market order");
                var items=new HashSet<string>(StringComparer.Ordinal);
                foreach(var line in order.needs)
                {
                    if(line==null || string.IsNullOrEmpty(line.id) || !items.Add(line.id)
                        || line.count<1 || line.count>StackLimit || (ProductDefinition(line.id)==null)==(FindRecipe(line.id)==null))
                        throw new InvalidOperationException("Unknown, ambiguous or duplicate item in "+order.id);
                }
            }
            if (lastMarketOrderDay > day || lastMarketOrderDay <= deliveryDay || !Open)
            {
                lastMarketOrderDay = 0;
                lastDeliveredOrder = null;
            }
            PruneTrackedOrder();
        }
        MarketOrder OrderAt(long date)
        {
            long sinceOpening=date-((long)deliveryDay+1);
            return deliveryDay<=0 || sinceOpening<0?null:marketOrders[(int)(sinceOpening%marketOrders.Length)];
        }
        public MarketOrder TodayOrder=>OrderAt(day);
        public MarketOrder TomorrowOrder=>day<int.MaxValue ? OrderAt(day+1) : null;
        public bool OrderDone=>Open && lastMarketOrderDay==day;
        public int OrderPaymentToday => OrderDone ? Math.Max(0, lastOrderPayment) : 0;
        // Saves from before receipt snapshots still have the paid day and the rotating order.
        public MarketOrder DeliveredOrderToday => OrderDone
            ? (lastDeliveredOrder?.needs is { Length: > 0 } ? lastDeliveredOrder : TodayOrder)
            : null;

        internal string OrderDisplayModel(string id)
        {
            var product = ProductDefinition(id);
            return product != null ? product.produceModel : FindRecipe(id)?.PlatedModel;
        }
        public int OrderStock(string id)=>Item(id)?.produce??DishCount(id);
        public string OrderItemName(string id)=>ProductDefinition(id)?.name??FindRecipe(id)?.name;
        public int MissingForOrderLine(OrderLine line) => Math.Max(0, line.count - OrderStock(line.id));

        MarketOrder RecordableOrderOn(int dueDay)
        {
            if (dueDay == day) return OrderDone ? null : TodayOrder;
            return (long)dueDay == (long)day+1 ? TomorrowOrder : null;
        }

        public MarketOrder TrackedOrder => RecordableOrderOn(trackedOrderDay) is MarketOrder order
            && order.id == trackedOrderId ? order : null;
        public bool IsOrderTracked => TrackedOrder != null;
        internal int TrackedOrderDay => trackedOrderDay;
        internal bool IsTrackingOrderOn(int dueDay) => trackedOrderDay == dueDay && IsOrderTracked;

        public bool SetOrderTracked(bool tracked) => tracked
            ? SetOrderTracked(day,TodayOrder?.id,true)
            : SetOrderTracked(trackedOrderDay,trackedOrderId,false);

        internal bool SetOrderTracked(int dueDay, string orderId, bool tracked)
        {
            var order = RecordableOrderOn(dueDay);
            if (order == null || order.id != orderId || tracked == IsTrackingOrderOn(dueDay)) return false;
            if (tracked)
            {
                trackedOrderDay = dueDay;
                trackedOrderId = orderId;
            }
            else ClearTrackedOrder();
            return true;
        }

        void PruneTrackedOrder()
        {
            if (!IsOrderTracked) ClearTrackedOrder();
        }

        void ClearTrackedOrder()
        {
            trackedOrderDay = 0;
            trackedOrderId = null;
        }

        public bool CanFillOrder
        {
            get
            {
                var order=TodayOrder;
                if(order==null || OrderDone || coins>int.MaxValue-order.reward)return false;
                foreach(var line in order.needs)if(MissingForOrderLine(line)>0)return false;
                return true;
            }
        }
        public bool FillOrder()
        {
            if(!CanFillOrder)return false;
            var order=TodayOrder;
            var receipt = new MarketOrder {
                id = order.id, title = order.title, reward = order.reward,
                needs = Array.ConvertAll(order.needs, line => new OrderLine { id = line.id, count = line.count })
            };
            foreach(var line in order.needs)
            {
                var crop=Item(line.id);
                if(crop==null)Dish(line.id).count-=line.count;
                else crop.produce-=line.count;
            }
            coins+=order.reward;
            lastMarketOrderDay=day;
            lastOrderPayment=order.reward;
            lastDeliveredOrder=receipt;
            PruneTrackedOrder();
            return true;
        }
    }
}
