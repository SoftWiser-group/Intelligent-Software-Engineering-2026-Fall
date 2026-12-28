using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class FarmState
    {
        public const int SprinklerPrice = 36;
        [SerializeField] int sprinklerStock;

        public int SprinklersInBag => sprinklerStock;
        public bool CanBuySprinkler => Open && coins >= SprinklerPrice && sprinklerStock + InstalledCount() < StackLimit;

        int InstalledCount()
        {
            int count = 0;
            foreach (var plot in plots) if (plot.sprinkler) count++;
            return count;
        }

        void RestoreSprinklerStock(int displaced)
        {
            int limit = StackLimit - InstalledCount();
            sprinklerStock = Math.Min(limit, Mathf.Clamp(sprinklerStock, 0, limit) + displaced);
        }

        public bool BuySprinkler()
        {
            if (!CanBuySprinkler) return false;
            coins -= SprinklerPrice;
            sprinklerStock++;
            return true;
        }

        public bool HasSprinkler(int cell) => (uint)cell < (uint)plots.Length && plots[cell].sprinkler;

        public bool CanInstallSprinkler(int cell) =>
            sprinklerStock > 0 && (uint)cell < (uint)plots.Length && !plots[cell].sprinkler && string.IsNullOrEmpty(plots[cell].crop);

        public bool InstallSprinkler(int cell)
        {
            if (!CanInstallSprinkler(cell)) return false;
            plots[cell].sprinkler = true;
            sprinklerStock--;
            return true;
        }

        public bool TakeSprinkler(int cell)
        {
            if (!HasSprinkler(cell) || sprinklerStock >= StackLimit) return false;
            plots[cell].sprinkler = false;
            sprinklerStock++;
            return true;
        }

        // Index by row and column separately so the right edge cannot wrap onto the next row.
        public static bool InSprinklerRange(int center, int target)
        {
            if ((uint)center >= Side * Side || (uint)target >= Side * Side) return false;
            return Math.Abs(center % Side - target % Side) + Math.Abs(center / Side - target / Side) == 1;
        }

        internal static int SprinklerFootprint(int center)
        {
            int mask = 0;
            for (int cell = 0; cell < Side * Side; cell++)
                if (InSprinklerRange(center, cell)) mask |= 1 << cell;
            return mask;
        }

        int SprinklerCoverage()
        {
            int mask = 0;
            for (int center = 0; center < plots.Length; center++)
                if (plots[center].sprinkler) mask |= SprinklerFootprint(center);
            return mask;
        }
    }
}
