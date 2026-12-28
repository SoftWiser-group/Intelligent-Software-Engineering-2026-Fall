using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class FarmState
    {
        [Serializable]
        sealed class FishEntry
        {
            public string id;
            public bool shown;
        }

        [SerializeField] List<FishEntry> fishJournal;

        void BindFishJournal()
        {
            fishJournal ??= new List<FishEntry>();
            var seen = new Dictionary<string, FishEntry>(StringComparer.Ordinal);
            fishJournal.RemoveAll(entry =>
            {
                if (entry == null || string.IsNullOrWhiteSpace(entry.id)) return true;
                if (seen.TryAdd(entry.id, entry)) return false;
                seen[entry.id].shown |= entry.shown;
                return true;
            });

            // A save made before the journal can still identify fish in the basket or shipping box.
            foreach (var fish in FishingCatalog.Current.species)
                if (Item(fish.id).produce > 0 || shipping.Count(fish.id) > 0) RememberFish(fish.id);
        }

        FishEntry RecordedFish(string id) => fishJournal.Find(entry => entry.id == id);

        FishEntry RememberFish(string id)
        {
            var entry = RecordedFish(id);
            if (entry != null) return entry;
            entry = new FishEntry { id = id };
            fishJournal.Add(entry);
            return entry;
        }

        internal bool KnowsFish(string id) => RecordedFish(id) != null;
        internal bool ShowsFish(string id) => RecordedFish(id)?.shown == true;

        internal bool CanDonateFish(string id) =>
            FishingCatalog.Current.FindSpecies(id) != null && Item(id)?.produce > 0 && !ShowsFish(id);

        internal bool DonateFish(string id)
        {
            if (!CanDonateFish(id)) return false;
            var entry = RememberFish(id);
            Item(id).produce--;
            entry.shown = true;
            return true;
        }
    }
}
