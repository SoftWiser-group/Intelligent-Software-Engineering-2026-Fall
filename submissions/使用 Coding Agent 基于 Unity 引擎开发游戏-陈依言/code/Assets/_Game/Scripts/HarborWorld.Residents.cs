using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborWorld
    {
        readonly List<ResidentActor> residents = new();
        internal IReadOnlyList<ResidentActor> Residents => residents;
        internal Transform ResidentShelter { get; private set; }

        void BuildResidents()
        {
            var catalog = ResidentCatalog.Current;
            var position = catalog.Shelter;
            ResidentShelter = Model("ResidentShelter", position);
            BoxCollider("Shelter floor", position + Vector3.up * .035f, new Vector3(1.59f, .063f, 1.13f));
            BoxCollider("Shelter bench", position + new Vector3(0, .237f, .365f), new Vector3(1.43f, .48f, .28f));
            for (int x = -1; x <= 1; x += 2)
            for (int z = -1; z <= 1; z += 2)
                BoxCollider("Shelter post", position + new Vector3(.82f * x, .89f, .48f * z),
                    new Vector3(.19f, 1.78f, .19f));

            bool vibe = HarborGame.Arg("-harbor-resident-move") == "vibe";
            foreach (var profile in catalog.Profiles) residents.Add(new ResidentActor(this, root, profile, vibe));
        }

        internal void RefreshResidents(FarmState farm, bool reset)
        {
            foreach (var resident in residents) resident.Refresh(farm, reset);
        }

        internal void TickResidents(FarmState farm, Vector3 player, ResidentActor talking, float dt)
        {
            foreach (var resident in residents) resident.Tick(farm, player, talking == resident, dt);
        }

        internal ResidentActor ResidentInReach(Vector3 player, Vector3 facing)
        {
            ResidentActor nearest = null;
            float nearestDistance = 1.24f * 1.24f;
            foreach (var resident in residents)
            {
                var offset = resident.Position - player;
                offset.y = 0;
                float distance = offset.sqrMagnitude;
                if (distance >= nearestDistance || Vector3.Dot(facing, offset) < 0) continue;
                nearest = resident;
                nearestDistance = distance;
            }
            return nearest;
        }
    }
}
