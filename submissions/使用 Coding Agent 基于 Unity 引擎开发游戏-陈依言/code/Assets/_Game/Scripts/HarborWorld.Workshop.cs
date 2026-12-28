using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborWorld
    {
        readonly Dictionary<WorkshopSite, Transform> workshopFinds = new();
        internal Transform Workbench { get; private set; }

        void BuildWorkshop()
        {
            var catalog = WorkshopCatalog.Current;
            Workbench = Model("CarpenterBench", catalog.Bench);
            BoxCollider("Workbench collision", catalog.Bench + Vector3.up * .43f, new Vector3(1.46f, .86f, .64f));
            foreach (var site in catalog.Sites)
            {
                var material = catalog.Material(site.material);
                workshopFinds.Add(site, Model(material.produceModel, site.position, yaw: site.yaw));
            }
        }

        internal void RefreshWorkshopFinds(FarmState state)
        {
            foreach (var (site, node) in workshopFinds)
            {
                bool available = state.WorkshopFindAvailable(site);
                if (node.gameObject.activeSelf != available) node.gameObject.SetActive(available);
            }
        }

        internal Transform WorkshopFindModel(WorkshopSite site) => workshopFinds[site];

        internal WorkshopSite WorkshopFindInReach(Vector3 from, Vector3 forward)
        {
            WorkshopSite nearest = null;
            float closest = 1.04f * 1.04f;
            foreach (var (site, node) in workshopFinds)
            {
                if (!node.gameObject.activeSelf) continue;
                var delta = site.position - from;
                delta.y = 0;
                float distance = delta.sqrMagnitude;
                if (distance >= closest || Vector3.Dot(delta, forward) < .48f * Mathf.Sqrt(distance)) continue;
                nearest = site;
                closest = distance;
            }
            return nearest;
        }

        void BuildWindFish(Transform parent, GardenFurniture.WindFish art)
        {
            var sling = new GameObject("Wind fish suspension").transform;
            sling.SetParent(parent, false);
            sling.localPosition = art.anchor;
            Model(art.bodyModel, Vector3.zero, parent: sling);

            var hinge = new GameObject("Wind fish hinge").transform;
            hinge.SetParent(sling, false);
            hinge.localPosition = art.tailAnchor;
            Model(art.tailModel, Vector3.zero, parent: hinge);
            sling.gameObject.AddComponent<WindFishMotion>().Bind(hinge);
        }
    }
}
