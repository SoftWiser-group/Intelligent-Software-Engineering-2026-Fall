using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [Serializable]
    internal sealed class ResidentStop
    {
        public int minute, node;
        public float yaw;
        public string line;
    }

    [Serializable]
    internal sealed class ResidentProfile
    {
        public string id, name, model, portrait, giftId, rewardId;
        public string firstLine, giftLine, rewardLine;
        public int visitsForReward;
        public float walkingSpeed;
        public Vector3[] route;
        public ResidentStop[] dry;
        public ResidentStop rain;

        internal ResidentStop StopFor(FarmState farm)
        {
            if (farm.IsRainy) return rain;
            float minute = FarmClock.Dawn + farm.minutesSinceDawn;
            for (int i = dry.Length - 1; i > 0; i--)
                if (minute >= dry[i].minute) return dry[i];
            return dry[0];
        }

        internal string Hint { get; set; }
    }

    internal sealed class ResidentCatalog
    {
        [Serializable]
        sealed class Data
        {
            public Vector3 shelter;
            public ResidentProfile[] residents;
        }

        static ResidentCatalog current;
        internal static ResidentCatalog Current => current ??= new ResidentCatalog();
        internal IReadOnlyList<ResidentProfile> Profiles { get; }
        internal Vector3 Shelter { get; }

        ResidentCatalog()
        {
            var source = Resources.Load<TextAsset>("Residents");
            var data = source ? JsonUtility.FromJson<Data>(source.text) : null;
            if (data?.residents == null || data.residents.Length == 0)
                throw new InvalidOperationException("Missing resident catalog");
            Shelter = data.shelter;
            Profiles = data.residents;

            var ids = new HashSet<string>();
            foreach (var profile in Profiles)
            {
                if (string.IsNullOrWhiteSpace(profile.id) || !ids.Add(profile.id) ||
                    string.IsNullOrEmpty(profile.model) || profile.visitsForReward < 1 ||
                    profile.walkingSpeed <= 0 || profile.route == null || profile.route.Length < 2 ||
                    profile.dry == null || profile.dry.Length == 0 || !ValidStop(profile, profile.rain) ||
                    GardenCatalog.Current.Find(profile.rewardId) == null)
                    throw new InvalidOperationException("Invalid resident " + profile.id);
                int lastMinute = -1;
                foreach (var stop in profile.dry)
                {
                    if (!ValidStop(profile, stop) || stop.minute <= lastMinute)
                        throw new InvalidOperationException("Invalid schedule for " + profile.id);
                    lastMinute = stop.minute;
                }
                profile.Hint = "E  和" + profile.name + "聊聊";
            }
        }

        static bool ValidStop(ResidentProfile profile, ResidentStop stop) =>
            stop != null && (uint)stop.node < profile.route.Length && !string.IsNullOrEmpty(stop.line);
    }

    [Serializable]
    internal sealed class ResidentMemory
    {
        public string id;
        public int visits, lastVisit, lastGift;
        public bool rewardReceived;
    }

    public sealed partial class FarmState
    {
        [SerializeField] List<ResidentMemory> residentMemories;

        void BindResidents()
        {
            residentMemories ??= new List<ResidentMemory>();
            residentMemories.RemoveAll(memory => memory == null || string.IsNullOrEmpty(memory.id));
        }

        internal ResidentMemory ResidentHistory(ResidentProfile profile)
        {
            foreach (var memory in residentMemories)
                if (memory.id == profile.id) return memory;
            return null;
        }

        internal bool VisitResident(ResidentProfile profile)
        {
            var memory = ResidentHistory(profile);
            if (memory == null)
            {
                memory = new ResidentMemory { id = profile.id };
                residentMemories.Add(memory);
            }
            if (memory.lastVisit == day) return false;
            memory.lastVisit = day;
            if (memory.visits < profile.visitsForReward) memory.visits++;
            return true;
        }

        internal bool CanGiftResident(ResidentProfile profile)
        {
            var memory = ResidentHistory(profile);
            return memory != null && memory.lastVisit == day && memory.lastGift != day &&
                Item(profile.giftId)?.produce > 0;
        }

        internal bool GiftResident(ResidentProfile profile)
        {
            if (!CanGiftResident(profile)) return false;
            Item(profile.giftId).produce--;
            ResidentHistory(profile).lastGift = day;
            return true;
        }

        internal bool CanReceiveResidentGift(ResidentProfile profile)
        {
            var memory = ResidentHistory(profile);
            if (memory == null || memory.lastVisit != day || memory.lastGift == 0 ||
                memory.visits < profile.visitsForReward || memory.rewardReceived) return false;
            var reward = GardenCatalog.Current.Find(profile.rewardId);
            return CountGarden(reward.id) < reward.limit;
        }

        internal bool ReceiveResidentGift(ResidentProfile profile)
        {
            if (!CanReceiveResidentGift(profile)) return false;
            GrantGarden(profile.rewardId);
            ResidentHistory(profile).rewardReceived = true;
            return true;
        }
    }
}
