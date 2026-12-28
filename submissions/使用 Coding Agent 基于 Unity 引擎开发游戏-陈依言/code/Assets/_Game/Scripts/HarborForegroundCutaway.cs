using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    [DefaultExecutionOrder(1100)]
    public sealed class HarborForegroundCutaway : MonoBehaviour
    {
        // Match the capsule in HarborForegroundCutaway.hlsl. The extra margin
        // lets the variant bind before the actor reaches the dithered edge.
        const float Radius = .85f;
        const float SpineBottom = -.46f, SpineTop = .53f;
        const float Margin = .13f;
        const float NearStart = .07f;
        const string Keyword = "HARBOR_CAMERA_CUTAWAY";
        internal static readonly int Occluder = Shader.PropertyToID("_HarborCameraOccluder");
        static readonly int Anchor = Shader.PropertyToID("_HarborCutawayAnchor");

        sealed class Entry
        {
            internal MeshRenderer renderer;
            internal Material original, masked;
        }

        readonly List<Entry> entries = new();
        readonly Dictionary<Material,Material> variants = new();
        HarborGame game;

        internal bool Enabled { get; set; }
        internal int ActiveCount { get; private set; }

        internal void Bind(HarborGame owner, bool enabled)
        {
            game = owner;
            Enabled = enabled;
        }

        internal void Register(MeshRenderer renderer)
        {
            var material = renderer.sharedMaterial;
            if (material && material.HasProperty(Occluder) && material.GetFloat(Occluder)>.5f)
                entries.Add(new Entry {renderer=renderer});
        }

        void LateUpdate()
        {
            if (!game || !game.isActiveAndEnabled)
            {
                Clear();
                return;
            }
            Apply(game.World.View,game.Player.position,Enabled);
        }

        internal void Apply(Camera camera,Vector3 player,bool active)
        {
            if (!active)
            {
                Clear();
                return;
            }

            var anchor = player + Vector3.up*.79f;
            var near = -camera.transform.forward;
            var nearExtent=Absolute(near);
            // A ray through the actor intersects the expanded bounds whenever the
            // projected capsule could touch the renderer. Limit it to the near side.
            float projectedRadius=Radius+Margin;
            var expansion=new Vector3(
                projectedRadius*Mathf.Sqrt(Mathf.Max(0f,1f-near.x*near.x)),
                projectedRadius*Mathf.Sqrt(Mathf.Max(0f,1f-near.y*near.y)),
                projectedRadius*Mathf.Sqrt(Mathf.Max(0f,1f-near.z*near.z)));
            float firstDepth=Mathf.Min(SpineBottom*near.y,SpineTop*near.y)+NearStart;
            var ray=new Ray(anchor+near*(NearStart-.02f),near);
            bool wasActive = ActiveCount>0;
            ActiveCount = 0;
            foreach (var entry in entries)
            {
                var renderer=entry.renderer;
                if (!renderer) continue;
                var bounds=renderer.bounds;
                float nearest=Vector3.Dot(bounds.center-anchor,near)+Vector3.Dot(nearExtent,bounds.extents);
                bounds.SetMinMax(bounds.min-Vector3.up*SpineTop-expansion,
                    bounds.max-Vector3.up*SpineBottom+expansion);
                bool candidate=renderer.enabled && renderer.gameObject.activeInHierarchy
                    && nearest>=firstDepth-.02f && bounds.IntersectRay(ray);
                if (candidate)
                {
                    EnableMask(entry);
                    ActiveCount++;
                }
                else Restore(entry);
            }
            if (ActiveCount>0) Shader.SetGlobalVector(Anchor,new Vector4(anchor.x,anchor.y,anchor.z,1f));
            else if (wasActive) Shader.SetGlobalVector(Anchor,Vector4.zero);
        }

        void EnableMask(Entry entry)
        {
            var current=entry.renderer.sharedMaterial;
            // Orchard mode changes can replace the material while the mask is open.
            if (entry.masked && current==entry.masked) return;
            if(!variants.TryGetValue(current,out var masked))
            {
                masked=new Material(current) {name=current.name+" / foreground",hideFlags=HideFlags.DontSave};
                masked.EnableKeyword(Keyword);
                variants.Add(current,masked);
            }
            entry.original=current;
            entry.masked=masked;
            entry.renderer.sharedMaterial=masked;
        }

        static void Restore(Entry entry)
        {
            if (!entry.masked) return;
            if (entry.renderer && entry.renderer.sharedMaterial==entry.masked)
                entry.renderer.sharedMaterial=entry.original;
            entry.masked=null;
            entry.original=null;
        }

        static Vector3 Absolute(Vector3 v)=>new(Mathf.Abs(v.x),Mathf.Abs(v.y),Mathf.Abs(v.z));

        void Clear()
        {
            if (ActiveCount==0) return;
            foreach(var entry in entries)Restore(entry);
            Shader.SetGlobalVector(Anchor,Vector4.zero);
            ActiveCount=0;
        }

        void OnDisable()=>Clear();
        void OnDestroy()
        {
            foreach(var material in variants.Values)Destroy(material);
            variants.Clear();
        }
    }
}
