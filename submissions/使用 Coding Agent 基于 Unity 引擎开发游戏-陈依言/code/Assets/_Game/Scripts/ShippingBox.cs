using System;
using System.Collections.Generic;

namespace SproutHarbor
{
    [Serializable]
    public sealed class ShippingBox
    {
        [Serializable]
        public struct Item
        {
            public string cropId;
            public int unitPrice;
        }

        [Serializable]
        public sealed class ReceiptLine
        {
            public string itemId;
            public int unitPrice, quantity;
            public int Amount => unitPrice * quantity;
        }

        [Serializable]
        public sealed class Receipt
        {
            public int day, total;
            public List<ReceiptLine> lines;
        }

        public List<Item> items = new List<Item>();
        public int lastSettledDay;
        public Receipt lastPayment;
        // Old saves have no receipt. Only expose a snapshot whose charges reconcile with its total.
        public Receipt LastReceipt
        {
            get
            {
                var receipt = lastPayment;
                if (receipt == null || receipt.day <= 0 || receipt.day > lastSettledDay ||
                    receipt.lines == null || receipt.total <= 0) return null;
                long sum = 0;
                foreach (var line in receipt.lines)
                {
                    if (line == null || string.IsNullOrWhiteSpace(line.itemId) ||
                        line.unitPrice <= 0 || line.quantity <= 0) return null;
                    sum += (long)line.unitPrice * line.quantity;
                    if (sum > receipt.total) return null;
                }
                return sum == receipt.total ? receipt : null;
            }
        }

        public int Value => TryTotal(out int total) ? total : 0;

        bool TryTotal(out int total)
        {
            total = 0;
            if (items == null) return true;
            foreach (var item in items)
            {
                if (string.IsNullOrWhiteSpace(item.cropId) || item.unitPrice <= 0 ||
                    item.unitPrice > int.MaxValue - total) return false;
                total += item.unitPrice;
            }
            return true;
        }

        public bool CanDeposit(string cropId, int unitPrice, int inventory)
        {
            return !string.IsNullOrWhiteSpace(cropId) && unitPrice > 0 && inventory > 0 &&
                inventory <= 99 && TryTotal(out int total) && unitPrice <= int.MaxValue - total;
        }

        public bool Deposit(string cropId, int unitPrice, ref int inventory)
        {
            if (!CanDeposit(cropId, unitPrice, inventory)) return false;
            if (items == null) items = new List<Item>();
            items.Add(new Item { cropId = cropId, unitPrice = unitPrice });
            inventory--;
            return true;
        }

        public bool Withdraw(string cropId, ref int inventory)
        {
            if (string.IsNullOrWhiteSpace(cropId) || inventory < 0 || inventory >= 99 || items == null)
                return false;

            for (int i = items.Count - 1; i >= 0; i--)
            {
                if (!string.Equals(items[i].cropId, cropId, StringComparison.Ordinal))
                    continue;

                items.RemoveAt(i);
                inventory++;
                return true;
            }
            return false;
        }

        public int Count(string cropId)
        {
            if (string.IsNullOrWhiteSpace(cropId) || items == null)
                return 0;

            int count = 0;
            foreach (Item item in items)
            {
                if (string.Equals(item.cropId, cropId, StringComparison.Ordinal))
                    count++;
            }
            return count;
        }

        public int Settle(int day, ref int coins)
        {
            if (day < 1 || day <= lastSettledDay || coins < 0)
                return 0;

            if (!TryTotal(out int total) || total > int.MaxValue - coins) return 0;
            if (total > 0)
            {
                var receipt = new Receipt { day = day, total = total, lines = new List<ReceiptLine>() };
                var groups = new Dictionary<(string id, int price), ReceiptLine>();
                foreach (var item in items)
                {
                    var key = (item.cropId, item.unitPrice);
                    if (!groups.TryGetValue(key, out var line))
                    {
                        line = new ReceiptLine { itemId = item.cropId, unitPrice = item.unitPrice };
                        groups.Add(key, line);
                        receipt.lines.Add(line);
                    }
                    line.quantity++;
                }
                coins += total;
                items.Clear();
                lastPayment = receipt;
            }
            lastSettledDay = day;
            return total;
        }
    }
}
