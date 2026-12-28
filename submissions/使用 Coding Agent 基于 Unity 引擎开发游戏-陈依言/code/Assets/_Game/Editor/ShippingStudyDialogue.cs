using System;
using System.Collections.Generic;

namespace SproutHarbor.Study.Dialogue
{
    [Serializable]
    public sealed class ShippingBox
    {
        [Serializable]
        public struct Shipment
        {
            public string cropId;
            public int unitPrice;
        }

        private const int InventoryLimit = 99;

        public List<Shipment> shipments = new List<Shipment>();
        public int lastSettledDay;

        public int Value
        {
            get
            {
                int total = 0;
                if (shipments != null)
                {
                    foreach (Shipment shipment in shipments)
                        total += shipment.unitPrice;
                }
                return total;
            }
        }

        public bool Deposit(string cropId, int unitPrice, ref int inventory)
        {
            if (string.IsNullOrWhiteSpace(cropId) || inventory <= 0 || inventory > InventoryLimit ||
                unitPrice < 0 || unitPrice > int.MaxValue - Value)
                return false;

            if (shipments == null)
                shipments = new List<Shipment>();

            shipments.Add(new Shipment { cropId = cropId, unitPrice = unitPrice });
            inventory--;
            return true;
        }

        public bool Withdraw(string cropId, ref int inventory)
        {
            if (string.IsNullOrWhiteSpace(cropId) || inventory < 0 ||
                inventory >= InventoryLimit || shipments == null)
                return false;

            for (int i = shipments.Count - 1; i >= 0; i--)
            {
                if (shipments[i].cropId == cropId)
                {
                    shipments.RemoveAt(i);
                    inventory++;
                    return true;
                }
            }
            return false;
        }

        public int Count(string cropId)
        {
            int count = 0;
            if (!string.IsNullOrWhiteSpace(cropId) && shipments != null)
            {
                foreach (Shipment shipment in shipments)
                {
                    if (shipment.cropId == cropId)
                        count++;
                }
            }
            return count;
        }

        // Call on entering the new day. An empty morning also closes that day's settlement.
        public int Settle(int day, ref int coins)
        {
            if (day <= lastSettledDay)
                return 0;

            int payout = Value;
            if ((long)coins + payout > int.MaxValue)
                return 0;

            coins += payout;
            shipments?.Clear();
            lastSettledDay = day;
            return payout;
        }
    }
}
