using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborMarketReceiving
    {
        const float SurfaceHeight = .904f;
        const float DisplayWidth = .98f, DisplayDepth = .58f;
        const float Release=.18f, Catch=.62f, LayDown=.74f, Settle=1.08f, Finish=1.36f;
        const float LaterFlight=.40f;
        const int MaxUnitsPerLine = 3;

        readonly HarborWorld world;
        readonly Transform head;
        readonly HarborAruArm arm;
        readonly Quaternion headRest;
        readonly Vector3 nodAxis, glanceAxis;
        readonly List<(string id, Transform node, Vector3 rest, Vector3 touch)> goods = new();
        Quaternion before, towardsTable;
        MarketOrder shown;
        Vector3 origin, elbowHint;
        float elapsed, end;
        internal readonly Transform Table;

        internal int Count => goods.Count;
        internal bool IsHandoffPlaying { get; private set; }
        internal bool AtOffer => IsHandoffPlaying && elapsed>=Release+.19f && elapsed<Release+.28f;
        internal bool AtCatch => IsHandoffPlaying && elapsed>=Catch && elapsed<LayDown;
        internal float PoseGap { get; private set; }
        internal float IdleGap { get; private set; }
        internal float OfferLift => IsHandoffPlaying ? Ease(0f,Release,elapsed)*(1f-Ease(Release,.53f,elapsed)) : 0f;

        internal HarborMarketReceiving(HarborWorld world)
        {
            this.world = world;
            Table = world.Model("MarketReceivingTable", new Vector3(3.437f, 0, 2.53f));
            var collider = Table.gameObject.AddComponent<BoxCollider>();
            collider.center = new Vector3(0, .451f, 0);
            collider.size = new Vector3(1.09f, .902f, .65f);
            var contact = new HarborContacts();
            contact.Add(Vector3.up*.047f,.70f,.43f);
            contact.Build(Table);

            head = Array.Find(world.Aru.GetComponentsInChildren<Transform>(true), t => t.name=="OtterHead");
            if (!head) throw new InvalidOperationException("Aru has no head joint");
            headRest = head.localRotation;
            nodAxis = head.InverseTransformDirection(world.Aru.right);
            glanceAxis = head.InverseTransformDirection(world.Aru.up);
            arm = new HarborAruArm(world.Aru);
            var skin=world.Aru.GetComponentInChildren<SkinnedMeshRenderer>();
            var bounds=skin.localBounds;
            bounds.Expand(.82f);
            skin.localBounds=bounds;
            world.AruRainHat.SetParent(head, true);
        }

        internal int CountOf(string id)
        {
            int count = 0;
            foreach (var good in goods)
                if (good.id == id && good.node.gameObject.activeInHierarchy) count++;
            return count;
        }

        internal void Refresh(FarmState farm)
        {
            Table.gameObject.SetActive(farm.Open);
            var receipt = farm.DeliveredOrderToday;
            if (ReferenceEquals(receipt, shown)) return;

            RestorePose();
            foreach (var good in goods)
            {
                good.node.gameObject.SetActive(false);
                UnityEngine.Object.Destroy(good.node.gameObject);
            }
            goods.Clear();
            shown = receipt;
            if (shown == null) return;

            var models = new List<(string id, string model)>();
            foreach (var line in shown.needs)
            {
                var key = farm.OrderDisplayModel(line.id);
                if (string.IsNullOrEmpty(key)) continue;
                for (int i = 0; i < Math.Min(line.count, MaxUnitsPerLine); i++) models.Add((line.id, key));
            }
            if (models.Count == 0) return;

            int columns = Mathf.CeilToInt(Mathf.Sqrt(models.Count * DisplayWidth / DisplayDepth));
            int rows = (models.Count + columns - 1) / columns;
            Vector2 spacing = new Vector2(DisplayWidth / columns, DisplayDepth / rows);
            for (int i = 0; i < models.Count; i++)
            {
                int row = i / columns;
                int inRow = Math.Min(columns, models.Count - row * columns);
                int column = inRow-1-i%columns;
                var slot = new Vector3((column - (inRow - 1)*.5f)*spacing.x,
                    SurfaceHeight, (row - (rows - 1)*.5f)*spacing.y);
                var (id, key) = models[i];
                var model = world.Model(key, Vector3.zero, yaw: (i % 3 - 1)*16f, parent: Table);
                var rest = SeatOnCloth(model, slot, spacing,out Vector3 touch);
                model.localPosition = rest;
                goods.Add((id, model, rest,touch));
            }
        }

        Vector3 SeatOnCloth(Transform model, Vector3 slot, Vector2 spacing, out Vector3 touch)
        {
            var parts = model.GetComponentsInChildren<MeshRenderer>();
            var bounds = parts[0].bounds;
            foreach (var renderer in parts) bounds.Encapsulate(renderer.bounds);
            float scale = Mathf.Min(1f, Mathf.Min(
                spacing.x*.88f / Mathf.Max(.001f,bounds.size.x),
                spacing.y*.87f / Mathf.Max(.001f,bounds.size.z)));
            model.localScale *= scale;
            Vector3 size=bounds.size*scale;
            touch=new Vector3(size.x*.32f,Mathf.Clamp(size.y*.29f,.03f,.087f),-size.z*.39f);
            var bottomCenter = Table.InverseTransformPoint(new Vector3(bounds.center.x, bounds.min.y, bounds.center.z));
            return slot - bottomCenter*scale;
        }

        internal void Handoff(FarmState farm, Vector3 hand)
        {
            Refresh(farm);
            if (goods.Count == 0) return;
            origin = Table.InverseTransformPoint(hand);
            elapsed = 0f;
            end = goods.Count==1 ? Finish : Mathf.Max(Finish,LaterRelease(goods.Count-1)+LaterFlight);
            before = world.Aru.rotation;
            Vector3 toward=Table.TransformPoint(CatchPosition)-world.Aru.position;
            towardsTable=Quaternion.LookRotation(Vector3.ProjectOnPlane(toward,Vector3.up))*Quaternion.Euler(0,-82f,0);
            elbowHint=Vector3.ProjectOnPlane(world.Aru.position-Table.position,Vector3.up).normalized
                -Vector3.up*.40f;
            IsHandoffPlaying = true;
            Tick(0f);
        }

        Vector3 CatchPosition => new(.35f,goods[0].rest.y+.045f,-.266f);
        static float LaterRelease(int index) => LayDown+Mathf.Min(.22f,(index-1)*.085f);
        static float Ease(float from,float to,float time) => Mathf.SmoothStep(0,1,Mathf.InverseLerp(from,to,time));

        internal void Tick(float dt,Vector3? offeredHand=null)
        {
            if (!IsHandoffPlaying) return;
            if(elapsed<Release && offeredHand.HasValue)origin=Table.InverseTransformPoint(offeredHand.Value);
            elapsed = Mathf.Min(end, elapsed+dt);
            Vector3 landing=CatchPosition;
            for (int i = 0; i < goods.Count; i++)
            {
                var item = goods[i];
                float start=i==0 ? Release : LaterRelease(i);
                item.node.gameObject.SetActive(elapsed>=start);
                if (i==0)
                {
                    item.node.localPosition=elapsed<Catch
                        ? Fly(origin,landing,Release,Catch,.27f)
                        : Vector3.Lerp(landing,item.rest,Ease(LayDown,Settle,elapsed));
                }
                else item.node.localPosition=Fly(origin,item.rest,start,start+LaterFlight,.30f);
            }

            float turn=Ease(.04f,.48f,elapsed)*(1f-Ease(.94f,Finish,elapsed));
            world.Aru.rotation=Quaternion.Slerp(before,towardsTable,turn);
            float reach=Ease(.18f,Catch,elapsed)*(1f-Ease(LayDown,.99f,elapsed));
            Vector3 catchTarget=Table.TransformPoint(goods[0].node.localPosition+goods[0].touch);
            // Reach towards the corner before the sample arrives, then guide it onto the cloth.
            Vector3 target=elapsed<Catch ? Table.TransformPoint(landing+goods[0].touch) : catchTarget;
            (IdleGap,PoseGap)=arm.Reach(target,elbowHint,reach);
            float nod=Mathf.InverseLerp(.78f,Finish,elapsed);
            head.localRotation=headRest*Quaternion.AngleAxis(25f*reach,glanceAxis)
                *Quaternion.AngleAxis(7f*reach+12f*Mathf.Sin(Mathf.PI*nod),nodAxis);
            if(elapsed>=end)
            {
                foreach(var item in goods)item.node.localPosition=item.rest;
                RestorePose();
            }
        }

        internal (bool plainInside, bool posedInside) CheckElbowAtCatch()
        {
            if(!AtCatch)throw new InvalidOperationException("The elbow probe needs the displayed catch pose.");
            var target=Table.TransformPoint(CatchPosition+goods[0].touch);
            var bounds=Table.GetComponent<BoxCollider>().bounds;
            arm.Reach(target,world.Aru.right-world.Aru.up*.75f,1f);
            bool insideWithBodyHint=bounds.Contains(arm.ElbowPosition);
            arm.Reach(target,elbowHint,1f);
            return (insideWithBodyHint,bounds.Contains(arm.ElbowPosition));
        }

        Vector3 Fly(Vector3 from,Vector3 to,float start,float finish,float height)
        {
            float time=Mathf.InverseLerp(start,finish,elapsed);
            return Vector3.Lerp(from,to,Ease(0,1,time)) + Vector3.up*(Mathf.Sin(Mathf.PI*time)*height);
        }

        void RestorePose()
        {
            if(IsHandoffPlaying)world.Aru.rotation=before;
            head.localRotation=headRest;
            arm.Reset();
            IsHandoffPlaying=false;
        }
    }
}
