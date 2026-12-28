using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    internal sealed class InsectSpecies
    {
        public string id, label, model, icon, habitat;
        public int fromMinute, untilMinute, seasonMask;
        public bool dryOnly, luminous;
        public float radius, lift, wingRate, wingDegrees;

        internal bool MeetsConditions(int season, bool rain, int minute)
        {
            if ((seasonMask & (1 << season)) == 0 || dryOnly && rain) return false;
            return fromMinute < untilMinute ? minute >= fromMinute && minute < untilMinute
                : minute >= fromMinute || minute < untilMinute;
        }
    }

    [Serializable]
    internal sealed class InsectSite
    {
        public string id, species;
        public Vector3 position;
        public float phase;
        internal InsectSpecies Species { get; set; }
    }

    internal sealed class InsectCatalog
    {
        [Serializable]
        sealed class Data
        {
            public InsectSpecies[] species;
            public InsectSite[] sites;
        }

        static InsectCatalog current;
        readonly Dictionary<string, InsectSpecies> species = new(StringComparer.Ordinal);
        readonly Dictionary<string, InsectSite> sites = new(StringComparer.Ordinal);
        internal static InsectCatalog Current => current ??= new InsectCatalog();
        internal IReadOnlyList<InsectSpecies> Species { get; }
        internal IReadOnlyList<InsectSite> Sites { get; }

        InsectCatalog()
        {
            var resource = Resources.Load<TextAsset>("InsectCatalog");
            var data = resource ? JsonUtility.FromJson<Data>(resource.text) : null;
            if (data?.species == null || data.sites == null)
                throw new InvalidOperationException("InsectCatalog requires species and sites");

            foreach (var profile in data.species)
            {
                if (profile == null || string.IsNullOrEmpty(profile.id) || string.IsNullOrEmpty(profile.model) ||
                    string.IsNullOrEmpty(profile.icon) || profile.fromMinute is < 0 or >= 1440 ||
                    profile.untilMinute is < 0 or >= 1440 || profile.fromMinute == profile.untilMinute ||
                    profile.seasonMask is < 1 or > 15 || !Positive(profile.radius) || !Positive(profile.lift) ||
                    !Positive(profile.wingRate) || !Positive(profile.wingDegrees) || !species.TryAdd(profile.id, profile))
                    throw new InvalidOperationException("Invalid insect species " + profile?.id);
            }
            foreach (var site in data.sites)
            {
                if (site == null || string.IsNullOrEmpty(site.id) || string.IsNullOrEmpty(site.species) ||
                    !species.TryGetValue(site.species, out var profile) || !float.IsFinite(site.phase) ||
                    !float.IsFinite(site.position.x) || !float.IsFinite(site.position.y) ||
                    !float.IsFinite(site.position.z) || !sites.TryAdd(site.id, site))
                    throw new InvalidOperationException("Invalid insect habitat " + site?.id);
                site.Species = profile;
            }
            Species = data.species;
            Sites = data.sites;
        }

        static bool Positive(float value) => float.IsFinite(value) && value > 0;
        internal InsectSite FindSite(string id) => id != null && sites.TryGetValue(id, out var site) ? site : null;
        internal bool KnownSpecies(string id) => id != null && species.ContainsKey(id);
    }

    [Serializable]
    internal sealed class InsectSighting
    {
        public string species;
        public int count;
    }

    [Serializable]
    internal sealed class InsectVisit
    {
        public string site;
        public int day;
    }

    public sealed partial class FarmState
    {
        [SerializeField] List<InsectSighting> insectSightings;
        [SerializeField] List<InsectVisit> insectVisits;

        void BindInsectJournal()
        {
            insectSightings ??= new List<InsectSighting>();
            insectVisits ??= new List<InsectVisit>();
            var species = new HashSet<string>(StringComparer.Ordinal);
            insectSightings.RemoveAll(entry => entry == null || entry.count <= 0 ||
                !InsectCatalog.Current.KnownSpecies(entry.species) || !species.Add(entry.species));
            foreach (var entry in insectSightings) entry.count = Mathf.Min(entry.count, 9999);
            var sites = new HashSet<string>(StringComparer.Ordinal);
            insectVisits.RemoveAll(entry => entry == null || entry.day != day ||
                InsectCatalog.Current.FindSite(entry.site) == null || !sites.Add(entry.site));
        }

        internal int InsectsSeen(string id) => Sighting(id)?.count ?? 0;

        InsectSighting Sighting(string id)
        {
            foreach (var entry in insectSightings)
                if (entry.species == id) return entry;
            return null;
        }

        internal bool VisitedInsect(InsectSite site)
        {
            foreach (var visit in insectVisits)
                if (visit.day == day && visit.site == site.id) return true;
            return false;
        }

        internal bool ObserveInsect(InsectSite site)
        {
            if (site == null || VisitedInsect(site)) return false;
            insectVisits.RemoveAll(visit => visit.day != day);
            insectVisits.Add(new InsectVisit { site = site.id, day = day });
            var entry = Sighting(site.species);
            if (entry == null)
            {
                entry = new InsectSighting { species = site.species };
                insectSightings.Add(entry);
            }
            entry.count = Mathf.Min(entry.count + 1, 9999);
            return true;
        }
    }
}
